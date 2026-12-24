//! Runs the controller and the step generator against a simulated machine: a Z
//! axis, FluidNC's own moves, a sheet that is not flat, and an arc whose voltage
//! follows the gap. The numbers are made up; the real arc will differ.

#![expect(
    clippy::cast_possible_truncation,
    clippy::cast_sign_loss,
    reason = "simulation"
)]

use std::collections::VecDeque;

use arc_link::{ArcVoltage, Reading};
use height_control::controller::{Controller, Fault, HoldReason, Inputs, PERIOD_US, State, ZOwner};
use height_control::settings::{Setting, Settings};
use height_control::steps::{PinChange, StepGenerator, TICK_HZ};

const STEPS_PER_MM: f64 = 160.0;
const TICKS: u32 = TICK_HZ / 200;
const CUT_HEIGHT: f64 = 1.5;
const CUT_VOLTS: f64 = 120.0;
const VOLTS_PER_MM: f64 = 8.0;
/// Readings take two periods to arrive: measuring, then sending.
const LINK_DELAY: usize = 2;

struct Machine {
    controller: Controller,
    generator: StepGenerator,
    owner: ZOwner,
    now_us: u64,
    /// Real torch height in steps.
    torch: i32,
    /// Where FluidNC believes the torch is, in steps.
    fluidnc: i32,
    fluidnc_goal: i32,
    fluidnc_rate: f64,
    fluidnc_part: f64,
    generator_up: bool,
    enable: bool,
    arc: bool,
    feed: f64,
    x: f64,
    x_steps: i32,
    sheet: fn(f64) -> f64,
    extra_volts: f64,
    link_up: bool,
    switch_works: bool,
    in_flight: VecDeque<Reading>,
    noise: u32,
    fault: bool,
    /// Extra counts in the next period, as from electrical noise.
    false_steps: i32,
}

impl Machine {
    fn new(sheet: fn(f64) -> f64) -> Self {
        Self::with(sheet, Settings::default())
    }

    fn with(sheet: fn(f64) -> f64, settings: Settings) -> Self {
        let mut machine = Self {
            generator: StepGenerator::new(&settings),
            controller: Controller::new(settings),
            owner: ZOwner::FluidNc,
            now_us: 0,
            torch: steps(20.0),
            fluidnc: steps(20.0),
            fluidnc_goal: steps(20.0),
            fluidnc_rate: 0.0,
            fluidnc_part: 0.0,
            generator_up: true,
            enable: false,
            arc: false,
            feed: 0.0,
            x: 0.0,
            x_steps: 0,
            sheet,
            extra_volts: 0.0,
            link_up: true,
            switch_works: true,
            in_flight: VecDeque::new(),
            noise: 1,
            fault: false,
            false_steps: 0,
        };
        machine.run(0.1);
        machine
    }

    fn gap(&self) -> f64 {
        f64::from(self.torch) / STEPS_PER_MM - (self.sheet)(self.x)
    }

    fn offset(&self) -> i32 {
        self.torch - self.fluidnc
    }

    /// Repeatable noise of about ±2 V.
    fn next_noise(&mut self) -> f64 {
        self.noise = self
            .noise
            .wrapping_mul(1_664_525)
            .wrapping_add(1_013_904_223);
        f64::from(self.noise >> 16) / 65_535.0 * 4.0 - 2.0
    }

    fn measure(&mut self) -> Reading {
        let volts = if self.arc {
            CUT_VOLTS
                + (self.gap() - CUT_HEIGHT) * VOLTS_PER_MM
                + self.extra_volts
                + self.next_noise()
        } else {
            0.0
        };
        Reading::Valid(ArcVoltage::from_centivolts((volts * 100.0).max(0.0) as u16))
    }

    /// Starts a FluidNC Z move, in mm and mm/s. It runs while time passes.
    fn fluidnc_move_to(&mut self, height: f64, speed: f64) {
        self.fluidnc_goal = steps(height);
        self.fluidnc_rate = speed * STEPS_PER_MM / f64::from(TICK_HZ);
    }

