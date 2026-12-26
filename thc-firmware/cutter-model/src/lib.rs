//! A pretend plasma cutter, for testing the height control on the bench.
//!
//! It does what the real cutter does at its 4-pin port and its arc terminals:
//! when the torch trigger closes, the arc "lights" after a delay, the arc OK
//! contact closes, and the arc voltage rises and falls with the gap between
//! torch and plate. The gap comes from counting the Z motor's step pulses, and
//! the plate slowly waves up and down, so a working height control has
//! something to follow.
//!
//! No hardware in here. The `fake-cutter` crate connects this to the pins.
#![no_std]

pub mod command;
pub mod cutter;
pub mod settings;
