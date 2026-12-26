//! Whole pretend cuts, one millisecond at a time.

use cutter_model::cutter::{Cutter, FULL_SCALE_VOLTS, Inputs, Mode, PERIOD_US, PWM_MAX};
use cutter_model::settings::{Setting, Settings};

/// Runs the cutter for some time with a fixed trigger, moving Z by what `follow` returns each tick.
fn run(
    cutter: &mut Cutter,
    now_us: &mut u64,
    ms: u64,
    trigger: bool,
    mut follow: impl FnMut(&Cutter) -> i32,
) {
    for _ in 0..ms {
        let z_steps = follow(cutter);
        cutter.tick(&Inputs {
            now_us: *now_us,
            trigger,
            z_steps,
        });
        *now_us += PERIOD_US;
    }
}

#[test]
fn the_arc_lights_after_the_delay_and_goes_out_with_the_trigger() {
    let mut cutter = Cutter::new(Settings::default());
    let mut now = 0;
    run(&mut cutter, &mut now, 100, false, |_| 0);
    assert!(!cutter.outputs().arc_ok);
    assert_eq!(cutter.duty(), 0);

    run(&mut cutter, &mut now, 399, true, |_| 0);
    assert!(!cutter.outputs().arc_ok, "lit before the delay was over");
    run(&mut cutter, &mut now, 3, true, |_| 0);
    assert!(cutter.outputs().arc_ok);
    assert!((cutter.outputs().volts - 120.0).abs() < 0.1);

    run(&mut cutter, &mut now, 1, false, |_| 0);
    assert!(!cutter.outputs().arc_ok);
    assert_eq!(cutter.outputs().volts, 0.0);
}

#[test]
fn the_voltage_follows_the_torch_height() {
    let mut settings = Settings::default();
    settings.set(Setting::Warp, 0.0).unwrap();
    let mut cutter = Cutter::new(settings);
    let mut now = 0;
    run(&mut cutter, &mut now, 500, true, |_| 0);
    // 160 steps is 1 mm up: 8 V more.
    run(&mut cutter, &mut now, 160, true, |_| 1);
    assert!((cutter.outputs().volts - 128.0).abs() < 0.01);
    run(&mut cutter, &mut now, 320, true, |_| -1);
    assert!((cutter.outputs().volts - 112.0).abs() < 0.01);
}

#[test]
fn a_height_control_that_follows_the_voltage_keeps_the_gap() {
    let mut cutter = Cutter::new(Settings::default());
    let mut now = 0;
    // Left alone, the gap swings by the full warp.
    run(&mut cutter, &mut now, 3000, true, |_| 0);
    assert!(
        cutter.gap_error_mm().abs() > 0.9,
        "{}",
        cutter.gap_error_mm()
    );
    run(&mut cutter, &mut now, 10, false, |_| 0);

    // One step per millisecond towards 120 V is plenty to keep up.
    let follow = |cutter: &Cutter| match cutter.outputs() {
        outputs if !outputs.arc_ok => 0,
        outputs if outputs.volts > 120.2 => -1,
        outputs if outputs.volts < 119.8 => 1,
        _ => 0,
    };
    let mut worst = 0.0_f32;
    for _ in 0..20 {
        run(&mut cutter, &mut now, 1000, true, follow);
        worst = worst.max(cutter.gap_error_mm().abs());
    }
    assert!(worst < 0.05, "gap error {worst} mm");
    assert!(cutter.torch_mm().abs() <= 1.05);
}

#[test]
fn the_console_can_take_over_and_give_back() {
    let mut cutter = Cutter::new(Settings::default());
    let mut now = 0;
    cutter.force_arc(true);
    cutter.force_volts(100.0);
    run(&mut cutter, &mut now, 1, false, |_| 0);
    assert_eq!(cutter.mode(), Mode::Manual);
    assert!(cutter.outputs().arc_ok);
    let expected = (100.0 / FULL_SCALE_VOLTS * f32::from(PWM_MAX)).round() as u16;
    assert_eq!(cutter.duty(), expected);

    cutter.force_volts(1000.0);
    run(&mut cutter, &mut now, 1, false, |_| 0);
    assert_eq!(cutter.duty(), PWM_MAX);

    cutter.auto();
    run(&mut cutter, &mut now, 1, false, |_| 0);
    assert!(!cutter.outputs().arc_ok);
    assert_eq!(cutter.duty(), 0);
}

#[test]
fn zero_keeps_the_torch_height() {
    let mut settings = Settings::default();
    settings.set(Setting::Warp, 0.0).unwrap();
    let mut cutter = Cutter::new(settings);
    let mut now = 0;
    run(&mut cutter, &mut now, 500, true, |_| 0);
    run(&mut cutter, &mut now, 80, true, |_| 1);
    cutter.zero();
    assert_eq!(cutter.z(), 0);
    assert!((cutter.torch_mm() - 0.5).abs() < 1e-6);
}
