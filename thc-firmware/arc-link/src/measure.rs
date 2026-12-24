//! Turns raw ADC samples into an arc voltage.

use crate::{ArcVoltage, Reading};

/// Resistance across the whole divider: ten 100 kΩ resistors plus R11, in ohms.
const DIVIDER_TOTAL_OHMS: u64 = 1_008_200;
/// R11, the resistor the ADC measures across, in ohms.
const DIVIDER_SENSE_OHMS: u64 = 8_200;
/// The Pico's 3.3 V supply is the ADC reference, in 10 mV steps.
const REFERENCE_CENTIVOLTS: u64 = 330;
/// Number of codes of the 12-bit ADC.
const ADC_CODES: u64 = 4096;
/// Highest value the ADC can return.
const ADC_MAX: u16 = 4095;

/// Averages one period of ADC samples into a reading.
///
/// `None` stands for a conversion that failed. One is enough to call the whole
/// period an ADC fault, and so are no samples at all: the next reading is only
/// 5 ms away.
#[must_use]
pub fn average(samples: impl IntoIterator<Item = Option<u16>>) -> Reading {
    let (mut sum, mut count, mut highest) = (0_u64, 0_u64, 0_u16);
    for sample in samples {
        let Some(sample) = sample else {
            return Reading::AdcFault;
        };
        sum += u64::from(sample);
        count += 1;
        highest = highest.max(sample);
    }
    if count == 0 {
        return Reading::AdcFault;
    }

    let numerator = sum * REFERENCE_CENTIVOLTS * DIVIDER_TOTAL_OHMS;
    let denominator = count * ADC_CODES * DIVIDER_SENSE_OHMS;
    let centivolts = (numerator + denominator / 2) / denominator;
    let voltage = ArcVoltage::from_centivolts(u16::try_from(centivolts).unwrap_or(u16::MAX));

    if highest >= ADC_MAX {
        Reading::Clipped(voltage)
    } else {
        Reading::Valid(voltage)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn average(samples: &[u16]) -> Reading {
        super::average(samples.iter().copied().map(Some))
    }

    fn centivolts(reading: Reading) -> u16 {
        match reading {
            Reading::Valid(v) | Reading::Clipped(v) => v.centivolts(),
            Reading::AdcFault => panic!("expected a voltage"),
        }
    }

    #[test]
    fn zero_reads_zero() {
        assert_eq!(average(&[0; 512]), Reading::Valid(ArcVoltage::default()));
    }

    #[test]
    fn design_point_300_v_gives_2_44_v_at_the_adc() {
        // 300 V / 122.95 = 2.44 V, and 2.44 V / 3.3 V x 4096 = 3028.5
        let v = centivolts(average(&[3028; 512]));
        assert!((29_980..=30_010).contains(&v), "{v}");
    }

    #[test]
    fn averaging_resolves_less_than_one_code() {
        let mut samples = [1000; 512];
        samples[..256].fill(1001);
        let low = centivolts(average(&[1000; 512]));
        let mid = centivolts(average(&samples));
        let high = centivolts(average(&[1001; 512]));
        assert!(low < mid && mid < high);
    }

    #[test]
    fn one_sample_at_the_top_marks_the_reading_as_clipped() {
        let mut samples = [2000; 512];
        samples[7] = 4095;
        assert!(matches!(average(&samples), Reading::Clipped(_)));
    }

    #[test]
    fn full_scale_fits_the_frame() {
        assert_eq!(centivolts(average(&[4095; 512])), 40_564);
    }

    #[test]
    fn no_samples_is_a_fault() {
        assert_eq!(average(&[]), Reading::AdcFault);
    }

    #[test]
    fn one_failed_conversion_is_a_fault() {
        let samples = (0..512).map(|i| (i != 300).then_some(2000));
        assert_eq!(super::average(samples), Reading::AdcFault);
    }
}