    fn period(&mut self) {
        let mut fluidnc_steps = 0;
        for _ in 0..TICKS {
            if self.fluidnc != self.fluidnc_goal {
                self.fluidnc_part += self.fluidnc_rate;
                if self.fluidnc_part >= 1.0 {
                    self.fluidnc_part -= 1.0;
                    let step = (self.fluidnc_goal - self.fluidnc).signum();
                    self.fluidnc += step;
                    fluidnc_steps += step;
                    if self.owner == ZOwner::FluidNc || !self.switch_works {
                        self.torch += step;
                    }
                }
            }
            match self.generator.tick() {
                PinChange::Direction { up } => self.generator_up = up,
                PinChange::StepHigh if self.owner == ZOwner::Thc && self.switch_works => {
                    self.torch += if self.generator_up { 1 } else { -1 };
                }
                _ => {}
            }
        }
        let dt = PERIOD_US as f64 / 1e6;
        self.now_us += PERIOD_US;
        self.x += self.feed * dt;
        let x_steps = (self.x * 106.6667) as i32;
        let x_moved = x_steps - self.x_steps;
        self.x_steps = x_steps;

        let measured = self.measure();
        self.in_flight.push_back(measured);
        let arrived = (self.in_flight.len() > LINK_DELAY)
            .then(|| self.in_flight.pop_front())
            .flatten()
            .filter(|_| self.link_up);

        let outputs = self.controller.tick(&Inputs {
            now_us: self.now_us,
            enable: self.enable,
            arc_on: self.arc,
            thc_selected: self.owner == ZOwner::Thc && self.switch_works,
            fluidnc_z: fluidnc_steps + std::mem::take(&mut self.false_steps),
            x: x_moved,
            y: 0,
            readings: arrived.as_slice(),
            moving: self.generator.is_moving(),
        });
        if outputs.owner != self.owner {
            self.generator.stop();
            self.owner = outputs.owner;
        }
        self.generator.move_by(outputs.move_by);
        self.fault = outputs.fault;
    }

    fn run(&mut self, seconds: f64) {
        for _ in 0..(seconds * 200.0).round() as u32 {
            self.period();
        }
    }

    /// Pierce, go to cut height, then `M62 P0` and move, as the G-code does.
    fn start_cut(&mut self) {
        let sheet = (self.sheet)(self.x);
        self.fluidnc_move_to(sheet + 3.8, 30.0);
        self.run(1.0);
        self.arc = true;
        self.run(0.4);
        self.fluidnc_move_to(sheet + CUT_HEIGHT, 30.0);
        self.run(0.2);
        self.enable = true;
        self.feed = 50.0;
        self.run(0.7);
        assert_eq!(self.controller.state(), State::Active);
        assert_eq!(self.owner, ZOwner::Thc);
    }

    /// `M5`, `M63 P0`, then raise Z.
    fn end_cut(&mut self) {
        self.arc = false;
        self.feed = 0.0;
        self.run(0.1);
        self.enable = false;
        self.fluidnc_move_to(f64::from(self.fluidnc) / STEPS_PER_MM + 20.0, 40.0);
        self.run(1.5);
    }
}

fn steps(mm: f64) -> i32 {
    (mm * STEPS_PER_MM).round() as i32
}

fn flat(_: f64) -> f64 {
    0.0
}

/// 4 mm of rise over 400 mm.
fn rising(x: f64) -> f64 {
    x * 0.01
}

fn falling(x: f64) -> f64 {
    -x * 0.01
}

#[test]
fn a_flat_sheet_keeps_its_cut_height() {
    let mut machine = Machine::new(flat);
    machine.start_cut();
    for _ in 0..2000 {
        machine.period();
        assert!(
            (machine.gap() - CUT_HEIGHT).abs() < 0.3,
            "{}",
            machine.gap()
        );
    }
}

#[test]
fn the_torch_follows_a_warped_sheet_up_and_down() {
    for sheet in [rising, falling] {
        let mut machine = Machine::new(sheet);
        machine.start_cut();
        // 5 s at 50 mm/s: the sheet moves 2.5 mm, still inside the limits.
        for _ in 0..1000 {
            machine.period();
            assert!(
                (machine.gap() - CUT_HEIGHT).abs() < 0.7,
                "{}",
                machine.gap()
            );
        }
        assert!(machine.offset().abs() > steps(1.5));
    }
}

