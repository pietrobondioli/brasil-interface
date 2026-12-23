//! Vehicle plate (PIV): 7 characters, Mercosul `LLLNLNN` or old `LLLNNNN` (`licensePlate.R1`-`R13`).
//! A plate has no check digit.
//!
//! ```
//! use brasil_interface::license_plate;
//! assert!(license_plate::is_valid("ABC-1234"));
//! assert_eq!(license_plate::convert_to_mercosul("ABC1234").unwrap(), "ABC1C34");
//! ```

use crate::error::invalid_input;
use crate::norm::{bounded, mask};
use crate::{Error, random};

const SEPARATORS: [char; 2] = ['-', ' '];
/// `L` is a letter, `N` a digit (`licensePlate.R4`, `licensePlate.R5`).
const MERCOSUL: &str = "LLLNLNN";
const LEGACY: &str = "LLLNNNN";

/// The two plate formats (`licensePlate.R4`, `licensePlate.R5`).
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub enum PlateFormat {
    /// `LLLNLNN`, issued under Resolução CONTRAN 969/2022.
    #[default]
    Mercosul,
    /// `LLLNNNN`, still valid (Resolução CONTRAN 969/2022, art. 2 §3).
    Legacy,
}

/// Options for [`generate_with`]. The default is an unmasked Mercosul plate.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct GenerateOptions {
    /// Return the display mask: `AAA1A11` or `AAA-1111`.
    pub formatted: bool,
    /// The format to draw.
    pub plate_format: PlateFormat,
}

/// Result of [`get_format`] (`licensePlate.R9`).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct LicensePlateFormat {
    /// `mercosul` or `legacy`.
    pub format: String,
}

/// Trim, drop the separators, fold ASCII case, then check the characters: a symbol anywhere is
/// `licensePlate.R2`, then any other letter or digit outside `A-Z0-9` is `licensePlate.R3`. The length
/// (`licensePlate.R1`) comes last, the ts `brokenRule` order.
fn canonical(function: &'static str, value: &str) -> Result<String, Error> {
    let trimmed = bounded(value).ok_or_else(|| invalid_input(function, "licensePlate.R1"))?;
    let plate: String = trimmed
        .chars()
        .filter(|c| !SEPARATORS.contains(c))
        .map(|c| c.to_ascii_uppercase())
        .collect();
    if plate.chars().any(|c| !c.is_alphanumeric()) {
        return Err(invalid_input(function, "licensePlate.R2"));
    }
    if !plate
        .chars()
        .all(|c| c.is_ascii_uppercase() || c.is_ascii_digit())
    {
        return Err(invalid_input(function, "licensePlate.R3"));
    }
    if plate.len() == 7 {
        Ok(plate)
    } else {
        Err(invalid_input(function, "licensePlate.R1"))
    }
}

fn matches_pattern(plate: &str, pattern: &str) -> bool {
    plate.len() == pattern.len()
        && plate
            .bytes()
            .zip(pattern.bytes())
            .all(|(c, slot)| match slot {
                b'L' => c.is_ascii_uppercase(),
                _ => c.is_ascii_digit(),
            })
}

/// The format of a canonical plate, if it has one (`licensePlate.R4`, `licensePlate.R5`).
fn shape(plate: &str) -> Option<PlateFormat> {
    if matches_pattern(plate, MERCOSUL) {
        Some(PlateFormat::Mercosul)
    } else if matches_pattern(plate, LEGACY) {
        Some(PlateFormat::Legacy)
    } else {
        None
    }
}

/// The format of a canonical plate, or the rule that the caller names when it has none.
fn known(function: &'static str, plate: &str, rule: &'static str) -> Result<PlateFormat, Error> {
    shape(plate).ok_or_else(|| invalid_input(function, rule))
}

const fn name(format: PlateFormat) -> &'static str {
    match format {
        PlateFormat::Mercosul => "mercosul",
        PlateFormat::Legacy => "legacy",
    }
}

/// The display mask of a format (`licensePlate.R8`). A Mercosul plate has no separator.
const fn mask_of(format: PlateFormat) -> &'static str {
    match format {
        PlateFormat::Mercosul => "ddddddd",
        PlateFormat::Legacy => "ddd-dddd",
    }
}

