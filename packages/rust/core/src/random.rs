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
pub(crate) fn below(n: u32) -> u32 {
    next_u64()
        .checked_rem(u64::from(n))
        .and_then(|r| u32::try_from(r).ok())
        .unwrap_or(0)
}

/// `count` random decimal digits.
pub(crate) fn digits(count: usize) -> Vec<u32> {
    (0..count).map(|_| below(10)).collect()
}