#[test]
fn z_goes_back_to_fluidnc_with_no_step_lost() {
    for sheet in [rising, falling] {
        let mut machine = Machine::new(sheet);
        machine.start_cut();
        machine.run(4.0);
        assert_ne!(machine.offset(), 0);
        let height = machine.torch;
        machine.arc = false;
        machine.feed = 0.0;
        for _ in 0..40 {
            machine.period();
            assert!(
                machine.torch >= height - 2,
                "the torch must never dive after a cut"
            );
        }
        machine.end_cut();
        assert_eq!(machine.offset(), 0);
        assert_eq!(machine.owner, ZOwner::FluidNc);
        assert_eq!(machine.controller.state(), State::PassThrough);
        assert!(!machine.fault);
    }
}

#[test]
fn several_cuts_in_a_row_stay_true() {
    let mut machine = Machine::new(rising);
    for _ in 0..4 {
        machine.start_cut();
        machine.run(1.5);
        machine.end_cut();
        assert_eq!(machine.offset(), 0);
    }
}

#[test]
fn crossing_a_gap_does_not_make_the_torch_dive() {
    let mut machine = Machine::new(flat);
    machine.start_cut();
    machine.run(1.0);
    let before = machine.gap();
    machine.extra_volts = 30.0;
    let mut held = false;
    for _ in 0..40 {
        machine.period();
        held |= machine.controller.state() == State::Hold(HoldReason::Jump);
        assert!(before - machine.gap() < 0.3, "dived to {}", machine.gap());
    }
    assert!(held);
    machine.extra_volts = 0.0;
    machine.run(0.5);
    assert_eq!(machine.controller.state(), State::Active);
}

#[test]
fn the_height_freezes_at_a_corner() {
    let mut machine = Machine::new(flat);
    machine.start_cut();
    machine.run(1.0);
    machine.feed = 10.0;
    machine.run(0.1);
    assert_eq!(machine.controller.state(), State::Hold(HoldReason::Slow));
    machine.run(0.2);
    // A slow cut burns a wider slot, which raises the voltage slowly.
    let height = machine.torch;
    for _ in 0..100 {
        machine.extra_volts += 0.1;
        machine.period();
    }
    assert_eq!(machine.torch, height);
}

#[test]
fn the_height_freezes_when_readings_stop_and_recovers_when_they_return() {
    let mut machine = Machine::new(rising);
    machine.start_cut();
    machine.run(1.0);
    machine.link_up = false;
    machine.run(0.1);
    let height = machine.torch;
    machine.run(0.5);
    assert_eq!(
        machine.controller.state(),
        State::Hold(HoldReason::NoReadings)
    );
    assert_eq!(machine.torch, height);
    assert!(!machine.fault);
    machine.link_up = true;
    machine.run(0.5);
    assert_eq!(machine.controller.state(), State::Active);
}

#[test]
fn a_wrong_voltage_cannot_push_the_torch_past_its_limits() {
    let settings = Settings::default();
    let (up, down) = (settings.get(Setting::MaxUp), settings.get(Setting::MaxDown));
    for (volts, limit) in [
        (-30.0, steps(f64::from(up))),
        (4.0, -steps(f64::from(down))),
    ] {
        let mut machine = Machine::new(flat);
        machine.start_cut();
        for _ in 0..4000 {
            // Follows the torch, so the error never goes away. Too slow for a jump.
            let wanted = volts - (machine.gap() - CUT_HEIGHT) * VOLTS_PER_MM;
            machine.extra_volts += (wanted - machine.extra_volts).clamp(-0.1, 0.1);
            machine.period();
            assert!((-steps(3.0) - 5..=steps(8.0) + 5).contains(&machine.offset()));
        }
        assert!((machine.offset() - limit).abs() < 5, "{}", machine.offset());
    }
}

