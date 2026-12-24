//! Reads a hardware pulse counter that jumps back to zero at its limits.

/// The limit to set in the hardware, in both directions.
pub const LIMIT: i16 = i16::MAX;

/// Turns counter values into the number of pulses since the last look.
#[derive(Debug, Clone, Default)]
pub struct PulseCounter {
    last: i16,
}

impl PulseCounter {
    /// Pulses since the last call. Right as long as there were fewer than 16,000.
    pub fn delta(&mut self, now: i16) -> i32 {
        let delta = i32::from(now) - i32::from(self.last);
        self.last = now;
        let limit = i32::from(LIMIT);
        if delta < -limit / 2 {
            delta + limit
        } else if delta > limit / 2 {
            delta - limit
        } else {
            delta
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use proptest::prelude::*;

    proptest! {
        #[test]
        fn no_pulse_is_lost_at_the_limits(moves in proptest::collection::vec(-15_000..15_000_i32, 1..200)) {
            let mut counter = PulseCounter::default();
            let mut hardware = 0_i32;
            for pulses in moves {
                hardware = (hardware + pulses) % i32::from(LIMIT);
                let value = i16::try_from(hardware).unwrap();
                prop_assert_eq!(counter.delta(value), pulses);
            }
        }
    }
}
