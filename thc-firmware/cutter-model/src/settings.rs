//! What can be changed from the console. Nothing is saved: a restart gives the starting values.

use core::fmt;

/// One adjustable number.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Setting {
    /// Arc voltage at the right torch height.
    CutVolts,
    /// How much the arc voltage rises per millimetre of extra gap.
    VoltsPerMm,
    /// Z motor steps per millimetre.
    ZSteps,
    /// Level of the direction pin that means up.
    UpLevel,
    /// Time from trigger to arc OK.
    StartDelay,
    /// How far the plate waves up and down, each way.
    Warp,
    /// Time for one full wave of the plate.
    WarpPeriod,
    /// Correction for the voltage output, found with a meter.
    Trim,
}

/// Name, unit, range and starting value of a setting.
#[derive(Debug, Clone, Copy)]
pub struct Spec {
    /// The name typed on the console.
    pub name: &'static str,
    /// The unit, for the list.
    pub unit: &'static str,
    /// Smallest allowed value.
    pub min: f32,
    /// Largest allowed value.
    pub max: f32,
    /// Value after a restart.
    pub default: f32,
}

const fn spec(name: &'static str, unit: &'static str, min: f32, max: f32, default: f32) -> Spec {
    Spec {
        name,
        unit,
        min,
        max,
        default,
    }
}

/// In the order of [`Setting::ALL`]. The Z values match the THC board's starting values.
const SPECS: [Spec; 8] = [
    spec("cut_volts", "V", 20.0, 250.0, 120.0),
    spec("volts_per_mm", "V/mm", 0.0, 50.0, 8.0),
    spec("z_steps", "steps/mm", 10.0, 1000.0, 160.0),
    spec("up_level", "0 or 1", 0.0, 1.0, 0.0),
    spec("start_delay", "ms", 0.0, 5000.0, 400.0),
    spec("warp", "mm", 0.0, 5.0, 1.0),
    spec("warp_period", "s", 1.0, 120.0, 10.0),
    spec("trim", "", 0.8, 1.25, 1.0),
];

impl Setting {
    /// Every setting, in the order they are listed.
    pub const ALL: [Self; 8] = [
        Self::CutVolts,
        Self::VoltsPerMm,
        Self::ZSteps,
        Self::UpLevel,
        Self::StartDelay,
        Self::Warp,
        Self::WarpPeriod,
        Self::Trim,
    ];

    /// Name, unit, range and starting value.
    #[must_use]
    pub const fn spec(self) -> Spec {
        SPECS[self as usize]
    }

    /// Finds a setting by the name typed on the console.
    #[must_use]
    pub fn from_name(name: &str) -> Option<Self> {
        Self::ALL
            .into_iter()
            .find(|setting| setting.spec().name == name)
    }
}

/// A value outside the setting's range.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct OutOfRange;

impl fmt::Display for OutOfRange {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str("value out of range")
    }
}

/// All the settings.
#[derive(Debug, Clone, PartialEq)]
pub struct Settings([f32; 8]);

impl Default for Settings {
    fn default() -> Self {
        Self(SPECS.map(|spec| spec.default))
    }
}

impl Settings {
    /// The value of one setting.
    #[must_use]
    pub const fn get(&self, setting: Setting) -> f32 {
        self.0[setting as usize]
    }

    /// Changes one setting.
    ///
    /// # Errors
    /// Refuses values outside the setting's range, and anything that is not a number.
    pub fn set(&mut self, setting: Setting, value: f32) -> Result<(), OutOfRange> {
        let spec = setting.spec();
        if !(spec.min..=spec.max).contains(&value) {
            return Err(OutOfRange);
        }
        self.0[setting as usize] = value;
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_setting_starts_inside_its_range_and_is_found_by_name() {
        let settings = Settings::default();
        for setting in Setting::ALL {
            let spec = setting.spec();
            assert!(
                (spec.min..=spec.max).contains(&settings.get(setting)),
                "{}",
                spec.name
            );
            assert_eq!(Setting::from_name(spec.name), Some(setting));
        }
    }

    #[test]
    fn values_outside_the_range_are_refused() {
        let mut settings = Settings::default();
        assert_eq!(settings.set(Setting::Warp, 9.0), Err(OutOfRange));
        assert_eq!(settings.set(Setting::Warp, f32::NAN), Err(OutOfRange));
        assert_eq!(settings.set(Setting::Warp, 0.0), Ok(()));
        assert_eq!(settings.get(Setting::Warp), 0.0);
    }
}