#[test]
fn m63_during_a_cut_freezes_the_height() {
    let mut machine = Machine::new(falling);
    machine.start_cut();
    machine.run(2.0);
    machine.enable = false;
    machine.run(0.1);
    let height = machine.torch;
    machine.run(0.5);
    assert_eq!(
        machine.controller.state(),
        State::Hold(HoldReason::Disabled)
    );
    assert_eq!(machine.torch, height);
}

#[test]
fn fluidnc_z_moves_during_a_cut_still_happen() {
    let mut machine = Machine::new(flat);
    let mut settings = Settings::default();
    settings.set(Setting::Deadband, 10.0).unwrap();
    assert!(machine.controller.change_settings(settings));
    machine.start_cut();
    machine.fluidnc_move_to(CUT_HEIGHT + 0.5, 5.0);
    machine.run(0.5);
    assert_eq!(machine.torch, steps(CUT_HEIGHT + 0.5));
}

#[test]
fn a_switch_that_does_not_follow_is_a_fault_and_z_stays_with_fluidnc() {
    let mut machine = Machine::new(flat);
    machine.fluidnc_move_to(CUT_HEIGHT, 40.0);
    machine.run(1.0);
    machine.switch_works = false;
    machine.arc = true;
    machine.enable = true;
    machine.feed = 50.0;
    let height = machine.torch;
    machine.run(1.0);
    assert_eq!(machine.controller.state(), State::Fault(Fault::Switch));
    assert!(machine.fault);
    assert_eq!((machine.owner, machine.torch), (ZOwner::FluidNc, height));
    // FluidNC's reset turns the torch and M62 off. Then the fault may clear.
    machine.arc = false;
    machine.run(2.0);
    assert!(machine.fault, "still enabled");
    machine.enable = false;
    machine.run(1.2);
    assert!(!machine.fault);
}

#[test]
fn noise_on_the_step_input_during_a_cut_is_a_fault() {
    let mut machine = Machine::new(flat);
    machine.start_cut();
    machine.false_steps = 200;
    machine.period();
    assert!(!machine.fault);
    machine.false_steps = -201;
    machine.period();
    assert_eq!(machine.controller.state(), State::Fault(Fault::StepCount));
    assert_eq!(machine.owner, ZOwner::FluidNc);
}

#[test]
fn a_restart_in_the_middle_of_a_cut_is_a_fault() {
    let mut machine = Machine::new(flat);
    machine.start_cut();
    machine.controller = Controller::new(Settings::default());
    machine.generator = StepGenerator::new(&Settings::default());
    machine.owner = ZOwner::FluidNc;
    machine.run(0.1);
    assert_eq!(machine.controller.state(), State::Fault(Fault::Restarted));
    assert!(machine.fault);
}

#[test]
fn lowering_z_before_the_hand_back_is_a_fault() {
    let mut machine = Machine::new(rising);
    machine.start_cut();
    machine.run(5.0);
    assert!(machine.offset() > steps(1.0));
    machine.arc = false;
    machine.feed = 0.0;
    machine.run(0.1);
    machine.enable = false;
    machine.fluidnc_move_to(f64::from(machine.fluidnc) / STEPS_PER_MM - 5.0, 5.0);
    machine.run(0.5);
    assert_eq!(
        machine.controller.state(),
        State::Fault(Fault::LoweredTooSoon)
    );
}

#[test]
fn a_fixed_target_is_used_instead_of_the_measured_one() {
    let mut settings = Settings::default();
    settings.set(Setting::Target, 128.0).unwrap();
    let mut machine = Machine::with(flat, settings);
    machine.start_cut();
    machine.run(4.0);
    // 8 V more at 8 V/mm is 1 mm higher.
    assert!(
        (machine.gap() - CUT_HEIGHT - 1.0).abs() < 0.35,
        "{}",
        machine.gap()
    );
}

#[test]
fn the_motor_never_leaves_fluidnc_without_an_arc() {
    let mut machine = Machine::new(flat);
    machine.enable = true;
    machine.feed = 50.0;
    for _ in 0..400 {
        machine.period();
        assert_eq!(machine.owner, ZOwner::FluidNc);
    }
}
