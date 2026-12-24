//! The four-byte frame sent over the Cat5 cable.
//!
//! | Byte | Contents |
//! | --- | --- |
//! | 0 | High half: always `0xA`. Bits 3-2: status. Bits 1-0: sequence number |
//! | 1, 2 | Arc voltage in 10 mV steps, high byte first |
//! | 3 | CRC-8 of bytes 0 to 2 (polynomial `0x2F`, start value `0xFF`) |
//!
//! Status is 0 for a valid reading, 1 for a clipped one and 2 for an ADC fault.

use crate::{ArcVoltage, Reading};

/// Length of a frame in bytes.
pub const FRAME_LEN: usize = 4;

const MARKER: u8 = 0xA0;
const MARKER_MASK: u8 = 0xF0;
const STATUS_VALID: u8 = 0;
const STATUS_CLIPPED: u8 = 1;
const STATUS_ADC_FAULT: u8 = 2;

/// Counts frames from 0 to 3 and round again, so a receiver can see a lost one.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub struct Sequence(u8);

impl Sequence {
    /// The number after this one.
    #[must_use]
    pub const fn next(self) -> Self {
        Self((self.0 + 1) & 0b11)
    }
}

/// One reading, ready to send or just received.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Frame {
    /// Position in the stream of frames.
    pub sequence: Sequence,
    /// The measurement.
    pub reading: Reading,
}

/// Why four bytes are not a frame.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum FrameError {
    /// The first byte does not start with the marker.
    Marker,
    /// The checksum does not match.
    Checksum,
    /// The status is one this version does not know.
    Status,
}

impl core::fmt::Display for FrameError {
    fn fmt(&self, f: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        f.write_str(match self {
            Self::Marker => "frame marker missing",
            Self::Checksum => "frame checksum mismatch",
            Self::Status => "unknown frame status",
        })
    }
}

impl core::error::Error for FrameError {}

impl Frame {
    /// The bytes to send.
    #[must_use]
    pub fn to_bytes(self) -> [u8; FRAME_LEN] {
        let (status, voltage) = match self.reading {
            Reading::Valid(v) => (STATUS_VALID, v),
            Reading::Clipped(v) => (STATUS_CLIPPED, v),
            Reading::AdcFault => (STATUS_ADC_FAULT, ArcVoltage::default()),
        };
        let head = MARKER | (status << 2) | self.sequence.0;
        let [high, low] = voltage.centivolts().to_be_bytes();
        [head, high, low, crc8(&[head, high, low])]
    }
}

impl TryFrom<[u8; FRAME_LEN]> for Frame {
    type Error = FrameError;

    fn try_from(bytes: [u8; FRAME_LEN]) -> Result<Self, Self::Error> {
        let [head, high, low, crc] = bytes;
        if head & MARKER_MASK != MARKER {
            return Err(FrameError::Marker);
        }
        if crc8(&[head, high, low]) != crc {
            return Err(FrameError::Checksum);
        }
        let voltage = ArcVoltage::from_centivolts(u16::from_be_bytes([high, low]));
        let reading = match (head >> 2) & 0b11 {
            STATUS_VALID => Reading::Valid(voltage),
            STATUS_CLIPPED => Reading::Clipped(voltage),
            STATUS_ADC_FAULT => Reading::AdcFault,
            _ => return Err(FrameError::Status),
        };
        Ok(Self {
            sequence: Sequence(head & 0b11),
            reading,
        })
    }
}

/// Finds frames in a stream of bytes.
///
/// It only reports good frames. The receiver must run its own timeout and hold
/// the torch height when none arrive.
#[derive(Debug, Clone, Default)]
pub struct Decoder {
    window: [u8; FRAME_LEN],
    filled: usize,
}

impl Decoder {
    /// Takes one received byte. Returns a frame when that byte completes one.
    pub fn push(&mut self, byte: u8) -> Option<Frame> {
        self.window.rotate_left(1);
        self.window[FRAME_LEN - 1] = byte;
        self.filled = (self.filled + 1).min(FRAME_LEN);
        if self.filled < FRAME_LEN {
            return None;
        }
        let frame = Frame::try_from(self.window).ok()?;
        self.filled = 0;
        Some(frame)
    }

    /// Forgets a half-received frame. Call it when the line has gone silent or
    /// the UART reported an error.
    pub fn reset(&mut self) {
        self.filled = 0;
    }
}

const fn crc8(bytes: &[u8]) -> u8 {
    let mut crc = 0xFF_u8;
    let mut i = 0;
    while i < bytes.len() {
        crc ^= bytes[i];
        let mut bit = 0;
        while bit < 8 {
            crc = if crc & 0x80 != 0 {
                (crc << 1) ^ 0x2F
            } else {
                crc << 1
            };
            bit += 1;
        }
        i += 1;
    }
    crc
}

#[cfg(test)]
mod tests {
    use super::*;
    use proptest::prelude::*;

    fn any_frame() -> impl Strategy<Value = Frame> {
        let voltage = any::<u16>().prop_map(ArcVoltage::from_centivolts);
        let reading = prop_oneof![
            voltage.clone().prop_map(Reading::Valid),
            voltage.prop_map(Reading::Clipped),
            Just(Reading::AdcFault),
        ];
        (0..4_u8, reading).prop_map(|(sequence, reading)| Frame {
            sequence: Sequence(sequence),
            reading,
        })
    }

    #[test]
    fn known_bytes_do_not_change() {
        let frame = Frame {
            sequence: Sequence(1),
            reading: Reading::Valid(ArcVoltage::from_centivolts(12_500)),
        };
        let bytes = frame.to_bytes();
        assert_eq!(bytes[..3], [0xA1, 0x30, 0xD4]);
        assert_eq!(bytes[3], crc8(&[0xA1, 0x30, 0xD4]));
    }

    #[test]
    fn crc_matches_its_published_check_value() {
        // CRC-8/AUTOSAR check value is 0xDF with a final XOR of 0xFF.
        assert_eq!(crc8(b"123456789") ^ 0xFF, 0xDF);
    }

    #[test]
    fn a_dead_line_is_never_a_frame() {
        for byte in [0x00, 0xFF] {
            let mut decoder = Decoder::default();
            assert!((0..1000).all(|_| decoder.push(byte).is_none()));
        }
    }

    #[test]
    fn sequence_wraps_after_three() {
        assert_eq!(Sequence(3).next(), Sequence(0));
    }

    proptest! {
        #[test]
        fn every_frame_survives_the_trip(frame in any_frame()) {
            prop_assert_eq!(Frame::try_from(frame.to_bytes()), Ok(frame));
        }

        #[test]
        fn one_two_or_three_flipped_bits_are_caught(
            frame in any_frame(),
            bits in proptest::collection::hash_set(0..32_u32, 1..=3),
        ) {
            let word = u32::from_be_bytes(frame.to_bytes());
            let mask = bits.iter().fold(0, |mask, bit| mask | (1 << bit));
            prop_assert!(Frame::try_from((word ^ mask).to_be_bytes()).is_err());
        }

        #[test]
        fn a_receiver_that_joins_mid_frame_gets_the_next_one(
            first in any_frame(), second in any_frame(), skip in 1..FRAME_LEN,
        ) {
            let mut decoder = Decoder::default();
            for byte in &first.to_bytes()[skip..] {
                prop_assert_eq!(decoder.push(*byte), None);
            }
            decoder.reset();
            let found: Vec<_> = second.to_bytes().iter().filter_map(|b| decoder.push(*b)).collect();
            prop_assert_eq!(found, vec![second]);
        }
    }
}
