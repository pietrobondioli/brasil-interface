//! Check-digit arithmetic shared by the domains (contract section 4). Each function reports what it
//! computes to a [`Trace`], under the rule id its caller gives.

use crate::explain::{Link, Step, Term, Trace};

/// Sum of `value * weight`, each product through `add`. `inputs` are the values and their weights;
/// `from_left` puts their terms in the order of `at`, the positions in the canonical form.
fn sum(
    t: &mut impl Trace,
    rule: &'static str,
    at: impl IntoIterator<Item = usize>,
    inputs: impl Iterator<Item = (u32, u32)> + Clone,
    from_left: fn(&mut [Term]),
    add: fn(u32) -> u32,
) -> u32 {
    let terms = inputs.map(|(value, weight)| Term {
        position: None,
        value,
        weight,
        product: value * weight,
        added: add(value * weight),
    });
    let total = terms.clone().map(|term| term.added).sum();
    t.step(|| {
        let mut terms: Vec<Term> = terms.collect();
        from_left(&mut terms);
        for (term, position) in terms.iter_mut().zip(at) {
            term.position = Some(position);
        }
        Step::Sum { rule, terms, total }
    });
    total
}

/// Sum of `value * weight`. `zip` stops at the shorter slice, so no index can fail.
pub fn weighted(
    t: &mut impl Trace,
    rule: &'static str,
    at: impl IntoIterator<Item = usize>,
    values: &[u32],
    weights: &[u32],
) -> u32 {
    let inputs = values.iter().copied().zip(weights.iter().copied());
    sum(t, rule, at, inputs, |_| {}, |product| product)
}

/// Sum of `value * weight`, the weights being `cycle` from the right, repeated.
#[inline]
pub fn weighted_from_right(
    t: &mut impl Trace,
    rule: &'static str,
    at: impl IntoIterator<Item = usize>,
    values: &[u32],
    cycle: impl Iterator<Item = u32> + Clone,
) -> u32 {
    let inputs = values.iter().rev().copied().zip(cycle.cycle());
    sum(t, rule, at, inputs, <[Term]>::reverse, |product| product)
}

/// `of mod modulus`.
pub fn remainder(t: &mut impl Trace, rule: &'static str, of: u32, modulus: u32) -> u32 {
    let remainder = of % modulus;
    t.step(|| Step::Remainder {
        rule,
        of,
        modulus,
        remainder,
    });
    remainder
}

/// The remainder as the digit, 10 giving 0 (voter ID, IE, CAEPF, CNH, RENAVAM).
pub fn ten_is_zero(t: &mut impl Trace, rule: &'static str, r: u32) -> u32 {
    if r == 10 {
        t.note(rule, || "10 gives 0".to_owned());
        0
    } else {
        r
    }
}

/// Mod-11 complement used by CPF, PIS and CNPJ: remainders 0 and 1 give 0, else `11 - r`.
pub fn mod11_complement(t: &mut impl Trace, rule: &'static str, sum: u32) -> u32 {
    let r = remainder(t, rule, sum, 11);
    if r < 2 {
        t.note(rule, || "a remainder of 0 or 1 gives 0".to_owned());
        0
    } else {
        t.note(rule, || format!("11 - {r} = {}", 11 - r));
        11 - r
    }
}

/// Mod-10 complement: remainder 0 gives 0, else `10 - r` (GTIN R3, ISBN R4, CEI R3).
pub fn mod10_complement(t: &mut impl Trace, rule: &'static str, sum: u32) -> u32 {
    let r = remainder(t, rule, sum, 10);
    if r == 0 {
        t.note(rule, || "a remainder of 0 gives 0".to_owned());
        0
    } else {
        t.note(rule, || format!("10 - {r} = {}", 10 - r));
        10 - r
    }
}

/// Mod-10 digit with weights 2 and 1 from the right, products above 9 summed by their digits
/// (boleto R5, R9).
pub fn mod10(
    t: &mut impl Trace,
    rule: &'static str,
    at: impl IntoIterator<Item = usize>,
    d: &[u32],
) -> u32 {
    let inputs = d.iter().rev().copied().zip([2, 1].into_iter().cycle());
    let total = sum(t, rule, at, inputs, <[Term]>::reverse, |p| p / 10 + p % 10);
    mod10_complement(t, rule, total)
}

