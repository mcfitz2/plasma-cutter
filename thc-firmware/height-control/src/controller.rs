//! Decides who drives Z and how far the torch moves.
//!
//! `offset` is the number of steps the THC has added to FluidNC's own moves. If
//! it is positive, the torch is higher than FluidNC thinks. Z goes back to
//! FluidNC only when the offset is zero, so FluidNC's position stays true.

use arc_link::Reading;

use crate::settings::{Setting, Settings};
use crate::speed::SpeedMonitor;
use crate::voltage::{ArcVoltageMonitor, BadVoltage};

/// Time between two calls of [`Controller::tick`].
pub const PERIOD_US: u64 = 5_000;

/// FluidNC's Z must rest this long before the switch changes over.
const QUIET_US: u64 = 20_000;
/// More steps than this in one period are electrical noise. FluidNC's fastest Z
/// move makes 34.
const MAX_FLUIDNC_STEPS: i32 = 200;
/// The switch may read back wrong this many periods in a row.
const MAX_WRONG_READBACKS: u8 = 2;
/// Longest hold after a voltage jump, if the voltage does not come back.
const MAX_JUMP_HOLD_US: u64 = 500_000;
/// FluidNC may lower Z this far, in mm, while the torch is still too high.
const MAX_DOWN_BEFORE_HAND_BACK: f32 = 0.5;
/// A fault ends when height control and the arc have been off this long.
const FAULT_CLEAR_US: u64 = 1_000_000;
/// An input must agree this many periods in a row.
const DEBOUNCE: u8 = 3;

/// Whose step pulses reach the Z driver.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ZOwner {
    /// FluidNC, straight through.
    FluidNc,
    /// This board.
    Thc,
}

/// Why the height is frozen.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum HoldReason {
    /// `M63` came while the arc was still on.
    Disabled,
    /// XY slows down for a corner or stands still.
    Slow,
    /// The voltage jumped: the torch crosses a gap.
    Jump,
    /// Readings stopped, or the cutter board reports a fault.
    NoReadings,
    /// The voltage is not believable.
    OutOfRange,
}

/// What went wrong. FluidNC stops the motors and the torch.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Fault {
    /// The step switch did not follow, or its cable is off.
    Switch,
    /// Impossible number of steps from FluidNC.
    StepCount,
    /// This board restarted while height control was enabled.
    Restarted,
    /// FluidNC lowered Z before raising it far enough to hand back.
    LoweredTooSoon,
}

/// Where the controller is in a cut.
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum State {
    /// Reading the inputs for the first time.
    Starting,
    /// Height control is off.
    PassThrough,
    /// Enabled, but no arc yet.
    WaitingForArc,
    /// The arc is on. Waiting for a steady cut.
    Settling,
    /// Measuring the target voltage.
    Sampling,
    /// Correcting the height.
    Active,
    /// Height frozen.
    Hold(HoldReason),
    /// The arc is off. Undoing the correction.
    HandBack,
    /// Stopped after a fault.
    Fault(Fault),
}

/// Everything the controller looks at.
#[derive(Debug, Clone, Copy)]
pub struct Inputs<'a> {
    /// Time since start.
    pub now_us: u64,
    /// `M62 P0` is active.
    pub enable: bool,
    /// The cutter reports an arc.
    pub arc_on: bool,
    /// The switch says that this board drives Z.
    pub thc_selected: bool,
    /// FluidNC's Z steps since the last call, up is positive.
    pub fluidnc_z: i32,
    /// X steps since the last call.
    pub x: i32,
    /// Y steps since the last call.
    pub y: i32,
    /// Readings received since the last call.
    pub readings: &'a [Reading],
    /// The step generator is still busy.
    pub moving: bool,
}

/// What to do now.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Outputs {
    /// Set the switch to this. Stop the step generator whenever it changes.
    pub owner: ZOwner,
    /// Steps to add to the generator's target.
    pub move_by: i32,
    /// Level of the fault line to FluidNC.
    pub fault: bool,
}

#[derive(Debug, Clone, Copy, Default)]
struct Debounced {
    count: u8,
    on: bool,
}

impl Debounced {
    fn update(&mut self, raw: bool) -> bool {
        if raw == self.on {
            self.count = 0;
        } else {
            self.count += 1;
            if self.count >= DEBOUNCE {
                self.on = raw;
                self.count = 0;
            }
        }
        self.on
    }
}

