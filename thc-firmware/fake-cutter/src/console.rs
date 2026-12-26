//! The console on the USB port, for a person or the laptop test script. It never makes the main loop wait.

use core::fmt::Write;

use cutter_model::command::{Command, parse};
use cutter_model::cutter::{Cutter, Mode};
use cutter_model::settings::Setting;
use esp_hal::Blocking;
use esp_hal::uart::Uart;
use heapless::{Deque, String};

const WATCH_PERIOD_US: u64 = 100_000;

/// What the model does not know.
pub struct Report {
    pub now_us: u64,
    /// Encoder counts since the start or the last `zero`.
    pub encoder: i32,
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
    settings_changed: bool,
    zero_requested: bool,
}

impl Console {
    pub fn new(usb: Uart<'static, Blocking>) -> Self {
        let mut console = Self {
            usb,
            outbox: Outbox(Deque::new()),
            line: String::new(),
            line_too_long: false,
            watching: false,
            last_report_us: 0,
            settings_changed: false,
            zero_requested: false,
        };
        say!(
            console,
            "Fake cutter {}. Type help.",
            env!("CARGO_PKG_VERSION")
        );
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
    pub fn poll(&mut self, cutter: &mut Cutter, report: &Report) {
        let mut bytes = [0; 32];
        let count = self.usb.read_buffered(&mut bytes).unwrap_or(0);
        for byte in &bytes[..count] {
            if matches!(byte, b'\r' | b'\n') {
                let line = core::mem::take(&mut self.line);
                if core::mem::take(&mut self.line_too_long) {
                    say!(self, "Line too long.");
                } else if !line.is_empty() {
                    self.run(&line, cutter, report);
                }
            } else if self.line.push(char::from(*byte)).is_err() {
                self.line_too_long = true;
            }
        }
        if self.watching && report.now_us - self.last_report_us >= WATCH_PERIOD_US {
            self.last_report_us = report.now_us;
            self.report(cutter, report);
        }
    }

    /// True once after the settings changed.
    pub fn take_settings_changed(&mut self) -> bool {
        core::mem::take(&mut self.settings_changed)
    }

    /// True once after `zero`.
    pub fn take_zero_request(&mut self) -> bool {
        core::mem::take(&mut self.zero_requested)
    }

    fn run(&mut self, line: &str, cutter: &mut Cutter, report: &Report) {
        match parse(line) {
            None => say!(self, "Not understood. Type help."),
            Some(Command::Help) => {
                say!(self, "status           show the state once");
                say!(self, "watch            show it 10 times a second, or stop");
                say!(self, "show             list the settings");
                say!(self, "set NAME VALUE   change one until the next restart");
                say!(self, "auto             behave like a cutter (the start)");
                say!(self, "arc on|off       close or open arc OK by hand");
                say!(self, "volts VALUE      hold one arc voltage by hand");
                say!(
                    self,
                    "zero             call this Z position and encoder count 0"
                );
            }
            Some(Command::Status) => self.report(cutter, report),
            Some(Command::Watch) => self.watching = !self.watching,
            Some(Command::Show) => {
                for setting in Setting::ALL {
                    let spec = setting.spec();
                    say!(
                        self,
                        "{:13}{:<10} {}",
                        spec.name,
                        cutter.settings().get(setting),
                        spec.unit
                    );
                }
            }
            Some(Command::Set(setting, value)) => {
                let mut settings = cutter.settings().clone();
                let spec = setting.spec();
                match settings.set(setting, value) {
                    Ok(()) => {
                        cutter.change_settings(settings);
                        self.settings_changed = true;
                        say!(self, "OK.");
                    }
                    Err(error) => say!(self, "{error}: {} to {}", spec.min, spec.max),
                }
            }
            Some(Command::Auto) => {
                cutter.auto();
                say!(self, "OK.");
            }
            Some(Command::Arc(on)) => {
                cutter.force_arc(on);
                say!(self, "OK. By hand until auto.");
            }
            Some(Command::Volts(volts)) => {
                cutter.force_volts(volts);
                say!(self, "OK. By hand until auto.");
            }
            Some(Command::Zero) => {
                cutter.zero();
                self.zero_requested = true;
                say!(self, "OK.");
            }
        }
    }

    /// One line of name=value pairs, easy for a script to read.
    fn report(&mut self, cutter: &Cutter, report: &Report) {
        let outputs = cutter.outputs();
        say!(
            self,
            "t={} mode={} trigger={} arc={} volts={:.1} z={} torch={:+.3} plate={:+.3} gap={:+.3} enc={}",
            report.now_us / 1000,
            match cutter.mode() {
                Mode::Auto => "auto",
                Mode::Manual => "hand",
            },
            u8::from(cutter.trigger()),
            u8::from(outputs.arc_ok),
            outputs.volts,
            cutter.z(),
            cutter.torch_mm(),
            cutter.plate_mm(),
            cutter.gap_error_mm(),
            report.encoder,
        );
    }
}
