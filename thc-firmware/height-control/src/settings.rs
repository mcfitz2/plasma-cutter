//! Tuning values, their limits, and how they are stored.

/// Every value that can be changed from the setup console.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
#[repr(usize)]
pub enum Setting {
    /// Arc voltage to hold. Zero means: measure it at the start of each cut.
    Target,
    /// No correction while the voltage is this close to the target.
    Deadband,
    /// Correction speed for each volt of error.
    Gain,
    /// Highest correction speed.
    CorrectionSpeed,
    /// Acceleration of the step generator.
    ZAcceleration,
    /// Highest speed of the step generator, which also repeats FluidNC's moves.
    ZSpeed,
    /// Z motor steps per millimeter, as in FluidNC.
    ZStepsPerMm,
    /// X and Y motor steps per millimeter, as in FluidNC.
    XyStepsPerMm,
    /// Level of the direction pin when Z moves up: 0 or 1.
    UpLevel,
    /// Farthest the torch may rise above the height the cut started at.
    MaxUp,
    /// Farthest the torch may sink below the height the cut started at.
    MaxDown,
    /// Wait after the arc is on and height control is enabled.
    SettleTime,
    /// How long to measure the target voltage.
    SampleTime,
    /// A rise this big within 50 ms means the torch is crossing a gap.
    Jump,
    /// Height is held below this part of the cutting speed.
    CornerSpeed,
    /// Lowest believable arc voltage.
    MinVolts,
    /// Highest believable arc voltage.
    MaxVolts,
    /// Correction factor from the calibration against a meter.
    VoltScale,
    /// Correction added after the factor.
    VoltOffset,
}

/// Name, limits and starting value of a [`Setting`].
#[derive(Debug)]
pub struct Spec {
    /// Name on the console.
    pub name: &'static str,
    /// Unit, for display.
    pub unit: &'static str,
    /// Lowest value accepted.
    pub min: f32,
    /// Highest value accepted.
    pub max: f32,
    /// Value on a new board.
    pub default: f32,
}

const COUNT: usize = 19;

const fn spec(name: &'static str, unit: &'static str, min: f32, max: f32, default: f32) -> Spec {
    Spec {
        name,
        unit,
        min,
        max,
        default,
    }
}

/// In the order of [`Setting`].
static SPECS: [Spec; COUNT] = [
    spec("target", "V (0 = measure)", 0.0, 220.0, 0.0),
    spec("deadband", "V", 0.2, 10.0, 1.5),
    spec("gain", "mm/s per V", 0.05, 2.0, 0.35),
    spec("correction_speed", "mm/s", 1.0, 40.0, 12.0),
    spec("z_accel", "mm/s2", 50.0, 2000.0, 300.0),
    spec("z_speed", "mm/s", 5.0, 100.0, 45.0),
    spec("z_steps", "steps/mm", 10.0, 1000.0, 160.0),
    spec("xy_steps", "steps/mm", 10.0, 1000.0, 106.6667),
    spec("up_level", "0 or 1", 0.0, 1.0, 0.0),
    spec("max_up", "mm", 0.5, 20.0, 8.0),
    spec("max_down", "mm", 0.1, 10.0, 3.0),
    spec("settle", "ms", 0.0, 5000.0, 300.0),
    spec("sample", "ms", 50.0, 2000.0, 200.0),
    spec("jump", "V in 50 ms", 1.0, 100.0, 5.0),
    spec("corner", "% of cut speed", 0.0, 100.0, 80.0),
    spec("min_volts", "V", 20.0, 150.0, 50.0),
    spec("max_volts", "V", 100.0, 300.0, 250.0),
    spec("volt_scale", "", 0.5, 2.0, 1.0),
    spec("volt_offset", "V", -20.0, 20.0, 0.0),
];

/// Why a value was not accepted.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct OutOfRange;

impl core::fmt::Display for OutOfRange {
    fn fmt(&self, f: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        f.write_str("value out of range")
    }
}

impl core::error::Error for OutOfRange {}

impl Setting {
    /// All settings, in storage order.
    pub const ALL: [Self; COUNT] = [
        Self::Target,
        Self::Deadband,
        Self::Gain,
        Self::CorrectionSpeed,
        Self::ZAcceleration,
        Self::ZSpeed,
        Self::ZStepsPerMm,
        Self::XyStepsPerMm,
        Self::UpLevel,
        Self::MaxUp,
        Self::MaxDown,
        Self::SettleTime,
        Self::SampleTime,
        Self::Jump,
        Self::CornerSpeed,
        Self::MinVolts,
        Self::MaxVolts,
        Self::VoltScale,
        Self::VoltOffset,
    ];