/// The height controller.
#[derive(Debug, Clone)]
pub struct Controller {
    settings: Settings,
    state: State,
    since_us: u64,
    now_us: u64,
    /// Periods left to find out whether height control was already enabled.
    startup_periods: u8,
    enable: Debounced,
    arc: Debounced,
    voltage: ArcVoltageMonitor,
    speed: SpeedMonitor,
    owner: ZOwner,
    wrong_readbacks: u8,
    last_z_us: u64,
    offset: i32,
    offset_at_start: i32,
    part_step: f32,
    lowered: i32,
    target: f32,
    sample_sum: f32,
    sample_count: u16,
    before_jump: f32,
}

impl Controller {
    /// A controller that leaves Z to FluidNC until told otherwise.
    #[must_use]
    pub fn new(settings: Settings) -> Self {
        Self {
            settings,
            state: State::Starting,
            since_us: 0,
            now_us: 0,
            startup_periods: 2 * DEBOUNCE,
            enable: Debounced::default(),
            arc: Debounced::default(),
            voltage: ArcVoltageMonitor::default(),
            speed: SpeedMonitor::default(),
            owner: ZOwner::FluidNc,
            wrong_readbacks: 0,
            last_z_us: 0,
            offset: 0,
            offset_at_start: 0,
            part_step: 0.0,
            lowered: 0,
            target: 0.0,
            sample_sum: 0.0,
            sample_count: 0,
            before_jump: 0.0,
        }
    }

    /// The state now.
    #[must_use]
    pub fn state(&self) -> State {
        self.state
    }

    /// The settings in use.
    #[must_use]
    pub fn settings(&self) -> &Settings {
        &self.settings
    }

    /// Replaces the settings. Refused, with `false`, unless height control is off.
    pub fn change_settings(&mut self, settings: Settings) -> bool {
        let allowed = self.state == State::PassThrough;
        if allowed {
            self.settings = settings;
        }
        allowed
    }

    /// The last calibrated arc voltage, or `None` without fresh readings.
    #[must_use]
    pub fn volts(&self) -> Option<f32> {
        match self.voltage.volts(self.now_us, &self.settings) {
            Err(BadVoltage::NoReadings) => None,
            _ => Some(self.voltage.latest()),
        }
    }

    /// The voltage being held, in volts. Zero before the first cut.
    #[must_use]
    pub fn target(&self) -> f32 {
        self.target
    }

    /// XY speed in mm/s.
    #[must_use]
    pub fn xy_speed(&self) -> f32 {
        self.speed.speed()
    }

    /// Correction now, in mm. Positive is up.
    #[must_use]
    #[expect(clippy::cast_precision_loss, reason = "offsets are small")]
    pub fn offset_mm(&self) -> f32 {
        self.offset as f32 / self.settings.get(Setting::ZStepsPerMm)
    }

    /// Runs one period.
    pub fn tick(&mut self, inputs: &Inputs<'_>) -> Outputs {
        #[expect(clippy::cast_precision_loss, reason = "clamped to a small number")]
        let dt = inputs
            .now_us
            .saturating_sub(self.now_us)
            .clamp(1_000, 50_000) as f32
            / 1e6;
        self.now_us = inputs.now_us;
        let enable = self.enable.update(inputs.enable);
        let arc = self.arc.update(inputs.arc_on);
        for reading in inputs.readings {
            self.voltage.push(*reading, self.now_us, &self.settings);
        }
        self.speed.update(
            inputs.x,
            inputs.y,
            self.settings.get(Setting::XyStepsPerMm),
            dt,
        );
        if inputs.fluidnc_z != 0 {
            self.last_z_us = self.now_us;
        }

        let move_by = match self.check_hardware(inputs) {
            Err(fault) => {
                self.enter_fault(fault);
                0
            }
            Ok(()) => self.run(inputs, enable, arc, dt),
        };
        Outputs {
            owner: self.owner,
            move_by,
            fault: matches!(self.state, State::Fault(_)),
        }
    }