/// The letter for a digit in position 5 of an old plate: `0` gives `A`, `9` gives `J` (`licensePlate.R10`).
fn letter_for(digit: char) -> char {
    char::from_u32(u32::from(digit) + u32::from(b'A' - b'0')).unwrap_or(digit)
}

fn digit() -> char {
    char::from_digit(random::below(10), 10).unwrap_or('0')
}

/// Whether `value` is a plate in either format (`licensePlate.R1`-`R7`).
///
/// Never fails: any bad value gives `false`.
#[must_use]
pub fn is_valid(value: &str) -> bool {
    canonical("licensePlate.isValid", value).is_ok_and(|plate| shape(&plate).is_some())
}

/// The plate in its display mask: `AAA-1111` or `AAA1A11` (`licensePlate.R3`, `licensePlate.R8`).
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is not a plate in either format.
pub fn format(value: &str) -> Result<String, Error> {
    let plate = canonical("licensePlate.format", value)?;
    let format = known("licensePlate.format", &plate, "licensePlate.R4")?;
    Ok(mask(mask_of(format), &plate))
}

/// The canonical 7-character form of a plate valid under `licensePlate.R6`, with no mask
/// (`licensePlate.R14`).
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) for the rules of [`format()`].
pub fn parse(value: &str) -> Result<String, Error> {
    let plate = canonical("licensePlate.parse", value)?;
    known("licensePlate.parse", &plate, "licensePlate.R4")?;
    Ok(plate)
}

/// Draw a random plate of the chosen format (`licensePlate.R13`). Test data only: it may be a real plate.
#[must_use]
pub fn generate() -> String {
    generate_with(GenerateOptions::default())
}

/// [`generate`] with options (`licensePlate.R13`). Test data only.
#[must_use]
pub fn generate_with(options: GenerateOptions) -> String {
    let format = options.plate_format;
    let pattern = match format {
        PlateFormat::Mercosul => MERCOSUL,
        PlateFormat::Legacy => LEGACY,
    };
    let plate: String = pattern
        .chars()
        .map(|slot| {
            if slot == 'L' {
                random::upper_letter()
            } else {
                digit()
            }
        })
        .collect();
    if options.formatted {
        mask(mask_of(format), &plate)
    } else {
        plate
    }
}

/// The format of a valid plate: `mercosul` or `legacy` (`licensePlate.R9`).
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is not a plate in either format.
pub fn get_format(value: &str) -> Result<LicensePlateFormat, Error> {
    let plate = canonical("licensePlate.getFormat", value)?;
    let format = known("licensePlate.getFormat", &plate, "licensePlate.R9")?;
    Ok(LicensePlateFormat {
        format: name(format).to_owned(),
    })
}

