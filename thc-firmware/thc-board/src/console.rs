//! The setup console on the USB port. It never makes the main loop wait.

use core::fmt::Write;

use esp_hal::Blocking;
use esp_hal::uart::Uart;
use heapless::{Deque, String};
use height_control::console::{Command, parse};
use height_control::controller::{Controller, State};
use height_control::settings::{Setting, Settings};

const WATCH_PERIOD_US: u64 = 200_000;

/// Inputs worth showing during setup.
pub struct Report {
    pub now_us: u64,
    pub enable: bool,
    pub arc_on: bool,
    pub thc_selected: bool,
    /// FluidNC's Z steps since the start.
    pub z_total: i32,
    /// Good readings since the start.
    pub readings_total: u32,
}

/// Text waiting to be sent. What does not fit is lost.
struct Outbox(Deque<u8, 4096>);

impl Write for Outbox {
    fn write_str(&mut self, text: &str) -> core::fmt::Result {
        for byte in text.bytes() {
            self.0.push_back(byte).map_err(|_| core::fmt::Error)?;
        }
        Ok(())
    }
}

/// Prints a line. A full outbox is not an error worth stopping for.
macro_rules! say {
    ($console:expr, $($text:tt)*) => {{
        let _ = write!($console.outbox, $($text)*);
        let _ = $console.outbox.write_str("\r\n");
    }};
}

pub struct Console {
    usb: Uart<'static, Blocking>,
    outbox: Outbox,
    line: String<64>,
    line_too_long: bool,
    watching: bool,
    last_report_us: u64,
    last_state: State,
    settings_changed: bool,
    save_requested: bool,
}

impl Console {
    pub fn new(usb: Uart<'static, Blocking>, settings_loaded: bool) -> Self {
        let mut console = Self {
            usb,
            outbox: Outbox(Deque::new()),
            line: String::new(),
            line_too_long: false,
            watching: false,
            last_report_us: 0,
            last_state: State::Starting,
            settings_changed: false,
            save_requested: false,
        };
        say!(
            console,
            "THC board {}. Type help.",
            env!("CARGO_PKG_VERSION")
        );
        if !settings_loaded {
            say!(console, "No saved settings: using the starting values.");
        }
        console
    }

    /// Sends what fits into the UART now.
    pub fn send(&mut self) {
        while self.usb.write_ready() {
            let Some(byte) = self.outbox.0.pop_front() else {
                return;
            };
            // There is room, so this neither waits nor fails.
            let _ = self.usb.write(&[byte]);
        }
    }

    /// Reads commands and prints what is due.
    pub fn poll(&mut self, controller: &mut Controller, report: &Report) {
        let mut bytes = [0; 32];
        let count = self.usb.read_buffered(&mut bytes).unwrap_or(0);
        for byte in &bytes[..count] {
            if matches!(byte, b'\r' | b'\n') {
                let line = core::mem::take(&mut self.line);
                if core::mem::take(&mut self.line_too_long) {
                    say!(self, "Line too long.");
                } else if !line.is_empty() {
                    self.run(&line, controller, report);
                }
            } else if self.line.push(char::from(*byte)).is_err() {
                self.line_too_long = true;
            }
        }

        let state = controller.state();
        let watch_due = self.watching && report.now_us - self.last_report_us >= WATCH_PERIOD_US;
        if state != self.last_state || watch_due {
            self.last_state = state;
            self.last_report_us = report.now_us;
            self.report(controller, report);
        }
    }

    /// True once after the settings changed.
    pub fn take_settings_changed(&mut self) -> bool {
        core::mem::take(&mut self.settings_changed)
    }

    /// True once after `save`.
    pub fn take_save_request(&mut self) -> bool {
        core::mem::take(&mut self.save_requested)
    }

    pub fn saved(&mut self, ok: bool) {
        say!(self, "{}", if ok { "Saved." } else { "Saving FAILED." });
    }

    fn run(&mut self, line: &str, controller: &mut Controller, report: &Report) {
        match parse(line) {
            None => say!(self, "Not understood. Type help."),
            Some(Command::Help) => {
                say!(self, "status           show the state once");
                say!(self, "watch            show it 5 times a second, or stop");
                say!(self, "show             list the settings");
                say!(self, "set NAME VALUE   change one until the next restart");
                say!(self, "save             keep the settings");
                say!(self, "defaults         go back to the starting values");
            }
            Some(Command::Status) => self.report(controller, report),
            Some(Command::Watch) => self.watching = !self.watching,
            Some(Command::Show) => {
                for setting in Setting::ALL {
                    let spec = setting.spec();
                    let value = controller.settings().get(setting);
                    say!(self, "{:17}{:<10} {}", spec.name, value, spec.unit);
                }
            }
            Some(Command::Set(setting, value)) => {
                let mut settings = controller.settings().clone();
                let spec = setting.spec();
                match settings.set(setting, value) {
                    Ok(()) => self.change(controller, settings),
                    Err(error) => say!(self, "{error}: {} to {}", spec.min, spec.max),
                }
            }
            Some(Command::Defaults) => self.change(controller, Settings::default()),
            Some(Command::Save) => {
                // Writing flash stops everything else for a moment.
                if controller.state() == State::PassThrough {
                    self.save_requested = true;
                } else {
                    say!(self, "Turn height control off first (M63 P0).");
                }
            }
        }
    }

    fn change(&mut self, controller: &mut Controller, settings: Settings) {
        if controller.change_settings(settings) {
            self.settings_changed = true;
            say!(self, "OK. Not saved yet.");
        } else {
            say!(self, "Turn height control off first (M63 P0).");
        }
    }

    fn report(&mut self, controller: &Controller, report: &Report) {
        let on = |flag: bool| u8::from(flag);
        let _ = write!(self.outbox, "{:?} | ", controller.state());
        let _ = match controller.volts() {
            Some(volts) => write!(self.outbox, "{volts:.1} V"),
            None => write!(self.outbox, "no readings"),
        };
        say!(
            self,
            ", target {:.1} V, offset {:+.2} mm, {:.1} mm/s | enable {} arc {} switch {} | z {} readings {}",
            controller.target(),
            controller.offset_mm(),
            controller.xy_speed(),
            on(report.enable),
            on(report.arc_on),
            on(report.thc_selected),
            report.z_total,
            report.readings_total,
        );
    }
}
