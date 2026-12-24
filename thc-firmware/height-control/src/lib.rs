//! The height control itself, without any hardware.
//!
//! [`controller::Controller`] runs 200 times a second. It decides who drives the
//! Z motor and how far to move. [`steps::StepGenerator`] turns those moves into
//! step pulses. The ESP32 program only connects them to pins.
//!
//! The states and starting values follow Thomas Fischer's ESP32-THC
//! (<https://github.com/TomTF/thc>, MIT license).
#![cfg_attr(not(test), no_std)]

pub mod console;
pub mod controller;
pub mod counter;
pub mod settings;
pub mod speed;
pub mod steps;
pub mod voltage;
