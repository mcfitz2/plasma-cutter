//! The step pulses, and the switch that chooses who drives Z.

use core::cell::RefCell;

use critical_section::{CriticalSection, Mutex};
use esp_hal::Blocking;
use esp_hal::gpio::{Level, Output};
use esp_hal::interrupt::Priority;
use esp_hal::ram;
use esp_hal::time::Duration;
use esp_hal::timer::{PeriodicTimer, timg};
use height_control::controller::ZOwner;
use height_control::settings::{Setting, Settings};
use height_control::steps::{PinChange, StepGenerator, TICK_HZ};

const TICK: Duration = Duration::from_micros(1_000_000 / TICK_HZ as u64);

struct Shared {
    timer: PeriodicTimer<'static, Blocking>,
    generator: StepGenerator,
    step: Output<'static>,
    direction: Output<'static>,
    up_is_high: bool,
}

/// Shared with the timer interrupt.
static SHARED: Mutex<RefCell<Option<Shared>>> = Mutex::new(RefCell::new(None));

/// The main loop's side.
pub struct Stepper {
    select: Output<'static>,
    owner: ZOwner,
}

/// Whether a high direction pin means up.
pub fn up_is_high(settings: &Settings) -> bool {
    settings.get(Setting::UpLevel) >= 0.5
}

impl Stepper {
    /// Starts the step timer. Z stays with FluidNC.
    pub fn start(
        timer: timg::Timer<'static>,
        step: Output<'static>,
        direction: Output<'static>,
        select: Output<'static>,
        settings: &Settings,
    ) -> Self {
        let mut timer = PeriodicTimer::new(timer);
        timer.set_interrupt_handler(on_tick);
        timer
            .start(TICK)
            .expect("25 µs is within the timer's range");
        timer.listen();
        critical_section::with(|cs| {
            SHARED.borrow_ref_mut(cs).replace(Shared {
                timer,
                generator: StepGenerator::new(settings),
                step,
                direction,
                up_is_high: up_is_high(settings),
            });
        });
        Self {
            select,
            owner: ZOwner::FluidNc,
        }
    }

    /// Takes over new settings. Only while FluidNC drives Z.
    pub fn reconfigure(&mut self, settings: &Settings) {
        with_shared(|shared| {
            shared.generator = StepGenerator::new(settings);
            shared.step.set_low();
            shared.up_is_high = up_is_high(settings);
        });
    }

    /// True while step pulses are due.
    pub fn is_moving(&self) -> bool {
        with_shared(|shared| shared.generator.is_moving())
    }

    /// Sets the switch and adds to the move.
    pub fn apply(&mut self, owner: ZOwner, move_by: i32) {
        with_shared(|shared| {
            if owner != self.owner {
                self.owner = owner;
                shared.generator.stop();
                self.select.set_level(Level::from(owner == ZOwner::Thc));
            }
            shared.generator.move_by(move_by);
        });
    }
}

fn with_shared<R>(f: impl FnOnce(&mut Shared) -> R) -> R {
    critical_section::with(|cs: CriticalSection<'_>| {
        f(SHARED
            .borrow_ref_mut(cs)
            .as_mut()
            .expect("Stepper::start fills this"))
    })
}

#[esp_hal::handler(priority = Priority::Priority3)]
#[ram]
fn on_tick() {
    critical_section::with(|cs| {
        let mut shared = SHARED.borrow_ref_mut(cs);
        let Some(shared) = shared.as_mut() else {
            return;
        };
        shared.timer.clear_interrupt();
        match shared.generator.tick() {
            PinChange::None => {}
            PinChange::StepLow => shared.step.set_low(),
            PinChange::StepHigh => shared.step.set_high(),
            PinChange::Direction { up } => {
                shared
                    .direction
                    .set_level(Level::from(up == shared.up_is_high));
            }
        }
    });
}
