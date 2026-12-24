//! THC board firmware.
//!
//! The main loop runs every 5 ms: it reads the inputs, asks the
//! [`Controller`] what to do and sets the outputs. A 40 kHz timer interrupt
//! makes the step pulses. All decisions are in the `height-control` crate.
//!
//! If this program hangs, the watchdog restarts the ESP32 within 0.1 s. Its pins
//! then let go, and a resistor gives Z back to FluidNC.
#![no_std]
#![no_main]

mod console;
mod stepper;
mod storage;

use arc_link::{BAUD, Reading, frame::Decoder};
use esp_hal::clock::CpuClock;
use esp_hal::gpio::{Input, InputConfig, Level, Output, OutputConfig, Pull};
use esp_hal::pcnt::{Unit, channel};
use esp_hal::time::{Duration, Instant};
use esp_hal::timer::timg::{MwdtStage, TimerGroup};
use esp_hal::uart::{Config as UartConfig, Uart, UartRx};
use heapless::Vec;
use height_control::controller::{Controller, Inputs, PERIOD_US, State};
use height_control::counter::{LIMIT, PulseCounter};
use height_control::settings::Settings;

use console::{Console, Report};
use stepper::Stepper;
use storage::Storage;

esp_bootloader_esp_idf::esp_app_desc!();

const WATCHDOG: Duration = Duration::from_millis(100);
/// Erasing flash can take longer than the normal watchdog time.
const WATCHDOG_WHILE_SAVING: Duration = Duration::from_secs(2);
/// Ignores pulses shorter than 1.25 µs. FluidNC's are 4 µs.
const COUNTER_FILTER: u16 = 100;

#[esp_hal::main]
fn main() -> ! {
    let p = esp_hal::init(esp_hal::Config::default().with_cpu_clock(CpuClock::max()));

    // First of all: Z belongs to FluidNC, and there is no fault.
    let select = Output::new(p.GPIO18, Level::Low, OutputConfig::default());
    let mut fault = Output::new(p.GPIO19, Level::Low, OutputConfig::default());
    let mut led = Output::new(p.GPIO17, Level::Low, OutputConfig::default());

    let mut watchdog = TimerGroup::new(p.TIMG1).wdt;
    watchdog.set_timeout(MwdtStage::Stage0, WATCHDOG);
    watchdog.enable();

    // These two pins have no pull resistors of their own. The board has them.
    let arc_ok_low = Input::new(p.GPIO36, InputConfig::default());
    let enable = Input::new(p.GPIO39, InputConfig::default());
    // Reads "FluidNC" when the cable to the interposer is off.
    let thc_selected = Input::new(p.GPIO27, InputConfig::default().with_pull(Pull::Down));

    let mut storage = Storage::new(p.FLASH);
    let stored = storage.load();
    let mut controller = Controller::new(stored.clone().unwrap_or_default());

    let step = Output::new(p.GPIO25, Level::Low, OutputConfig::default());
    let direction = Output::new(p.GPIO26, Level::Low, OutputConfig::default());
    let timer = TimerGroup::new(p.TIMG0).timer0;
    let mut stepper = Stepper::start(timer, step, direction, select, controller.settings());

    let z_counter = counter(Unit::new(p.PCNT0_UNIT0));
    let z_step = Input::new(p.GPIO34, InputConfig::default());
    let z_direction = Input::new(p.GPIO35, InputConfig::default());
    z_counter
        .channel0
        .set_edge_signal(z_step.peripheral_input());
    z_counter
        .channel0
        .set_ctrl_signal(z_direction.peripheral_input());
    set_up_level(&z_counter, controller.settings());
    let x_counter = counter(Unit::new(p.PCNT0_UNIT1));
    let x_step = Input::new(p.GPIO32, InputConfig::default());
    x_counter
        .channel0
        .set_edge_signal(x_step.peripheral_input());
    let y_counter = counter(Unit::new(p.PCNT0_UNIT2));
    let y_step = Input::new(p.GPIO33, InputConfig::default());
    y_counter
        .channel0
        .set_edge_signal(y_step.peripheral_input());
    let (mut z, mut x, mut y) = (
        PulseCounter::default(),
        PulseCounter::default(),
        PulseCounter::default(),
    );

    let mut link = UartRx::new(p.UART1, UartConfig::default().with_baudrate(BAUD))
        .expect("the link settings are valid")
        .with_rx(p.GPIO16);
    let mut decoder = Decoder::default();

    let usb = Uart::new(p.UART0, UartConfig::default())
        .expect("the console settings are valid")
        .with_tx(p.GPIO1)
        .with_rx(p.GPIO3);
    let mut console = Console::new(usb, stored.is_some());

    let mut z_total = 0_i32;
    let mut readings_total = 0_u32;
    let mut next = now_us();
    loop {
        while now_us() < next {
            console.send();
        }
        // After a delay, carry on from now instead of catching up.
        next = (next + PERIOD_US).max(now_us());

        let mut readings = Vec::<Reading, 8>::new();
        let mut bytes = [0; 32];
        match link.read_buffered(&mut bytes) {
            Ok(count) => {
                for frame in bytes[..count].iter().filter_map(|byte| decoder.push(*byte)) {
                    readings_total = readings_total.wrapping_add(1);
                    // 32 bytes hold at most 8 frames, so there is always room.
                    let _ = readings.push(frame.reading);
                }
            }
            Err(_) => decoder.reset(),
        }

        let fluidnc_z = z.delta(z_counter.value());
        z_total = z_total.wrapping_add(fluidnc_z);
        let inputs = Inputs {
            now_us: now_us(),
            enable: enable.is_high(),
            arc_on: arc_ok_low.is_low(),
            thc_selected: thc_selected.is_high(),
            fluidnc_z,
            x: x.delta(x_counter.value()),
            y: y.delta(y_counter.value()),
            readings: &readings,
            moving: stepper.is_moving(),
        };
        let outputs = controller.tick(&inputs);
        stepper.apply(outputs.owner, outputs.move_by);
        fault.set_level(outputs.fault.into());
        led.set_level(led_on(controller.state(), inputs.now_us).into());

        console.poll(
            &mut controller,
            &Report {
                now_us: inputs.now_us,
                enable: inputs.enable,
                arc_on: inputs.arc_on,
                thc_selected: inputs.thc_selected,
                z_total,
                readings_total,
            },
        );
        if console.take_settings_changed() {
            stepper.reconfigure(controller.settings());
            set_up_level(&z_counter, controller.settings());
        }
        if console.take_save_request() {
            watchdog.set_timeout(MwdtStage::Stage0, WATCHDOG_WHILE_SAVING);
            watchdog.feed();
            console.saved(storage.save(controller.settings()));
            watchdog.set_timeout(MwdtStage::Stage0, WATCHDOG);
        }
        watchdog.feed();
    }
}

