//! Keeps the settings in flash.

use esp_hal::Blocking;
use esp_hal::flash::{Config, Error, Flash};
use esp_hal::peripherals::FLASH;
use height_control::settings::Settings;

/// Start of the `settings` partition in `partitions.csv`.
const OFFSET: u32 = 0x9000;

/// The flash chip. `None` if it was not recognized: the board then runs on the
/// starting values and can't save.
pub struct Storage(Option<Flash<'static, Blocking>>);

impl Storage {
    pub fn new(flash: FLASH<'static>) -> Self {
        Self(Flash::new(flash, Config::default()).ok())
    }

    /// The saved settings, if there are any good ones.
    pub fn load(&mut self) -> Option<Settings> {
        let mut words = [0; Settings::STORED_LEN];
        self.0.as_mut()?.read(OFFSET, &mut words).ok()?;
        Settings::from_words(&words)
    }

    /// Saves the settings and reads them back. True if they are really there.
    pub fn save(&mut self, settings: &Settings) -> bool {
        let written = self
            .0
            .as_mut()
            .is_some_and(|flash| write(flash, settings).is_ok());
        written && self.load().as_ref() == Some(settings)
    }
}

#[expect(
    unsafe_code,
    reason = "the driver can't know which flash the program uses"
)]
fn write(flash: &mut Flash<'_, Blocking>, settings: &Settings) -> Result<(), Error> {
    let words = settings.to_words();
    // SAFETY: this sector is the `settings` partition. The program is in another
    // partition, so no running code and no constant is changed.
    unsafe {
        flash.erase(OFFSET, OFFSET + Flash::SECTOR_SIZE)?;
        flash.write(OFFSET, &words)
    }
}
