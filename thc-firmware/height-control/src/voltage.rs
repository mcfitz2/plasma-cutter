//! Smooths the arc voltage and spots readings that must not steer the torch.

use arc_link::Reading;

use crate::settings::{Setting, Settings};

/// Readings come every 5 ms. After this long without one the link is down.
const TIMEOUT_US: u64 = 25_000;
/// Weight of each new reading.
const SMOOTHING: f32 = 0.15;
/// Readings compared to find a jump: 50 ms.
const HISTORY: usize = 10;

/// What is wrong with the voltage.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum BadVoltage {
    /// No good reading for 25 ms, or the cutter board reports a fault.
    NoReadings,
    /// Outside the believable range.
    OutOfRange,
}

/// The arc voltage as the controller sees it.
#[derive(Debug, Clone, Default)]
pub struct ArcVoltageMonitor {
    last_good_us: Option<u64>,
    clipped: bool,
    latest: f32,
    smoothed: Option<f32>,
    history: [f32; HISTORY],
}

impl ArcVoltageMonitor {
    /// Takes one reading from the cutter board.
    pub fn push(&mut self, reading: Reading, now_us: u64, settings: &Settings) {
        let (raw, clipped) = match reading {
            Reading::Valid(v) => (v, false),
            Reading::Clipped(v) => (v, true),
            Reading::AdcFault => return,
        };
        // After a gap, start again instead of blending with old values.
        if self.is_stale(now_us) {
            self.smoothed = None;
        }
        self.last_good_us = Some(now_us);
        self.clipped = clipped;
        self.latest = f32::from(raw.centivolts()) / 100.0 * settings.get(Setting::VoltScale)
            + settings.get(Setting::VoltOffset);
        let smoothed = match self.smoothed {
            Some(old) => {
                self.history.rotate_left(1);
                self.history[HISTORY - 1] = old;
                old + SMOOTHING * (self.latest - old)
            }
            None => {
                self.history = [self.latest; HISTORY];
                self.latest
            }
        };
        self.smoothed = Some(smoothed);
    }

    /// The smoothed voltage, if it can be trusted.
    ///
    /// # Errors
    ///
    /// Says what is wrong if it can't.
    pub fn volts(&self, now_us: u64, settings: &Settings) -> Result<f32, BadVoltage> {
        let volts = match self.smoothed {
            Some(volts) if !self.is_stale(now_us) => volts,
            _ => return Err(BadVoltage::NoReadings),
        };
        let believable = settings.get(Setting::MinVolts)..=settings.get(Setting::MaxVolts);
        if self.clipped || !believable.contains(&volts) || !believable.contains(&self.latest) {
            return Err(BadVoltage::OutOfRange);
        }
        Ok(volts)
    }

    /// The last reading, calibrated but not smoothed.
    #[must_use]
    pub fn latest(&self) -> f32 {
        self.latest
    }

    /// The smoothed voltage 50 ms ago.
    #[must_use]
    pub fn earlier(&self) -> f32 {
        self.history[0]
    }

    fn is_stale(&self, now_us: u64) -> bool {
        self.last_good_us
            .is_none_or(|last| now_us.saturating_sub(last) > TIMEOUT_US)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use arc_link::ArcVoltage;

    fn valid(volts: u16) -> Reading {
        Reading::Valid(ArcVoltage::from_centivolts(volts * 100))
    }

    #[test]
    fn silence_and_adc_faults_both_count_as_no_readings() {
        let settings = Settings::default();
        let mut monitor = ArcVoltageMonitor::default();
        assert_eq!(monitor.volts(0, &settings), Err(BadVoltage::NoReadings));
        monitor.push(valid(120), 1_000, &settings);
        assert_eq!(monitor.volts(20_000, &settings), Ok(120.0));
        monitor.push(Reading::AdcFault, 26_000, &settings);
        assert_eq!(
            monitor.volts(27_000, &settings),
            Err(BadVoltage::NoReadings)
        );
    }

    #[test]
    fn a_gap_restarts_the_smoothing() {
        let settings = Settings::default();
        let mut monitor = ArcVoltageMonitor::default();
        monitor.push(valid(120), 0, &settings);
        monitor.push(valid(90), 1_000_000, &settings);
        assert_eq!(monitor.volts(1_000_000, &settings), Ok(90.0));
    }

    #[test]
    fn open_circuit_voltage_is_out_of_range_at_once() {
        let settings = Settings::default();
        let mut monitor = ArcVoltageMonitor::default();
        monitor.push(valid(120), 0, &settings);
        monitor.push(valid(300), 5_000, &settings);
        assert_eq!(monitor.volts(5_000, &settings), Err(BadVoltage::OutOfRange));
    }
}
