//! The pretend cutter itself.

use core::f32::consts::TAU;

use crate::settings::{Setting, Settings};

/// How often [`Cutter::tick`] is meant to run.
pub const PERIOD_US: u64 = 1_000;

/// The voltage output is a 12-bit PWM signal.
pub const PWM_MAX: u16 = 4095;

/// The arc voltage the cutter board reads when the PWM output is fully on.
///
/// 3.3 V through the fixture's 3 kΩ into the cutter board's 8.2 kΩ, read as if it
/// came through the board's 1 MΩ divider.
pub const FULL_SCALE_VOLTS: f32 = 3.3 * 1_008_200.0 / (3_000.0 + 8_200.0);

/// Who decides what the outputs do.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Mode {
    /// The model: trigger, delay, arc OK, voltage from the torch height.
    Auto,
    /// The console: `arc on`, `arc off` and `volts`.
    Manual,
}

/// What the pins say, once per tick.
#[derive(Debug, Clone, Copy)]
pub struct Inputs {
    /// Time since the start.
    pub now_us: u64,
    /// The torch start loop is closed.
    pub trigger: bool,
    /// Z steps since the last tick. Up is positive.
    pub z_steps: i32,
}

/// What the pins should do.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Outputs {
    /// Close the arc OK contact.
    pub arc_ok: bool,
    /// The arc voltage to pretend.
    pub volts: f32,
}

/// The pretend cutter.
#[derive(Debug, Clone)]
pub struct Cutter {
    settings: Settings,
    mode: Mode,
    manual: Outputs,
    trigger: bool,
    triggered_at_us: Option<u64>,
    /// When the arc lit, and where Z was then.
    lit: Option<(u64, i32)>,
    z: i32,
    plate_mm: f32,
    outputs: Outputs,
}

const OFF: Outputs = Outputs {
    arc_ok: false,
    volts: 0.0,
};

impl Cutter {
    /// A cutter with its arc off, behaving like a cutter.
    #[must_use]
    pub const fn new(settings: Settings) -> Self {
        Self {
            settings,
            mode: Mode::Auto,
            manual: OFF,
            trigger: false,
            triggered_at_us: None,
            lit: None,
            z: 0,
            plate_mm: 0.0,
            outputs: OFF,
        }
    }

    /// Reads the inputs and decides the outputs.
    pub fn tick(&mut self, inputs: &Inputs) -> Outputs {
        self.z = self.z.wrapping_add(inputs.z_steps);
        self.trigger = inputs.trigger;
        if inputs.trigger {
            let since = *self.triggered_at_us.get_or_insert(inputs.now_us);
            let delay_us = (self.settings.get(Setting::StartDelay) * 1000.0) as u64;
            if self.lit.is_none() && inputs.now_us - since >= delay_us {
                self.lit = Some((inputs.now_us, self.z));
            }
        } else {
            self.triggered_at_us = None;
            self.lit = None;
        }

        self.plate_mm = self.lit.map_or(0.0, |(lit_at_us, _)| {
            let seconds = (inputs.now_us - lit_at_us) as f32 / 1e6;
            let turns = seconds / self.settings.get(Setting::WarpPeriod);
            self.settings.get(Setting::Warp) * libm::sinf(TAU * (turns - libm::floorf(turns)))
        });
        self.outputs = match self.mode {
            Mode::Manual => self.manual,
            Mode::Auto if self.lit.is_some() => {
                let volts = self.settings.get(Setting::CutVolts)
                    + self.settings.get(Setting::VoltsPerMm) * self.gap_error_mm();
                Outputs {
                    arc_ok: true,
                    volts: volts.clamp(0.0, FULL_SCALE_VOLTS),
                }
            }
            Mode::Auto => OFF,
        };
        self.outputs
    }

    /// The PWM value for the present voltage.
    #[must_use]
    pub fn duty(&self) -> u16 {
        let part = self.outputs.volts * self.settings.get(Setting::Trim) / FULL_SCALE_VOLTS;
        // Between 0 and 4095 after the clamp, so the cast loses nothing.
        libm::roundf(part.clamp(0.0, 1.0) * f32::from(PWM_MAX)) as u16
    }

    /// Goes back to behaving like a cutter.
    pub const fn auto(&mut self) {
        self.mode = Mode::Auto;
    }

    /// Holds the arc OK contact closed or open, whatever the trigger does.
    pub const fn force_arc(&mut self, on: bool) {
        self.mode = Mode::Manual;
        self.manual.arc_ok = on;
    }

    /// Holds a fixed voltage, whatever the torch height.
    pub const fn force_volts(&mut self, volts: f32) {
        self.mode = Mode::Manual;
        self.manual.volts = volts.clamp(0.0, FULL_SCALE_VOLTS);
    }

    /// Calls the present Z position zero.
    pub const fn zero(&mut self) {
        if let Some((lit_at_us, z_then)) = self.lit {
            self.lit = Some((lit_at_us, z_then.wrapping_sub(self.z)));
        }
        self.z = 0;
    }

    /// The settings in use.
    #[must_use]
    pub const fn settings(&self) -> &Settings {
        &self.settings
    }

    /// Replaces the settings.
    pub fn change_settings(&mut self, settings: Settings) {
        self.settings = settings;
    }

    /// Who decides the outputs.
    #[must_use]
    pub const fn mode(&self) -> Mode {
        self.mode
    }

    /// Whether the torch start loop was closed at the last tick.
    #[must_use]
    pub const fn trigger(&self) -> bool {
        self.trigger
    }

    /// The outputs of the last tick.
    #[must_use]
    pub const fn outputs(&self) -> Outputs {
        self.outputs
    }

    /// Z steps counted since the start or the last `zero`. Up is positive.
    #[must_use]
    pub const fn z(&self) -> i32 {
        self.z
    }

    /// How far the torch has moved up since the arc lit. Zero with no arc.
    #[must_use]
    pub fn torch_mm(&self) -> f32 {
        self.lit.map_or(0.0, |(_, z_then)| {
            self.z.wrapping_sub(z_then) as f32 / self.settings.get(Setting::ZSteps)
        })
    }

    /// How far the plate has risen since the arc lit. Zero with no arc.
    #[must_use]
    pub const fn plate_mm(&self) -> f32 {
        self.plate_mm
    }

    /// How much wider the gap is than when the arc lit. A working height control keeps this near zero.
    #[must_use]
    pub fn gap_error_mm(&self) -> f32 {
        self.torch_mm() - self.plate_mm
    }
}
