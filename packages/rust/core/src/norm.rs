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

/// The rules a wrong shape breaks, checked in this order: symbol, letter or digit outside the
/// alphabet, length (C-NORM-3, C-NORM-4, C-NORM-7). A value that breaks none gives `Shape::rule`.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Steps {
    /// C-NORM-3: not an ASCII letter or digit.
    pub symbol: &'static str,
    /// C-NORM-4: an ASCII letter or digit outside the alphabet.
    pub alphabet: &'static str,
    /// C-NORM-7, C-NORM-1, C-NORM-8: the length is wrong, or the value is not text or too long.
    pub length: &'static str,
}

/// What normalisation removes from one identifier, and the form it must take after that.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Shape {
    /// The characters dropped before the check.
    pub separators: &'static [char],
    /// Whether upper-case ASCII letters are in the alphabet, besides the digits.
    pub alnum: bool,
    /// The lengths the form may have, in characters.
    pub lengths: &'static [usize],
    /// The rule of a value that passes the steps but fails the domain's pattern, or of every
    /// wrong shape when `steps` is `None`.
    pub rule: &'static str,
    /// Which rule each step breaks, when they differ from `rule`.
    pub steps: Option<Steps>,
}

const fn in_alphabet(c: char, shape: &Shape) -> bool {
    c.is_ascii_digit() || (shape.alnum && c.is_ascii_uppercase())
}

/// `value` trimmed, separators gone, ASCII letters upper case. None when it is over the cap.
fn folded(value: &str, shape: &Shape) -> Option<String> {
    Some(
        bounded(value)?
            .chars()
            .filter(|c| !shape.separators.contains(c))
            .map(|c| c.to_ascii_uppercase())
            .collect(),
    )
}

/// The rule of the first step of `shape.steps` that `s` breaks, else `shape.rule`.
fn broken_rule(shape: &Shape, s: Option<&str>) -> &'static str {
    let Some(steps) = shape.steps else {
        return shape.rule;
    };
    let Some(s) = s else {
        return steps.length;
    };
    if !s.chars().all(|c| c.is_ascii_alphanumeric()) {
        steps.symbol
    } else if !s.chars().all(|c| in_alphabet(c, shape)) {
        steps.alphabet
    } else {
        steps.length
    }
}

/// Trim, drop the shape's separators, fold ASCII `a`-`z` to upper case, then check the alphabet
/// and the lengths. The error names the rule the value breaks first.
///
/// Folding runs for every domain. In digit-only domains a letter is rejected either way, so the
/// result is the same as folding only where the spec says.
pub fn canonical(function: &'static str, value: &str, shape: &Shape) -> Result<String, Error> {
    match folded(value, shape) {
        Some(s) if s.chars().all(|c| in_alphabet(c, shape)) && shape.lengths.contains(&s.len()) => {
            Ok(s)
        }
        s => Err(invalid_input(function, broken_rule(shape, s.as_deref()))),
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
