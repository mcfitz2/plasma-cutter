//! Cutter board firmware.
//!
//! Every 5 ms it averages 512 ADC samples of the divided arc voltage and sends
//! the result as one [`Frame`]. It decides nothing: the THC board does that.
//!
//! If anything hangs, the watchdog restarts the Pico. While it is down the line
//! is silent, and the THC board must treat silence as "hold the height".
#![no_std]
#![no_main]

use arc_link::frame::{Frame, Sequence};
use arc_link::{BAUD, FRAME_PERIOD_MS, Reading, measure};
use embassy_executor::Spawner;
use embassy_rp::gpio::{Level, Output, Pull};
use embassy_rp::pac::{self, pads::vals::Drive};
use embassy_rp::peripherals::DMA_CH0;
use embassy_rp::watchdog::Watchdog;
use embassy_rp::{adc, bind_interrupts, dma, uart};
use embassy_time::{Duration, Ticker};
use panic_halt as _;

bind_interrupts!(struct Irqs {
    ADC_IRQ_FIFO => adc::InterruptHandler;
    DMA_IRQ_0 => dma::InterruptHandler<DMA_CH0>;
});

/// Samples averaged into one reading.
const SAMPLES: usize = 512;
/// The 48 MHz ADC clock divided by 375 gives 128,000 samples a second, so the
/// samples span 4 ms of each 5 ms period.
const ADC_DIVIDER: u16 = 375 - 1;
const WATCHDOG_TIMEOUT: Duration = Duration::from_millis(100);
/// Frames between LED changes: a slow blink when all is well, a fast one when
/// the ADC reports faults.
const BLINK_OK: u8 = 100;
const BLINK_FAULT: u8 = 10;

#[embassy_executor::main]
async fn main(_spawner: Spawner) {
    let p = embassy_rp::init(embassy_rp::config::Config::default());

    let mut watchdog = Watchdog::new(p.WATCHDOG);
    watchdog.pause_on_debug(true);
    watchdog.start(WATCHDOG_TIMEOUT);

    // High keeps the Pico's 3.3 V supply in its low-ripple mode. That supply is
    // the ADC reference.
    let _low_ripple = Output::new(p.PIN_23, Level::High);
    let mut led = Output::new(p.PIN_25, Level::Low);

    let mut arc_pin = adc::Channel::new_pin(p.PIN_26, Pull::None);
    let mut arc_adc = adc::Adc::new(p.ADC, Irqs, adc::Config::default());
    let mut arc_dma = dma::Channel::new(p.DMA_CH0, Irqs);

    let mut uart_config = uart::Config::default();
    uart_config.baudrate = BAUD;
    let mut link = uart::UartTx::new_blocking(p.UART0, p.PIN_0, uart_config);
    // The pin sinks the optocoupler's LED current, about 6 mA. The default
    // setting is only good for 4 mA.
    pac::PADS_BANK0
        .gpio(0)
        .modify(|pad| pad.set_drive(Drive::_12M_A));

    let mut samples = [adc::Sample::default(); SAMPLES];
    let mut sequence = Sequence::default();
    let mut frames_since_blink = 0_u8;
    let mut ticker = Ticker::every(Duration::from_millis(FRAME_PERIOD_MS));

    loop {
        arc_adc
            .read_many_raw(&mut arc_pin, &mut samples, ADC_DIVIDER, &mut arc_dma)
            .await;
        let reading = measure::average(samples.iter().map(|s| s.good().then_some(s.value())));

        // A frame fits in the UART's buffer, so this returns at once. It has no
        // way to fail: `UartTx` only reports receive errors.
        let _ = link.blocking_write(&Frame { sequence, reading }.to_bytes());
        sequence = sequence.next();

        frames_since_blink += 1;
        let blink = if reading == Reading::AdcFault {
            BLINK_FAULT
        } else {
            BLINK_OK
        };
        if frames_since_blink >= blink {
            led.toggle();
            frames_since_blink = 0;
        }

        watchdog.feed(WATCHDOG_TIMEOUT);
        ticker.next().await;
    }
}