    /// Name, limits and starting value.
    #[must_use]
    pub fn spec(self) -> &'static Spec {
        &SPECS[self as usize]
    }

    /// Finds a setting by its console name.
    #[must_use]
    pub fn from_name(name: &str) -> Option<Self> {
        Self::ALL.into_iter().find(|s| s.spec().name == name)
    }
}

/// A full set of values, each within its limits.
#[derive(Debug, Clone, PartialEq)]
pub struct Settings([f32; COUNT]);

impl Default for Settings {
    fn default() -> Self {
        Self(Setting::ALL.map(|s| s.spec().default))
    }
}

impl Settings {
    /// Length of the stored form, in 32-bit words.
    pub const STORED_LEN: usize = COUNT + 2;
    /// Change the last digit when the settings or their order change, so that
    /// older stored values are not misread.
    const MAGIC: u32 = u32::from_be_bytes(*b"THC1");

    /// The value of one setting.
    #[must_use]
    pub fn get(&self, setting: Setting) -> f32 {
        self.0[setting as usize]
    }

    /// Changes one setting.
    ///
    /// # Errors
    ///
    /// Returns [`OutOfRange`] and changes nothing if the value is outside the
    /// limits or not a number.
    pub fn set(&mut self, setting: Setting, value: f32) -> Result<(), OutOfRange> {
        let spec = setting.spec();
        if !(spec.min..=spec.max).contains(&value) {
            return Err(OutOfRange);
        }
        self.0[setting as usize] = value;
        Ok(())
    }

    /// The form to write to flash.
    #[must_use]
    pub fn to_words(&self) -> [u32; Self::STORED_LEN] {
        let mut words = [Self::MAGIC; Self::STORED_LEN];
        for (word, value) in words[1..].iter_mut().zip(self.0) {
            *word = value.to_bits();
        }
        words[COUNT + 1] = crc32(&words[..=COUNT]);
        words
    }

    /// Reads the stored form. `None` if it is blank, damaged or out of range.
    #[must_use]
    pub fn from_words(words: &[u32; Self::STORED_LEN]) -> Option<Self> {
        if words[0] != Self::MAGIC || words[COUNT + 1] != crc32(&words[..=COUNT]) {
            return None;
        }
        let mut settings = Self::default();
        for (setting, word) in Setting::ALL.into_iter().zip(&words[1..]) {
            settings.set(setting, f32::from_bits(*word)).ok()?;
        }
        Some(settings)
    }
}

fn crc32(words: &[u32]) -> u32 {
    !words
        .iter()
        .flat_map(|word| word.to_le_bytes())
        .fold(!0, |crc, byte| {
            (0..8).fold(crc ^ u32::from(byte), |crc, _| {
                if crc & 1 == 1 {
                    (crc >> 1) ^ 0xEDB8_8320
                } else {
                    crc >> 1
                }
            })
        })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn defaults_are_within_their_limits_and_names_are_unique() {
        for (i, setting) in Setting::ALL.into_iter().enumerate() {
            assert_eq!(setting as usize, i);
            let spec = setting.spec();
            assert!(
                Settings::default().set(setting, spec.default).is_ok(),
                "{}",
                spec.name
            );
            assert_eq!(Setting::from_name(spec.name), Some(setting));
        }
    }

    #[test]
    fn bad_values_are_refused() {
        let mut settings = Settings::default();
        for value in [f32::NAN, f32::INFINITY, -1.0, 1000.0] {
            assert_eq!(settings.set(Setting::Gain, value), Err(OutOfRange));
        }
        assert_eq!(settings, Settings::default());
    }

    #[test]
    fn stored_settings_come_back() {
        let mut settings = Settings::default();
        settings.set(Setting::VoltScale, 1.03).unwrap();
        assert_eq!(Settings::from_words(&settings.to_words()), Some(settings));
    }

    #[test]
    fn blank_or_damaged_flash_is_refused() {
        assert_eq!(
            Settings::from_words(&[u32::MAX; Settings::STORED_LEN]),
            None
        );
        let good = Settings::default().to_words();
        for i in 0..good.len() {
            let mut bad = good;
            bad[i] ^= 0x10;
            assert_eq!(Settings::from_words(&bad), None, "word {i}");
        }
    }

    #[test]
    fn crc_matches_its_published_check_value() {
        // CRC-32 of the eight bytes "12345678".
        let words = [u32::from_le_bytes(*b"1234"), u32::from_le_bytes(*b"5678")];
        assert_eq!(crc32(&words), 0x9AE0_DAAF);
    }
}