    fn check_hardware(&mut self, inputs: &Inputs<'_>) -> Result<(), Fault> {
        if inputs.thc_selected == (self.owner == ZOwner::Thc) {
            self.wrong_readbacks = 0;
        } else {
            self.wrong_readbacks = self.wrong_readbacks.saturating_add(1);
            if self.wrong_readbacks > MAX_WRONG_READBACKS {
                return Err(Fault::Switch);
            }
        }
        if self.owner == ZOwner::Thc && inputs.fluidnc_z.abs() > MAX_FLUIDNC_STEPS {
            return Err(Fault::StepCount);
        }
        Ok(())
    }

    /// The state machine. Returns the steps to add.
    fn run(&mut self, inputs: &Inputs<'_>, enable: bool, arc: bool, dt: f32) -> i32 {
        // FluidNC's own steps are repeated whenever this board drives Z.
        let follow = if self.owner == ZOwner::Thc {
            inputs.fluidnc_z
        } else {
            0
        };

        match self.state {
            State::Starting => {
                if enable {
                    self.enter_fault(Fault::Restarted);
                } else if self.startup_periods == 0 {
                    self.enter(State::PassThrough);
                }
                self.startup_periods = self.startup_periods.saturating_sub(1);
            }
            State::PassThrough => {
                if enable {
                    self.enter(State::WaitingForArc);
                }
            }
            State::WaitingForArc => {
                if !enable {
                    self.enter(State::PassThrough);
                } else if arc {
                    self.enter(State::Settling);
                }
            }
            State::Settling | State::Sampling if !(enable && arc) => self.leave_cut(enable),
            State::Settling => {
                if self.elapsed_ms() >= self.settings.get(Setting::SettleTime) {
                    self.speed.restart();
                    self.enter(State::Sampling);
                }
            }
            State::Sampling => self.sample(inputs),
            State::Active | State::Hold(_) if !arc => self.enter(State::HandBack),
            State::Active | State::Hold(_) => {
                let correction = match self.hold_reason(enable) {
                    Some(reason) => {
                        if self.state != State::Hold(reason) {
                            self.enter(State::Hold(reason));
                        }
                        0
                    }
                    None => {
                        if self.state != State::Active {
                            self.enter(State::Active);
                        }
                        self.correction(dt)
                    }
                };
                self.offset += correction;
                return follow + correction;
            }
            State::HandBack => return self.hand_back(inputs, enable && arc, enable, arc),
            State::Fault(_) => {
                if enable || arc {
                    self.since_us = self.now_us;
                } else if self.now_us - self.since_us >= FAULT_CLEAR_US {
                    self.enter(State::PassThrough);
                }
            }
        }
        follow
    }

    /// Measures the target, then takes over Z.
    fn sample(&mut self, inputs: &Inputs<'_>) {
        let steady = !self.speed.is_slow(self.settings.get(Setting::CornerSpeed))
            && self.voltage.volts(self.now_us, &self.settings).is_ok();
        if !steady {
            self.enter(State::Sampling);
            return;
        }
        if !inputs.readings.is_empty() {
            self.sample_sum += self.voltage.latest();
            self.sample_count += 1;
        }
        let ready = self.elapsed_ms() >= self.settings.get(Setting::SampleTime)
            && self.sample_count > 0
            && (self.owner == ZOwner::Thc || self.z_is_quiet());
        if !ready {
            return;
        }
        let fixed = self.settings.get(Setting::Target);
        self.target = if fixed > 0.0 {
            fixed
        } else {
            self.sample_sum / f32::from(self.sample_count)
        };
        self.offset_at_start = self.offset;
        self.part_step = 0.0;
        self.owner = ZOwner::Thc;
        self.enter(State::Active);
    }

    fn hold_reason(&mut self, enable: bool) -> Option<HoldReason> {
        if !enable {
            return Some(HoldReason::Disabled);
        }
        // Do not steer until the switch has confirmed.
        if self.wrong_readbacks > 0 {
            return Some(HoldReason::Disabled);
        }
        let volts = match self.voltage.volts(self.now_us, &self.settings) {
            Ok(volts) => volts,
            Err(BadVoltage::NoReadings) => return Some(HoldReason::NoReadings),
            Err(BadVoltage::OutOfRange) => return Some(HoldReason::OutOfRange),
        };
        let jump = self.settings.get(Setting::Jump);
        if self.state == State::Hold(HoldReason::Jump) {
            let still_high = volts > self.before_jump + jump / 2.0;
            if still_high && self.now_us - self.since_us < MAX_JUMP_HOLD_US {
                return Some(HoldReason::Jump);
            }
        } else if volts - self.voltage.earlier() > jump {
            self.before_jump = self.voltage.earlier();
            return Some(HoldReason::Jump);
        }
        self.speed
            .is_slow(self.settings.get(Setting::CornerSpeed))
            .then_some(HoldReason::Slow)
    }

