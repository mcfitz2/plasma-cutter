//! Adds the ESP32's linker script.
fn main() {
    println!("cargo:rustc-link-arg=-Tlinkall.x");
}
