//! Input normalisation shared by every domain (C-NORM-1..8).

use crate::Error;
use crate::error::invalid_input;

/// C-NORM-8: longer inputs are rejected before any other work.
const MAX_CHARS: usize = 256;

/// C-NORM-2: the exact Unicode `White_Space` set. Not the platform trim, which
/// strips other characters (U+FEFF, U+001C-001F).
fn is_white_space(c: char) -> bool {
    matches!(
        c,
        '\u{9}'..='\u{d}'
            | ' '
            | '\u{85}'
            | '\u{a0}'
            | '\u{1680}'
            | '\u{2000}'..='\u{200a}'
            | '\u{2028}'
            | '\u{2029}'
            | '\u{202f}'
            | '\u{205f}'
            | '\u{3000}'
    )
}

/// Trim, drop the domain's separators, fold ASCII `a`-`z` to upper case, then
/// check the alphabet (`0-9`, plus `A-Z` when `alnum`) and the allowed lengths.
///
/// Folding runs for every domain. In digit-only domains a letter is rejected
/// either way, so the result is the same as folding only where the spec says.
pub(crate) fn canonical(
    function: &'static str,
    value: &str,
    separators: &[char],
    alnum: bool,
    lengths: &[usize],
) -> Result<String, Error> {
    if value.chars().nth(MAX_CHARS).is_some() {
        return Err(invalid_input(function));
    }
    let s: String = value
        .trim_matches(is_white_space)
        .chars()
        .filter(|c| !separators.contains(c))
        .map(|c| c.to_ascii_uppercase())
        .collect();
    let alphabet_ok = s
        .chars()
        .all(|c| c.is_ascii_digit() || (alnum && c.is_ascii_uppercase()));
    if alphabet_ok && lengths.contains(&s.len()) {
        Ok(s)
    } else {
        Err(invalid_input(function))
    }
}

/// Display mask (contract `normalisation.mask`): each `d` takes the next
/// canonical char, every other char is literal.
pub(crate) fn mask(pattern: &str, canonical: &str) -> String {
    let mut chars = canonical.chars();
    pattern
        .chars()
        .map(|p| {
            if p == 'd' {
                chars.next().unwrap_or(p)
            } else {
                p
            }
        })
        .collect()
}