/// Sum with weights 2 to 9 from the right, repeated (boleto R4, R9).
pub fn cyclic_sum(
    t: &mut impl Trace,
    rule: &'static str,
    at: impl IntoIterator<Item = usize>,
    d: &[u32],
) -> u32 {
    weighted_from_right(t, rule, at, d, 2..=9)
}

/// Mod-11 digit of [`cyclic_sum`].
pub fn mod11_cyclic(
    t: &mut impl Trace,
    rule: &'static str,
    at: impl IntoIterator<Item = usize>,
    d: &[u32],
) -> u32 {
    let total = cyclic_sum(t, rule, at, d);
    mod11_complement(t, rule, total)
}

/// ISO 7064 MOD 97-10: the pair that makes the number leave remainder 1, from 2 to 98. `items` are
/// positions and values, a value above 9 being two digits; the pair's own place is a final `00`.
pub fn mod97_pair(
    t: &mut impl Trace,
    rule: &'static str,
    items: impl Iterator<Item = (usize, u32)> + Clone,
) -> u32 {
    let append = |r: u32, value: u32| (r * if value < 10 { 10 } else { 100 } + value) % 97;
    let r = items.clone().fold(0, |r, (_, value)| append(r, value)) * 100 % 97;
    t.step(|| Step::Mod97 {
        rule,
        links: items
            .map(|(at, value)| (Some(at), value))
            .chain([(None, 0), (None, 0)])
            .scan(0, |r, (position, value)| {
                *r = append(*r, value);
                Some(Link {
                    position,
                    value,
                    after: *r,
                })
            })
            .collect(),
    });
    t.note(rule, || format!("98 - {r} = {}", 98 - r));
    98 - r
}

/// Whether the digit at `position` (from 1) of `d` is `expected`. Ends that check digit.
pub fn digit_is(
    t: &mut impl Trace,
    rule: &'static str,
    d: &[u32],
    position: usize,
    expected: u32,
) -> bool {
    let ok = d.get(position - 1) == Some(&expected);
    t.digit(rule, [position], [expected], ok)
}

/// Says how letters count, when `s` has one.
pub fn note_letters(t: &mut impl Trace, rule: &'static str, s: &str) {
    if s.bytes().any(|b| b.is_ascii_uppercase()) {
        t.note(rule, || {
            "a letter counts as its ASCII code minus 48 (A = 17, Z = 42)".to_owned()
        });
    }
}

/// What [`all_same`] refuses, as a rule of `isValid` (CPF R5, CNH R6).
pub const NOT_ALL_SAME: &str = "the digits are not all the same";

/// True when every digit is the same (CPF R5, CNH R6).
pub fn all_same(d: &[u32]) -> bool {
    d.first().is_some_and(|first| d.iter().all(|x| x == first))
}

/// Character values of an upper-case alphanumeric string: the code minus 48, so `0`-`9` give 0-9
/// and `A`-`Z` give 17-42 (NF-e R5, NFS-e R8). Callers check the alphabet first.
pub fn alnum_values(s: &str) -> Vec<u32> {
    s.bytes().map(|b| u32::from(b - b'0')).collect()
}

/// Decimal digits of a canonical string. Callers check the alphabet first.
pub fn digits(s: &str) -> Vec<u32> {
    s.chars().filter_map(|c| c.to_digit(10)).collect()
}

/// Digit values back to text.
pub fn text(d: &[u32]) -> String {
    d.iter().filter_map(|&x| char::from_digit(x, 10)).collect()
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::explain::{Check, Recorder};

    #[test]
    fn a_term_takes_the_product_and_the_digit_sum_of_the_product() {
        let mut recorder = Recorder::default();
        mod10(&mut recorder, "t.R1", [1], &[9]);
        recorder.check(|| Check {
            rule: "t.R1",
            positions: vec![],
            steps: vec![],
            accepted: vec![],
            ok: true,
        });
        let Step::Sum { terms, .. } = &recorder.checks[0].steps[0] else {
            panic!("the first step is a sum");
        };
        let term = &terms[0];
        assert_eq!(
            (term.value, term.weight, term.product, term.added),
            (9, 2, 18, 9)
        );
    }

    #[test]
    fn a_letter_in_the_value_is_noted_once() {
        let mut recorder = Recorder::default();
        note_letters(&mut recorder, "t.R1", "A1");
        note_letters(&mut recorder, "t.R1", "12");
        recorder.check(|| Check {
            rule: "t.R1",
            positions: vec![],
            steps: vec![],
            accepted: vec![],
            ok: true,
        });
        assert_eq!(recorder.checks[0].steps.len(), 1);
    }
}
