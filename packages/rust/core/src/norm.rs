//! Input normalisation shared by every domain (C-NORM-1..8).

use crate::Error;
use crate::error::invalid_input;

/// C-NORM-8: longer inputs are rejected before any other work.
const MAX_CHARS: usize = 256;

/// C-NORM-2: the exact Unicode `White_Space` set. Not the platform trim, which
/// strips other characters (U+FEFF, U+001C-001F).
const fn is_white_space(c: char) -> bool {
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

/// `s` without the C-NORM-2 spaces at its ends.
pub fn trim(s: &str) -> &str {
    s.trim_matches(is_white_space)
}

/// [`trim`], then each run of spaces becomes one U+0020.
pub fn collapse(s: &str) -> String {
    let words: Vec<&str> = s.split(is_white_space).filter(|w| !w.is_empty()).collect();
    words.join(" ")
}

/// The form two names are compared in: one space between words, no accents, ASCII lower case
/// (C-NORM-10). Accents fold by this table and nothing else.
pub fn fold(name: &str) -> String {
    collapse(name)
        .chars()
        .map(|c| match c {
            'á' | 'à' | 'â' | 'ã' | 'ä' | 'Á' | 'À' | 'Â' | 'Ã' | 'Ä' => 'a',
            'ç' | 'Ç' => 'c',
            'é' | 'ê' | 'É' | 'Ê' => 'e',
            'í' | 'Í' => 'i',
            'ó' | 'ô' | 'õ' | 'Ó' | 'Ô' | 'Õ' => 'o',
            'ú' | 'ü' | 'Ú' | 'Ü' => 'u',
            other => other.to_ascii_lowercase(),
        })
        .collect()
}

/// `value` trimmed, or `None` when it is over the cap (C-NORM-8).
pub fn bounded(value: &str) -> Option<&str> {
    value.chars().nth(MAX_CHARS).is_none().then(|| trim(value))
}

/// Whether every character is an ASCII digit (C-NORM-4). True for an empty string.
pub fn all_digits(s: &str) -> bool {
    s.bytes().all(|b| b.is_ascii_digit())
}

/// Trim, drop the domain's separators, fold ASCII `a`-`z` to upper case, then
/// check the alphabet (`0-9`, plus `A-Z` when `alnum`) and the allowed lengths.
/// `rule` is the shape's rule id, named in the error.
///
/// Folding runs for every domain. In digit-only domains a letter is rejected
/// either way, so the result is the same as folding only where the spec says.
pub fn canonical(
    function: &'static str,
    value: &str,
    separators: &[char],
    alnum: bool,
    lengths: &[usize],
    rule: &'static str,
) -> Result<String, Error> {
    let s: String = bounded(value)
        .ok_or_else(|| invalid_input(function, rule))?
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
        Err(invalid_input(function, rule))
    }
}

/// Display mask (contract `normalisation.mask`): each `d` takes the next
/// canonical char, every other char is literal.
pub fn mask(pattern: &str, canonical: &str) -> String {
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
