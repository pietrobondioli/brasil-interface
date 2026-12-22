//! Values of the pilot domains that the spec cases do not have.

use brasil_interface::boleto::{self, GetInfoOptions};
use brasil_interface::{date, iban};

#[test]
fn a_line_as_long_as_the_other_type_has_the_wrong_shape() {
    let kind = |value: String| {
        boleto::get_info(&value)
            .err()
            .map(|error| error.kind.as_str())
    };
    assert_eq!(
        kind(format!("836{}", "0".repeat(44))),
        Some("invalid_input")
    );
    assert_eq!(
        kind(format!("001{}", "0".repeat(45))),
        Some("invalid_input")
    );
}

#[test]
fn the_due_date_is_at_most_4499_days_before_as_of() {
    let due = |as_of: &str| {
        let options = GetInfoOptions {
            as_of: Some(as_of.to_owned()),
        };
        let info = boleto::get_info_with("00195166600000123450123456789012345678901234", options);
        info.ok().and_then(|info| info.due_date)
    };
    assert_eq!(due("2039-04-15").as_deref(), Some("2026-12-20"));
    assert_eq!(due("2039-04-16").as_deref(), Some("2051-08-11"));
}

/// Good Friday, two days before the Easter of published tables, over several centuries.
#[test]
fn good_friday_follows_easter() {
    for (year, day) in [
        (1818, "1818-03-20"),
        (1900, "1900-04-13"),
        (1886, "1886-04-23"),
        (1943, "1943-04-23"),
        (1954, "1954-04-16"),
        (1981, "1981-04-17"),
        (2008, "2008-03-21"),
        (2016, "2016-03-25"),
        (2038, "2038-04-23"),
        (2049, "2049-04-16"),
        (2076, "2076-04-17"),
        (2100, "2100-03-26"),
        (2285, "2285-03-20"),
    ] {
        let holidays = date::get_holidays(year).unwrap_or_default();
        assert!(holidays.iter().any(|holiday| holiday.date == day), "{day}");
    }
}

#[test]
fn a_working_day_is_not_a_holiday() {
    assert_eq!(date::is_holiday("2026-12-24").ok(), Some(false));
    assert_eq!(date::is_holiday("2026-12-25").ok(), Some(true));
}

#[test]
fn an_iban_letter_is_allowed_only_in_the_last_two_places() {
    // Letters at positions 28 and 29 (`iban.R8`); the check pair is 60 (mod 97 gives 1).
    assert!(iban::is_valid("BR6013909960308246281948219AZ"));
    assert_eq!(
        iban::format("BR18A0360305000010009795493C1")
            .err()
            .map(|error| error.kind.as_str()),
        Some("invalid_input")
    );
}

/// `iban.R3`: a check pair of 01 or 99 is out of 02 to 98, even when the mod-97 check holds.
#[test]
fn an_iban_check_pair_outside_02_to_98_is_refused() {
    assert!(!iban::is_valid("BR010401198036494205552667869"));
    assert!(!iban::is_valid("BR995200370478303553570013141"));
}
