//! Commands typed on the setup console.

use crate::settings::Setting;

/// One line from the user.
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Command {
    /// Lists the commands.
    Help,
    /// Prints the state once.
    Status,
    /// Starts or stops printing the state several times a second.
    Watch,
    /// Prints all settings.
    Show,
    /// Changes one setting until the next restart.
    Set(Setting, f32),
    /// Writes the settings to flash.
    Save,
    /// Goes back to the starting values, without saving them.
    Defaults,
}

/// Reads one line. `None` if it makes no sense.
#[must_use]
pub fn parse(line: &str) -> Option<Command> {
    let mut words = line.split_ascii_whitespace();
    let command = match words.next()? {
        "help" => Command::Help,
        "status" => Command::Status,
        "watch" => Command::Watch,
        "show" => Command::Show,
        "set" => Command::Set(
            Setting::from_name(words.next()?)?,
            words.next()?.parse().ok()?,
        ),
        "save" => Command::Save,
        "defaults" => Command::Defaults,
        _ => return None,
    };
    words.next().is_none().then_some(command)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn commands_are_understood() {
        assert_eq!(parse(" status \r"), Some(Command::Status));
        assert_eq!(
            parse("set gain 0.4"),
            Some(Command::Set(Setting::Gain, 0.4))
        );
    }

    #[test]
    fn anything_else_is_refused() {
        for line in [
            "",
            "stat",
            "set",
            "set gain",
            "set gain x",
            "set gian 1",
            "save now",
            "set gain 1 2",
        ] {
            assert_eq!(parse(line), None, "{line}");
        }
    }
}
