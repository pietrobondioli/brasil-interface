//! Random draws without a dependency.
//!
//! `RandomState::new()` takes fresh keys from the process-wide random seed on
//! every call (std bumps a per-thread counter), so hashing a fixed value through
//! a new state gives a different `u64` each time. This is not a CSPRNG. It is
//! enough for test data, which is all `generate` returns (C-SIG-5).

use std::hash::{BuildHasher, Hasher, RandomState};

fn next_u64() -> u64 {
    let mut hasher = RandomState::new().build_hasher();
    hasher.write_u8(0);
    hasher.finish()
}

/// A value in `0..n`. Modulo bias is negligible for test data. Returns 0 when `n` is 0.
pub fn below(n: u32) -> u32 {
    next_u64()
        .checked_rem(u64::from(n))
        .and_then(|r| u32::try_from(r).ok())
        .unwrap_or(0)
}

/// A random capital letter, `A` to `Z`.
pub fn upper_letter() -> char {
    char::from_digit(10 + below(26), 36).map_or('A', |c| c.to_ascii_uppercase())
}

/// `count` random decimal digits.
pub fn digits(count: usize) -> Vec<u32> {
    (0..count).map(|_| below(10)).collect()
}

/// `count` random digits, at least two, that are not all the same. The first two always differ,
/// so no check-digit rule that forbids all-same values needs a retry loop.
pub fn digits_not_all_same(count: usize) -> Vec<u32> {
    let first = below(10);
    let second = (first + 1 + below(9)) % 10;
    let mut d = vec![first, second];
    d.extend(digits(count.saturating_sub(2)));
    d
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::BTreeSet;

    #[test]
    fn below_reaches_every_value_of_its_range() {
        let seen: BTreeSet<u32> = (0..1000).map(|_| below(10)).collect();
        assert_eq!(
            seen.into_iter().collect::<Vec<_>>(),
            (0..10).collect::<Vec<_>>()
        );
    }

    #[test]
    fn the_first_two_digits_of_a_draw_differ() {
        for _ in 0..1000 {
            let d = digits_not_all_same(9);
            assert_eq!(d.len(), 9);
            assert_ne!(d[0], d[1]);
        }
    }
}
