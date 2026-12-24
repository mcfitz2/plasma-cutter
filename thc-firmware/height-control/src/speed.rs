//! Watches the XY speed, to hold the height at corners.

/// Below this the torch counts as standing still, in mm/s.
const STANDSTILL: f32 = 2.0;
/// How fast the remembered cutting speed fades, per second. This lets a lower
/// feed rate become the new normal.
const FADE: f32 = 0.1;

/// Measures XY speed and remembers the cutting speed.
#[derive(Debug, Clone, Default)]
pub struct SpeedMonitor {
    speed: f32,
    cutting: f32,
}

impl SpeedMonitor {
    /// Takes the X and Y steps of the last `dt` seconds.
    #[expect(clippy::cast_precision_loss, reason = "step counts are small")]
    pub fn update(&mut self, x: i32, y: i32, steps_per_mm: f32, dt: f32) {
        let (x, y) = (x as f32, y as f32);
        let now = libm::sqrtf(x * x + y * y) / steps_per_mm / dt;
        self.speed += 0.2 * (now - self.speed);
        self.cutting = (self.cutting * (1.0 - FADE * dt)).max(self.speed);
    }

    /// Forgets the cutting speed. Call it when a cut starts.
    pub fn restart(&mut self) {
        self.cutting = self.speed;
    }

    /// Speed now, in mm/s.
    #[must_use]
    pub fn speed(&self) -> f32 {
        self.speed
    }

    /// True at a corner or a stop. `percent` is the part of the cutting speed
    /// that still counts as cutting.
    #[must_use]
    pub fn is_slow(&self, percent: f32) -> bool {
        self.speed < STANDSTILL || self.speed < self.cutting * percent / 100.0
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn run(monitor: &mut SpeedMonitor, mm_per_s: f32, seconds: f32) {
        #[expect(clippy::cast_possible_truncation)]
        for _ in 0..(seconds * 200.0) as i32 {
            monitor.update((mm_per_s * 100.0 * 0.005) as i32, 0, 100.0, 0.005);
        }
    }

    #[test]
    fn corners_are_slow_and_straights_are_not() {
        let mut monitor = SpeedMonitor::default();
        run(&mut monitor, 50.0, 0.5);
        assert!(!monitor.is_slow(80.0));
        run(&mut monitor, 20.0, 0.1);
        assert!(monitor.is_slow(80.0));
        run(&mut monitor, 50.0, 0.5);
        assert!(!monitor.is_slow(80.0));
    }

    #[test]
    fn a_lower_feed_rate_becomes_normal_but_a_stop_never_does() {
        let mut monitor = SpeedMonitor::default();
        run(&mut monitor, 50.0, 0.5);
        run(&mut monitor, 30.0, 10.0);
        assert!(!monitor.is_slow(80.0));
        run(&mut monitor, 0.0, 120.0);
        assert!(monitor.is_slow(80.0));
    }
}
