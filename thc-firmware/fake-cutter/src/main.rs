//! Fake cutter firmware: the bench fixture that stands in for the plasma cutter.
//!
//! The main loop runs every millisecond: it reads the torch start loop and the
//! Z step counter, asks the [`Cutter`] model what a cutter would do, and sets
//! the arc OK contact and the pretend arc voltage. All decisions are in the
//! `cutter-model` crate.
//!
//! Bench only. The fixture joins both sides of the cutter board's isolation
//! barrier, so the plasma cutter must be unplugged from the cutter board.
#![no_std]
#![no_main]

mod console;

use cutter_model::cutter::{Cutter, Inputs, PERIOD_US};
use cutter_model::settings::{Setting, Settings};
use esp_hal::clock::CpuClock;
use esp_hal::gpio::{DriveMode, Input, InputConfig, Level, Output, OutputConfig, Pull};
use esp_hal::ledc::channel::{self, ChannelHW, ChannelIFace};
use esp_hal::ledc::timer::{self, TimerIFace};
use esp_hal::ledc::{LSGlobalClkSource, Ledc, LowSpeed};
use esp_hal::pcnt::Unit;
use esp_hal::pcnt::channel::{CtrlMode, EdgeMode};
use esp_hal::time::{Duration, Instant, Rate};
use esp_hal::timer::timg::{MwdtStage, TimerGroup};
use esp_hal::uart::{Config as UartConfig, Uart};
use height_control::counter::{LIMIT, PulseCounter};

use console::{Console, Report};

esp_bootloader_esp_idf::esp_app_desc!();

const WATCHDOG: Duration = Duration::from_millis(100);
/// Ignores pulses shorter than 1.25 µs. FluidNC's are 4 µs.
const COUNTER_FILTER: u16 = 100;
/// The fastest the 80 MHz clock can count 12 bits.
const PWM_HZ: u32 = 19_500;

#[esp_hal::main]
fn main() -> ! {
    let p = esp_hal::init(esp_hal::Config::default().with_cpu_clock(CpuClock::max()));

    // First of all: no arc.
    let mut arc_ok = Output::new(p.GPIO27, Level::Low, OutputConfig::default());
    let mut led = Output::new(p.GPIO17, Level::Low, OutputConfig::default());

    let mut watchdog = TimerGroup::new(p.TIMG1).wdt;
    watchdog.set_timeout(MwdtStage::Stage0, WATCHDOG);
    watchdog.enable();

    // The board pulls this up. A closed torch start loop pulls it low.
    let trigger_low = Input::new(p.GPIO26, InputConfig::default());

    let mut ledc = Ledc::new(p.LEDC);
    ledc.set_global_slow_clock(LSGlobalClkSource::APBClk);
    let mut pwm_timer = ledc.timer::<LowSpeed>(timer::Number::Timer0);
    pwm_timer
        .configure(timer::config::Config {
            duty: timer::config::Duty::Duty12Bit,
            clock_source: timer::LSClockSource::APBClk,
            frequency: Rate::from_hz(PWM_HZ),
        })
        .expect("the clock can make this frequency");
    let mut volts = ledc.channel(channel::Number::Channel0, p.GPIO25);
    volts
        .configure(channel::config::Config {
            timer: &pwm_timer,
            duty_pct: 0,
            drive_mode: DriveMode::PushPull,
        })
        .expect("the timer is configured");

    let mut cutter = Cutter::new(Settings::default());

    // These two pins have no pull resistors: the interposer drives both lines.
    // With the cable off they float, and the count can drift.
    let z_counter = counter(Unit::new(p.PCNT0_UNIT0));
    let z_step = Input::new(p.GPIO35, InputConfig::default());
    let z_direction = Input::new(p.GPIO34, InputConfig::default());
    z_counter
        .channel0
        .set_edge_signal(z_step.peripheral_input());
    z_counter
        .channel0
        .set_ctrl_signal(z_direction.peripheral_input());
    z_counter
        .channel0
        .set_input_mode(EdgeMode::Hold, EdgeMode::Increment);
    set_up_level(&z_counter, cutter.settings());

    // Optional: an encoder on a motor shaft. Counts both edges of A.
    let encoder_counter = counter(Unit::new(p.PCNT0_UNIT1));
    let encoder_a = Input::new(p.GPIO19, InputConfig::default().with_pull(Pull::Up));
    let encoder_b = Input::new(p.GPIO18, InputConfig::default().with_pull(Pull::Up));
    encoder_counter
        .channel0
        .set_edge_signal(encoder_a.peripheral_input());
    encoder_counter
        .channel0
        .set_ctrl_signal(encoder_b.peripheral_input());
    encoder_counter
        .channel0
        .set_input_mode(EdgeMode::Decrement, EdgeMode::Increment);
    encoder_counter
        .channel0
        .set_ctrl_mode(CtrlMode::Reverse, CtrlMode::Keep);
    let (mut z, mut encoder) = (PulseCounter::default(), PulseCounter::default());

    let usb = Uart::new(p.UART0, UartConfig::default())
        .expect("the console settings are valid")
        .with_tx(p.GPIO1)
        .with_rx(p.GPIO3);
    let mut console = Console::new(usb);

    let mut encoder_total = 0_i32;
    let mut next = now_us();
    loop {
        while now_us() < next {
            console.send();
        }
        // After a delay, carry on from now instead of catching up.
        next = (next + PERIOD_US).max(now_us());

        let inputs = Inputs {
            now_us: now_us(),
            trigger: trigger_low.is_low(),
            z_steps: z.delta(z_counter.value()),
        };
        encoder_total = encoder_total.wrapping_add(encoder.delta(encoder_counter.value()));
        let outputs = cutter.tick(&inputs);
        arc_ok.set_level(outputs.arc_ok.into());
        volts.set_duty_hw(u32::from(cutter.duty()));
        // On with the arc, a slow blink without.
        led.set_level((outputs.arc_ok || (inputs.now_us / 500_000).is_multiple_of(2)).into());

        let report = Report {
            now_us: inputs.now_us,
            encoder: encoder_total,
        };
        console.poll(&mut cutter, &report);
        if console.take_settings_changed() {
            set_up_level(&z_counter, cutter.settings());
        }
        if console.take_zero_request() {
            encoder_total = 0;
        }
        watchdog.feed();
    }
}

fn now_us() -> u64 {
    Instant::now().duration_since_epoch().as_micros()
}

/// A counter that runs to the limits both ways and ignores glitches.
fn counter(unit: Unit<'_>) -> Unit<'_> {
    unit.set_high_limit(Some(LIMIT))
        .expect("the limit is positive");
    unit.set_low_limit(Some(-LIMIT))
        .expect("the limit is negative");
    unit.set_filter(Some(COUNTER_FILTER))
        .expect("the filter is below 1024");
    unit.clear();
    unit.resume();
    unit
}

/// Makes upward Z steps count up.
fn set_up_level(z_counter: &Unit<'_>, settings: &Settings) {
    let (low, high) = if settings.get(Setting::UpLevel) >= 0.5 {
        (CtrlMode::Reverse, CtrlMode::Keep)
    } else {
        (CtrlMode::Keep, CtrlMode::Reverse)
    };
    z_counter.channel0.set_ctrl_mode(low, high);
}

/// Says what went wrong and waits for the watchdog, which restarts with the arc off.
#[panic_handler]
fn panic(info: &core::panic::PanicInfo<'_>) -> ! {
    esp_println::println!("{info}");
    loop {
        core::hint::spin_loop();
    }
}
