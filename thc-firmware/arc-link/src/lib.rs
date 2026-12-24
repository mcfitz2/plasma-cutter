//! What the cutter board and the THC board must agree on.
//!
//! The cutter board turns ADC samples into a [`Reading`] with [`measure`], and
//! sends it as a [`frame::Frame`]. The THC board gets it back with a
//! [`frame::Decoder`]. Nothing here touches hardware, so it is tested on a PC.
#![cfg_attr(not(test), no_std)]

pub mod frame;
pub mod measure;

/// Serial speed of the link. The optocoupler sets this limit.
pub const BAUD: u32 = 9600;

/// Time from the start of one frame to the start of the next.
///
/// A frame takes 4.17 ms to send. The rest is a silent gap, which lets a
/// receiver that joins in the middle find the start of the next frame.
pub const FRAME_PERIOD_MS: u64 = 5;

/// Arc voltage in steps of 10 mV, before any calibration against a meter.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Default)]
pub struct ArcVoltage(u16);

impl ArcVoltage {
    /// Makes a voltage from a number of 10 mV steps.
    #[must_use]
    pub const fn from_centivolts(centivolts: u16) -> Self {
        Self(centivolts)
    }

    /// The voltage as a number of 10 mV steps.
    #[must_use]
    pub const fn centivolts(self) -> u16 {
        self.0
    }
}

/// The result of one measuring period.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Reading {
    /// A normal reading.
    Valid(ArcVoltage),
    /// The ADC hit its top value, so the real voltage is at least this high.
    Clipped(ArcVoltage),
    /// The ADC reported a failed conversion. There is no usable voltage.
    AdcFault,
}
