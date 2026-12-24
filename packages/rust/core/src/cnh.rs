//! CNH (driving licence): 11 digits, the last two are check digits (`cnh.R1`-`cnh.R11`).
//!
//! DV2 depends on DV1 through `dsc` (`cnh.R4`, `cnh.R5`).
//!
//! ```
//! use brasil_interface::cnh;
//! assert!(cnh::is_valid("52361898337"));
//! ```

use crate::check::{NOT_ALL_SAME, all_same, digits, remainder, ten_is_zero, text, weighted};
use crate::explain::{Outcome, Recorder, Trace};
use crate::norm::canonical as normalise;
use crate::norm::{Shape, Steps};
use crate::{Error, random};

const SHAPE: Shape = Shape {
    separators: &[' '],
    alnum: false,
    lengths: &[11],
    rule: "cnh.R1",
    steps: Some(Steps {
        symbol: "cnh.R3",
        alphabet: "cnh.R2",
        length: "cnh.R1",
    }),
};

fn canonical(function: &'static str, value: &str) -> Result<String, Error> {
    normalise(function, value, &SHAPE)
}

/// DV1 and DV2 from the nine base digits (`cnh.R4`, `cnh.R5`).
fn check_digits(d: &[u32], t: &mut impl Trace) -> [u32; 2] {
    let s1 = weighted(t, "cnh.R4", 1.., d, &[9, 8, 7, 6, 5, 4, 3, 2, 1]);
    let r1 = remainder(t, "cnh.R4", s1, 11);
    let dv1 = ten_is_zero(t, "cnh.R4", r1);
    let dsc = if r1 == 10 {
        t.note("cnh.R4", || "and sets a discount of 2 on DV2".to_owned());
        2
    } else {
        0
    };
    t.digit("cnh.R4", [10], [dv1], d.get(9) == Some(&dv1));
    let s2 = weighted(t, "cnh.R5", 1.., d, &[1, 2, 3, 4, 5, 6, 7, 8, 9]);
    let r2 = remainder(t, "cnh.R5", s2, 11);
    let x2 = if r2 >= dsc { r2 - dsc } else { r2 + 11 - dsc };
    if dsc > 0 {
        t.note("cnh.R5", || {
            let wrap = if r2 >= dsc { "" } else { " + 11" };
            format!("discount from DV1: {r2} - {dsc}{wrap} = {x2}")
        });
    }
    let dv2 = ten_is_zero(t, "cnh.R5", x2);
    t.digit("cnh.R5", [11], [dv2], d.get(10) == Some(&dv2));
    [dv1, dv2]
}

fn holds(d: &[u32], t: &mut impl Trace) -> bool {
    let [dv1, dv2] = check_digits(d, t);
    let digits_ok = matches!(d, [.., a, b] if *a == dv1 && *b == dv2);
    t.rule("cnh.R6", NOT_ALL_SAME, !all_same(d)) && digits_ok
}

/// The steps of `isValid`, for `brasili explain`.
pub(crate) fn explain(value: &str, t: &mut Recorder) -> Outcome {
    let s = canonical("cnh.explain", value)?;
    let ok = holds(&digits(&s), t);
    Ok((s, ok))
}

/// Whether `value` is a CNH with valid check digits (`cnh.R1`-`cnh.R7`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    canonical("cnh.isValid", value).is_ok_and(|s| holds(&digits(&s), &mut ()))
}

/// The canonical form, 11 digits. Checks the shape only (`cnh.R10`).
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is not 11 digits after normalisation.
pub fn parse(value: &str) -> Result<String, Error> {
    canonical("cnh.parse", value)
}

/// A random valid CNH in canonical form. Test data only (`cnh.R11`).
#[must_use]
pub fn generate() -> String {
    let mut d = random::digits_not_all_same(9);
    d.extend(check_digits(&d, &mut ()));
    text(&d)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::error::invalid_input;

    #[test]
    fn accepts_worked_examples_from_the_contract() {
        for v in [
            "52361898337",
            "51000004282",
            "51000006009",
            "51000004407",
            "51000003590",
        ] {
            assert!(is_valid(v), "{v}");
        }
    }

    #[test]
    fn rejects_bad_digits_all_same_and_shape() {
        for v in ["52361898338", "00000000000", "5236189833", "52361898337x"] {
            assert!(!is_valid(v), "{v}");
        }
    }

    #[test]
    fn parse_is_canonical() {
        assert_eq!(parse("523 618 983 37").unwrap(), "52361898337");
        assert_eq!(
            parse("5236189833"),
            Err(invalid_input("cnh.parse", "cnh.R1"))
        );
    }

    #[test]
    fn generated_values_are_valid() {
        for _ in 0..200 {
            assert!(is_valid(&generate()));
        }
    }
}
