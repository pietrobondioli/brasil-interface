//! Check-digit arithmetic shared by the weighted-sum rules (contract section 4.1).

/// Sum of `value * weight`. `zip` stops at the shorter slice, so no index can fail.
pub fn weighted(values: &[u32], weights: &[u32]) -> u32 {
    values.iter().zip(weights).map(|(v, w)| v * w).sum()
}

/// Mod-11 complement used by CPF, PIS and CNPJ: remainders 0 and 1 give 0, else `11 - r`.
pub const fn mod11_complement(sum: u32) -> u32 {
    match sum % 11 {
        0 | 1 => 0,
        r => 11 - r,
    }
}

/// Mod-10 digit with weights 2 and 1 from the right, products above 9 summed by their digits
/// (boleto R5, R9).
pub fn mod10(d: &[u32]) -> u32 {
    let sum: u32 = d
        .iter()
        .rev()
        .zip([2, 1].into_iter().cycle())
        .map(|(v, w)| (v * w) / 10 + (v * w) % 10)
        .sum();
    (10 - sum % 10) % 10
}

/// Mod-11 digit with weights 2 to 9 from the right, repeated (boleto R4, R9).
pub fn mod11_cyclic(d: &[u32]) -> u32 {
    mod11_complement(
        d.iter()
            .rev()
            .zip((2..=9).cycle())
            .map(|(v, w)| v * w)
            .sum(),
    )
}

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