fn now_us() -> u64 {
    Instant::now().duration_since_epoch().as_micros()
}

/// Counts rising edges.
fn counter(unit: Unit<'_>) -> Unit<'_> {
    unit.set_high_limit(Some(LIMIT))
        .expect("the limit is positive");
    unit.set_low_limit(Some(-LIMIT))
        .expect("the limit is negative");
    unit.set_filter(Some(COUNTER_FILTER))
        .expect("the filter is below 1024");
    unit.channel0
        .set_input_mode(channel::EdgeMode::Hold, channel::EdgeMode::Increment);
    unit.clear();
    unit.resume();
    unit
}

/// Makes FluidNC's upward Z steps count up.
fn set_up_level(z_counter: &Unit<'_>, settings: &Settings) {
    use channel::CtrlMode::{Keep, Reverse};
    let (low, high) = if stepper::up_is_high(settings) {
        (Reverse, Keep)
    } else {
        (Keep, Reverse)
    };
    z_counter.channel0.set_ctrl_mode(low, high);
}

/// On while correcting, off when idle, slow blink in between, fast on a fault.
fn led_on(state: State, now_us: u64) -> bool {
    match state {
        State::Active => true,
        State::Starting | State::PassThrough => false,
        State::Fault(_) => (now_us / 100_000).is_multiple_of(2),
        _ => (now_us / 500_000).is_multiple_of(2),
    }
}

/// Gives Z back to FluidNC, stops the machine and waits for the watchdog.
#[panic_handler]
#[expect(
    unsafe_code,
    reason = "the pins belong to code that is no longer running"
)]
fn panic(info: &core::panic::PanicInfo<'_>) -> ! {
    let pins = esp_hal::peripherals::GPIO::regs();
    // SAFETY: these registers only set or clear the named pins, nothing else runs
    // on this core any more, and both levels are the safe ones.
    unsafe {
        pins.out_w1tc().write(|w| w.bits(1 << 18));
        pins.out_w1ts().write(|w| w.bits(1 << 19));
    }
    esp_println::println!("{info}");
    loop {
        core::hint::spin_loop();
    }
}