/// The Mercosul form of a plate. An old plate gets its position-5 letter; a Mercosul plate is
/// returned as it is (`licensePlate.R10`, `licensePlate.R11`).
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when the value is not a plate in either format.
pub fn convert_to_mercosul(value: &str) -> Result<String, Error> {
    let plate = canonical("licensePlate.convertToMercosul", value)?;
    match known("licensePlate.convertToMercosul", &plate, "licensePlate.R12")? {
        PlateFormat::Mercosul => Ok(plate),
        PlateFormat::Legacy => Ok(plate
            .chars()
            .enumerate()
            .map(|(i, c)| if i == 4 { letter_for(c) } else { c })
            .collect()),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::error::invalid_input;

    const PARSE: &str = "licensePlate.parse";

    #[test]
    fn parse_returns_the_canonical_plate_without_a_mask() {
        assert_eq!(parse("abc-1d23").unwrap(), "ABC1D23");
        assert_eq!(parse("ABC 1234").unwrap(), "ABC1234");
        assert_eq!(parse(" ABC1D23 ").unwrap(), "ABC1D23");
    }

    #[test]
    fn parse_names_the_failing_rule() {
        assert_eq!(
            parse("ABC/1234"),
            Err(invalid_input(PARSE, "licensePlate.R2"))
        );
        assert_eq!(
            parse("ABC1Ç23"),
            Err(invalid_input(PARSE, "licensePlate.R3"))
        );
        assert_eq!(
            parse("ABÇ!D23"),
            Err(invalid_input(PARSE, "licensePlate.R2"))
        );
        assert_eq!(
            parse("ABC123"),
            Err(invalid_input(PARSE, "licensePlate.R1"))
        );
        assert_eq!(
            parse("ABC1DE3"),
            Err(invalid_input(PARSE, "licensePlate.R4"))
        );
    }

    #[test]
    fn checks_both_formats_and_the_shape() {
        for v in [
            "ABC1D23",
            "ABC1234",
            "ABC1D24",
            "abc1d23",
            "ABC-1234",
            " ABC1D23 ",
        ] {
            assert!(is_valid(v), "{v}");
        }
        for v in [
            "", "   ", "ABC/1234", "ABC.1234", "ABC123", "ABC12345", "ABC1DE3", "AB1C234",
            "ABC١D23", "ABC1Ç23",
        ] {
            assert!(!is_valid(v), "{v}");
        }
        let long = "ABC1D23".repeat(40);
        assert!(!is_valid(&long));
    }

    #[test]
    fn formats_each_shape_and_rejects_the_rest() {
        assert_eq!(format("ABC1D23").unwrap(), "ABC1D23");
        assert_eq!(format("abc1d23").unwrap(), "ABC1D23");
        assert_eq!(format("ABC1234").unwrap(), "ABC-1234");
        assert_eq!(format("ABC 1234").unwrap(), "ABC-1234");
        assert_eq!(
            format("ABC/1234"),
            Err(invalid_input("licensePlate.format", "licensePlate.R2"))
        );
        assert_eq!(
            format("ABC1Ç23"),
            Err(invalid_input("licensePlate.format", "licensePlate.R3"))
        );
        assert_eq!(
            format("ABC123"),
            Err(invalid_input("licensePlate.format", "licensePlate.R1"))
        );
        assert_eq!(
            format("ABC1DE3"),
            Err(invalid_input("licensePlate.format", "licensePlate.R4"))
        );
        assert_eq!(
            format(""),
            Err(invalid_input("licensePlate.format", "licensePlate.R1"))
        );
    }

    #[test]
    fn reports_the_format_of_a_valid_plate() {
        let mercosul = get_format("abc1d23").unwrap();
        assert_eq!(mercosul.format, "mercosul");
        assert_eq!(get_format("ABC-1234").unwrap().format, "legacy");
        assert_eq!(
            get_format("ABC123"),
            Err(invalid_input("licensePlate.getFormat", "licensePlate.R1"))
        );
        assert_eq!(
            get_format("ABC1DE3"),
            Err(invalid_input("licensePlate.getFormat", "licensePlate.R9"))
        );
    }

    #[test]
    fn converts_old_plates_and_keeps_mercosul() {
        assert_eq!(convert_to_mercosul("ABC1234").unwrap(), "ABC1C34");
        assert_eq!(convert_to_mercosul("ABC1034").unwrap(), "ABC1A34");
        assert_eq!(convert_to_mercosul("ABC1934").unwrap(), "ABC1J34");
        assert_eq!(convert_to_mercosul("ABC-1234").unwrap(), "ABC1C34");
        assert_eq!(convert_to_mercosul("abc1234").unwrap(), "ABC1C34");
        assert_eq!(convert_to_mercosul("ABC1D23").unwrap(), "ABC1D23");
        assert_eq!(
            convert_to_mercosul("ABC123"),
            Err(invalid_input(
                "licensePlate.convertToMercosul",
                "licensePlate.R1"
            ))
        );
        assert_eq!(
            convert_to_mercosul("ABC1DE3"),
            Err(invalid_input(
                "licensePlate.convertToMercosul",
                "licensePlate.R12"
            ))
        );
    }

    #[test]
    fn generates_valid_plates_in_each_format() {
        for _ in 0..200 {
            let mercosul = generate();
            assert!(matches_pattern(&mercosul, MERCOSUL), "{mercosul}");
            let legacy = generate_with(GenerateOptions {
                formatted: false,
                plate_format: PlateFormat::Legacy,
            });
            assert!(matches_pattern(&legacy, LEGACY), "{legacy}");
            let masked = generate_with(GenerateOptions {
                formatted: true,
                plate_format: PlateFormat::Legacy,
            });
            assert_eq!(masked.len(), 8);
            assert!(is_valid(&masked));
            assert!(is_valid(&generate_with(GenerateOptions {
                formatted: true,
                plate_format: PlateFormat::Mercosul,
            })));
        }
    }
}
