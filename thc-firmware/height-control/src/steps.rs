//! Makes step pulses with smooth starts and stops.
//!
//! [`StepGenerator::tick`] runs in a timer interrupt, so it uses whole numbers
//! only and no division.

use crate::settings::{Setting, Settings};

/// Ticks per second. A pulse is one tick high and at least one tick low.
pub const TICK_HZ: u32 = 40_000;
/// Fastest step rate: every other tick.
const MAX_STEPS_PER_TICK: f32 = 0.5;

/// Speeds are fractions of a step per tick with 28 bits after the point.
const ONE: i32 = 1 << 28;
/// Farther targets behave the same. The limit keeps the braking sum in range.
const FAR: i32 = 100_000;

/// What to do with the pins in this tick.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum PinChange {
    /// Nothing.
    None,
    /// End the step pulse.
    StepLow,
    /// Start a step pulse.
    StepHigh,
    /// Set the direction. The step follows in a later tick.
    Direction {
        /// True for up.
        up: bool,
    },
}

/// Follows a moving target position within speed and acceleration limits.
#[derive(Debug, Clone)]
pub struct StepGenerator {
    target: i32,
    position: i32,
    velocity: i32,
    phase: i32,
    max_velocity: i32,
    acceleration: i32,
    pulse_high: bool,
    direction_up: Option<bool>,
}