    /// Steps for this period. Too much voltage means the torch is too high.
    fn correction(&mut self, dt: f32) -> i32 {
        let Ok(volts) = self.voltage.volts(self.now_us, &self.settings) else {
            return 0;
        };
        let error = volts - self.target;
        if error.abs() <= self.settings.get(Setting::Deadband) {
            return 0;
        }
        let limit = self.settings.get(Setting::CorrectionSpeed);
        let speed = (-self.settings.get(Setting::Gain) * error).clamp(-limit, limit);
        let steps_per_mm = self.settings.get(Setting::ZStepsPerMm);
        let wanted = speed * steps_per_mm * dt + self.part_step;
        #[expect(clippy::cast_possible_truncation, reason = "at most 2000 steps")]
        let steps = wanted as i32;
        #[expect(clippy::cast_precision_loss, reason = "at most 2000 steps")]
        {
            self.part_step = wanted - steps as f32;
        }
        #[expect(clippy::cast_possible_truncation, reason = "at most 20,000 steps")]
        let (up, down) = (
            (self.settings.get(Setting::MaxUp) * steps_per_mm) as i32,
            (self.settings.get(Setting::MaxDown) * steps_per_mm) as i32,
        );
        let moved = self.offset - self.offset_at_start;
        (moved + steps).clamp(-down, up) - moved
    }

    /// Undoes the correction. A low torch rises at once. A high torch stays, and
    /// FluidNC's next upward steps are swallowed instead.
    fn hand_back(&mut self, inputs: &Inputs<'_>, new_cut: bool, enable: bool, arc: bool) -> i32 {
        let mut steps = inputs.fluidnc_z;
        if self.offset < 0 {
            steps -= self.offset;
            self.offset = 0;
        } else if self.offset > 0 {
            let swallowed = inputs.fluidnc_z.clamp(0, self.offset);
            self.offset -= swallowed;
            steps -= swallowed;
            if !arc && inputs.fluidnc_z < 0 {
                self.lowered -= inputs.fluidnc_z;
                #[expect(clippy::cast_precision_loss, reason = "small step counts")]
                let lowered_mm = self.lowered as f32 / self.settings.get(Setting::ZStepsPerMm);
                if lowered_mm > MAX_DOWN_BEFORE_HAND_BACK {
                    self.enter_fault(Fault::LoweredTooSoon);
                    return 0;
                }
            }
        }
        if new_cut {
            self.enter(State::Settling);
        } else if self.offset == 0 && steps == 0 && !inputs.moving && self.z_is_quiet() {
            self.owner = ZOwner::FluidNc;
            self.enter(if enable {
                State::WaitingForArc
            } else {
                State::PassThrough
            });
        }
        steps
    }

    fn leave_cut(&mut self, enable: bool) {
        self.enter(match (self.owner, enable) {
            (ZOwner::Thc, _) => State::HandBack,
            (ZOwner::FluidNc, true) => State::WaitingForArc,
            (ZOwner::FluidNc, false) => State::PassThrough,
        });
    }

    fn enter_fault(&mut self, fault: Fault) {
        // Keep the first cause.
        if !matches!(self.state, State::Fault(_)) {
            self.state = State::Fault(fault);
        }
        self.since_us = self.now_us;
        self.owner = ZOwner::FluidNc;
        self.offset = 0;
    }

    fn enter(&mut self, state: State) {
        self.state = state;
        self.since_us = self.now_us;
        self.lowered = 0;
        self.sample_sum = 0.0;
        self.sample_count = 0;
    }

    #[expect(clippy::cast_precision_loss, reason = "precise enough for delays")]
    fn elapsed_ms(&self) -> f32 {
        (self.now_us - self.since_us) as f32 / 1000.0
    }

    fn z_is_quiet(&self) -> bool {
        self.now_us - self.last_z_us >= QUIET_US
    }
}
