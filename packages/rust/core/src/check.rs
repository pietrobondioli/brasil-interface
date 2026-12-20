//! Check-digit arithmetic shared by the weighted-sum rules (contract section 4.1).

/// Sum of `value * weight`. `zip` stops at the shorter slice, so no index can fail.
pub(crate) fn weighted(values: &[u32], weights: &[u32]) -> u32 {
    values.iter().zip(weights).map(|(v, w)| v * w).sum()
}

/// Mod-11 complement used by CPF, PIS and CNPJ: remainders 0 and 1 give 0, else `11 - r`.
pub(crate) fn mod11_complement(sum: u32) -> u32 {
    match sum % 11 {
        0 | 1 => 0,
        r => 11 - r,
    }
}

/// True when every digit is the same (CPF R5, CNH R6).
pub(crate) fn all_same(d: &[u32]) -> bool {
    d.first().is_some_and(|first| d.iter().all(|x| x == first))
}

/// Decimal digits of a canonical string. Callers check the alphabet first.
pub(crate) fn digits(s: &str) -> Vec<u32> {
    s.chars().filter_map(|c| c.to_digit(10)).collect()
}

/// Digit values back to text.
pub(crate) fn text(d: &[u32]) -> String {
    d.iter().filter_map(|&x| char::from_digit(x, 10)).collect()
}