impl StepGenerator {
    /// A generator at rest at position zero.
    #[must_use]
    pub fn new(settings: &Settings) -> Self {
        let steps = settings.get(Setting::ZStepsPerMm);
        #[expect(clippy::cast_precision_loss, reason = "both numbers are exact in f32")]
        let (hz, one) = (TICK_HZ as f32, ONE as f32);
        let velocity = (settings.get(Setting::ZSpeed) * steps / hz).min(MAX_STEPS_PER_TICK);
        let acceleration = (settings.get(Setting::ZAcceleration) * steps / hz / hz).min(0.01);
        #[expect(
            clippy::cast_possible_truncation,
            reason = "both are at most half of ONE"
        )]
        Self {
            target: 0,
            position: 0,
            velocity: 0,
            phase: 0,
            max_velocity: ((velocity * one) as i32).max(1),
            acceleration: ((acceleration * one) as i32).max(1),
            pulse_high: false,
            direction_up: None,
        }
    }

    /// Moves the target by a number of steps, up if positive.
    pub fn move_by(&mut self, steps: i32) {
        self.target = self.target.saturating_add(steps);
    }

    /// Stops at once and forgets the rest of the move.
    pub fn stop(&mut self) {
        self.target = self.position;
        self.velocity = 0;
        self.phase = 0;
        // The direction pin may have to be set again.
        self.direction_up = None;
    }

    /// True until the last pulse has ended.
    #[must_use]
    pub fn is_moving(&self) -> bool {
        self.steps_to_go() != 0 || self.velocity != 0 || self.pulse_high
    }

    fn steps_to_go(&self) -> i32 {
        self.target - self.position
    }

    /// Runs one tick.
    pub fn tick(&mut self) -> PinChange {
        let was_high = core::mem::take(&mut self.pulse_high);
        let idle = if was_high {
            PinChange::StepLow
        } else {
            PinChange::None
        };

        let error = self.steps_to_go().clamp(-FAR, FAR);
        if error == 0 && self.velocity == 0 {
            self.phase = 0;
            return idle;
        }

        // Braking from v takes v^2 / 2a steps. Compare without dividing.
        let square = i64::from(self.velocity) * i64::from(self.velocity);
        let per_step = 2 * i64::from(self.acceleration) * i64::from(ONE);
        if error == 0 && square < per_step {
            self.velocity = 0;
            self.phase = 0;
            return idle;
        }
        let toward = if error == 0 {
            -self.velocity.signum()
        } else {
            error.signum()
        };
        let must_brake = self.velocity.signum() == toward
            && square >= per_step * i64::from(error.unsigned_abs());
        let push = if must_brake { -toward } else { toward };
        self.velocity =
            (self.velocity + push * self.acceleration).clamp(-self.max_velocity, self.max_velocity);
        if self.velocity == 0 && error != 0 {
            self.velocity = toward * self.acceleration;
        }

        self.phase += self.velocity;
        if self.phase.abs() < ONE {
            return idle;
        }
        // A step is due. If a pin needs a tick first, the phase keeps it due.
        if was_high {
            return PinChange::StepLow;
        }
        let up = self.phase > 0;
        if self.direction_up != Some(up) {
            self.direction_up = Some(up);
            return PinChange::Direction { up };
        }
        let step = if up { 1 } else { -1 };
        self.phase -= step * ONE;
        self.position += step;
        self.pulse_high = true;
        PinChange::StepHigh
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use proptest::prelude::*;

    /// Watches the pins like a stepper driver does.
    #[derive(Default)]
    struct Driver {
        position: i32,
        up: Option<bool>,
        high: bool,
        ticks_since_edge: u32,
    }

    impl Driver {
        fn apply(&mut self, change: PinChange) {
            self.ticks_since_edge += 1;
            match change {
                PinChange::None => assert!(!self.high, "pulse longer than one tick"),
                PinChange::StepLow => {
                    assert!(self.high);
                    self.high = false;
                    self.ticks_since_edge = 0;
                }
                PinChange::StepHigh => {
                    assert!(!self.high && self.ticks_since_edge >= 1);
                    self.high = true;
                    self.position += if self.up.expect("direction set first") {
                        1
                    } else {
                        -1
                    };
                }
                PinChange::Direction { up } => {
                    assert!(!self.high, "direction changed during a pulse");
                    self.up = Some(up);
                }
            }
        }
    }

    proptest! {
        #[test]
        fn every_move_ends_exactly_on_target(
            moves in proptest::collection::vec((-3000..3000_i32, 0..4000_u32), 1..12),
        ) {
            let mut generator = StepGenerator::new(&Settings::default());
            let mut driver = Driver::default();
            let mut sum = 0;
            for (steps, ticks) in moves {
                generator.move_by(steps);
                sum += steps;
                for _ in 0..ticks {
                    driver.apply(generator.tick());
                }
            }
            for _ in 0..400_000 {
                driver.apply(generator.tick());
            }
            prop_assert_eq!(generator.steps_to_go(), 0);
            prop_assert_eq!(driver.position, sum);
        }

        #[test]
        fn a_single_move_never_overshoots(steps in 1..5000_i32) {
            let mut generator = StepGenerator::new(&Settings::default());
            generator.move_by(steps);
            for _ in 0..400_000 {
                generator.tick();
                prop_assert!((0..=steps).contains(&generator.position));
            }
        }
    }

    #[test]
    fn speed_and_acceleration_stay_within_the_settings() {
        let settings = Settings::default();
        let mut generator = StepGenerator::new(&settings);
        generator.move_by(20_000);
        let mut at_100_ms = 0;
        let mut previous = 0;
        for tick in 1..=40_000 {
            generator.tick();
            if tick == 4_000 {
                at_100_ms = generator.position;
            }
            if tick == 36_000 {
                previous = generator.position;
            }
        }
        // 0.5 x 300 mm/s2 x (0.1 s)^2 = 1.5 mm = 240 steps
        assert!((235..=245).contains(&at_100_ms), "{at_100_ms}");
        // 45 mm/s x 160 steps/mm x 0.1 s = 720 steps
        assert!((715..=725).contains(&(generator.position - previous)));
    }

    #[test]
    fn stop_is_immediate() {
        let mut generator = StepGenerator::new(&Settings::default());
        generator.move_by(1000);
        for _ in 0..4000 {
            generator.tick();
        }
        generator.stop();
        let position = generator.position;
        for _ in 0..4000 {
            generator.tick();
        }
        assert_eq!(generator.position, position);
    }
}
