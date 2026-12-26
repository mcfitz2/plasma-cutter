//! Commands typed on the console, or sent by the laptop test script.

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
    /// Behave like a cutter: follow the trigger and the torch height.
    Auto,
    /// Close or open the arc OK contact by hand. Stops behaving like a cutter.
    Arc(bool),
    /// Put out a fixed arc voltage. Stops behaving like a cutter.
    Volts(f32),
    /// Call the present Z position and encoder count zero.
    Zero,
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
        "auto" => Command::Auto,
        "arc" => Command::Arc(match words.next()? {
            "on" => true,
            "off" => false,
            _ => return None,
        }),
        "volts" => Command::Volts(
            words
                .next()?
                .parse()
                .ok()
                .filter(|volts: &f32| volts.is_finite())?,
        ),
        "zero" => Command::Zero,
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
        assert_eq!(parse("arc on"), Some(Command::Arc(true)));
        assert_eq!(parse("volts 121.5"), Some(Command::Volts(121.5)));
        assert_eq!(
            parse("set warp 0.5"),
            Some(Command::Set(Setting::Warp, 0.5))
        );
    }

    #[test]
    fn anything_else_is_refused() {
        for line in [
            "",
            "stat",
            "arc",
            "arc maybe",
            "volts",
            "volts nan",
            "set warp",
            "set wrap 1",
            "auto now",
        ] {
            assert_eq!(parse(line), None, "{line}");
        }
    }
}
