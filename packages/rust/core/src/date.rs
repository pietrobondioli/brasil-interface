//! National and state holidays (`date.R1`-`date.R16`), and business days (`date.R17`-`date.R20`).
//!
//! Dates are ISO strings. With the option `uf`, the holidays of that state count too; a state with
//! a row on hold gives [`ErrorKind::Unsupported`](crate::ErrorKind::Unsupported) for every date.
//!
//! ```
//! use brasil_interface::date::{self, IsHolidayOptions};
//! assert_eq!(date::is_holiday("2026-12-25"), Ok(true));
//! let sp = IsHolidayOptions { uf: Some("SP".to_owned()) };
//! assert_eq!(date::is_holiday_with("2026-07-09", sp), Ok(true));
//! ```

use crate::calendar::{day, iso_date, parse, weekday, year_of};
use crate::error::{invalid_argument, invalid_input, unsupported};
use crate::generated_data::{DATE_HOLIDAYS, DateHolidaysRow};
use crate::number;
use crate::{Error, uf};

/// Options for [`is_holiday_with`]. The default is the national holidays only.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct IsHolidayOptions {
    /// The state whose holidays count too.
    pub uf: Option<String>,
}

/// Options for [`get_holidays_with`]. The default is the national holidays only.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct GetHolidaysOptions {
    /// The state whose holidays are listed too.
    pub uf: Option<String>,
}

/// One holiday.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Holiday {
    /// The ISO date.
    pub date: String,
    /// The name, in Portuguese.
    pub name: String,
    /// `BR` for a national holiday, else the UF.
    pub scope: String,
}

/// Easter Sunday of a year (`date.R11`: Meeus, Jones and Butcher).
const fn easter(year: i64) -> i64 {
    let (golden, century, rest) = (year % 19, year / 100, year % 100);
    let moon_shift = (century - (century + 8) / 25 + 1) / 3;
    let epact = (19 * golden + century - century / 4 - moon_shift + 15) % 30;
    let to_sunday = (32 + 2 * (century % 4) + 2 * (rest / 4) - epact - rest % 4) % 7;
    let late = (golden + 11 * epact + 22 * to_sunday) / 451;
    let n = epact + to_sunday - 7 * late + 114;
    day(year, n / 31, n % 31 + 1)
}

/// The day a row's rule gives in a year: `MM-DD`, `easter+n`, `easter-n` or `date.R13`.
fn day_of_rule(rule: &str, year: i64) -> i64 {
    let number = |s: &str| s.parse::<i64>().unwrap_or_default();
    if let Some(offset) = rule.strip_prefix("easter") {
        return easter(year) + number(offset);
    }
    let Some((month, d)) = rule.split_once('-') else {
        // `date.R13`: SC, 25 November. A weekday moves to the next Sunday.
        let d = day(year, 11, 25);
        return match weekday(d) {
            0 | 6 => d,
            w => d + 7 - w,
        };
    };
    day(year, number(month), number(d))
}

/// The day a row gives in a year, or `None` when its law is not in force on that day
/// (`date.R5`). ISO dates compare as text.
fn day_of_row(row: &DateHolidaysRow, year: i64) -> Option<i64> {
    let day = day_of_rule(row.rule, year);
    let date = iso_date(day)?;
    let from = row.valid_from.unwrap_or(&date);
    let until = row.valid_until.unwrap_or(&date);
    (from..=until).contains(&date.as_str()).then_some(day)
}

/// The date a row gives in a year, or `None` as [`day_of_row`].
fn date_of(row: &DateHolidaysRow, year: i64) -> Option<String> {
    day_of_row(row, year).and_then(iso_date)
}

/// The holiday rows of the country and of the UF given, if any (`date.R7`).
fn rows(
    function: &'static str,
    uf: Option<&str>,
) -> Result<impl Iterator<Item = &'static DateHolidaysRow>, Error> {
    let scope = uf.map_or(Ok("BR"), |uf| uf::canonical(function, uf))?;
    let in_scope = move |row: &&DateHolidaysRow| row.uf == "BR" || row.uf == scope;
    let mut held = DATE_HOLIDAYS.iter().filter(in_scope);
    if held.any(|row| row.answer == "unsupported") {
        return Err(unsupported(
            function,
            "date.R7",
            "the holidays of this UF are on hold",
        ));
    }
    let is_holiday = |row: &&DateHolidaysRow| row.answer == "holiday";
    Ok(DATE_HOLIDAYS.iter().filter(in_scope).filter(is_holiday))
}

/// Whether an ISO date is a national holiday. A date that does not exist gives `false`.
///
/// # Errors
///
/// None without options; see [`is_holiday_with`].
pub fn is_holiday(date: &str) -> Result<bool, Error> {
    is_holiday_with(date, IsHolidayOptions::default())
}

/// [`is_holiday`], counting the holidays of a state too.
///
/// # Errors
///
/// [`ErrorKind::InvalidArgument`](crate::ErrorKind::InvalidArgument) when `uf` is not one of the 27 codes; [`ErrorKind::Unsupported`](crate::ErrorKind::Unsupported) when its
/// holidays are on hold.
pub fn is_holiday_with(date: &str, options: IsHolidayOptions) -> Result<bool, Error> {
    let IsHolidayOptions { uf } = options;
    let mut rows = rows("date.isHoliday", uf.as_deref())?;
    Ok(parse(date).is_some_and(|day| {
        let year = year_of(day);
        rows.any(|row| date_of(row, year).as_deref() == Some(date))
    }))
}

/// The national holidays of a year, in date order.
///
/// # Errors
///
/// [`ErrorKind::InvalidArgument`](crate::ErrorKind::InvalidArgument) when the year is not 1 to 9999.
pub fn get_holidays(year: i64) -> Result<Vec<Holiday>, Error> {
    get_holidays_with(year, GetHolidaysOptions::default())
}

/// [`get_holidays`], with the holidays of a state too.
///
/// # Errors
///
/// As [`is_holiday_with`] for the UF, and as [`get_holidays`] for the year.
pub fn get_holidays_with(year: i64, options: GetHolidaysOptions) -> Result<Vec<Holiday>, Error> {
    const FUNCTION: &str = "date.getHolidays";
    let GetHolidaysOptions { uf } = options;
    let rows = rows(FUNCTION, uf.as_deref())?;
    if !(1..=9999).contains(&year) {
        return Err(invalid_argument(
            FUNCTION,
            "year",
            "date.R16",
            "year must be 1 to 9999",
        ));
    }
    let mut holidays: Vec<Holiday> = rows
        .filter_map(|row| {
            Some(Holiday {
                date: date_of(row, year)?,
                name: row.name.unwrap_or_default().to_owned(),
                scope: row.uf.to_owned(),
            })
        })
        .collect();
    holidays.sort_by(|a, b| (&a.date, &a.scope, &a.name).cmp(&(&b.date, &b.scope, &b.name)));
    Ok(holidays)
}

mod business;
pub use business::{
    AddBusinessDaysOptions, BusinessDayOptions, DifferenceInBusinessDaysOptions,
    IsBusinessDayOptions, SubBusinessDaysOptions, add_business_days, add_business_days_with,
    difference_in_business_days, difference_in_business_days_with, is_business_day,
    is_business_day_with, sub_business_days, sub_business_days_with,
};

const MONTHS: [&str; 12] = [
    "janeiro",
    "fevereiro",
    "março",
    "abril",
    "maio",
    "junho",
    "julho",
    "agosto",
    "setembro",
    "outubro",
    "novembro",
    "dezembro",
];

/// The date written out in words, in lower case: `2024-03-02` is `dois de março de dois mil e vinte e quatro`
/// (date.R22).
///
/// # Errors
///
/// [`ErrorKind::InvalidInput`](crate::ErrorKind::InvalidInput) when `value` is not an existing ISO date (date.R21).
pub fn convert_to_words(value: &str) -> Result<String, Error> {
    const FUNCTION: &str = "date.convertToWords";
    if parse(value).is_none() {
        return Err(invalid_input(FUNCTION, "date.R21"));
    }
    let mut parts = value.split('-');
    let year = parts.next().unwrap_or_default();
    let month = parts
        .next()
        .and_then(|m| m.parse::<usize>().ok())
        .unwrap_or_default();
    let day = parts.next().unwrap_or_default();
    let day_words = if day.parse::<u8>().unwrap_or_default() == 1 {
        "primeiro".to_owned()
    } else {
        number::convert_to_words(day).unwrap_or_default()
    };
    let month_name = MONTHS
        .get(month.wrapping_sub(1))
        .copied()
        .unwrap_or_default();
    let year_words = number::convert_to_words(year).unwrap_or_default();
    Ok(format!("{day_words} de {month_name} de {year_words}"))
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::ErrorKind;

    #[test]
    fn business_days_match_the_hand_checked_values() {
        assert_eq!(is_business_day("2026-12-25"), Ok(false));
        assert_eq!(is_business_day("2026-12-28"), Ok(true));
        assert_eq!(
            add_business_days("2026-12-24", 1).as_deref(),
            Ok("2026-12-28")
        );
        assert_eq!(
            sub_business_days("2026-12-28", 1).as_deref(),
            Ok("2026-12-24")
        );
        assert_eq!(
            difference_in_business_days("2026-12-24", "2026-12-28"),
            Ok(1)
        );
        assert_eq!(
            difference_in_business_days("2026-12-28", "2026-12-24"),
            Ok(-1)
        );
        assert_eq!(
            add_business_days("2000-01-03", 26_000).as_deref(),
            Ok("2102-06-30")
        );
        assert_eq!(
            add_business_days("9999-12-31", 1).map_err(|e| e.kind),
            Err(ErrorKind::OutOfRange)
        );
        // From the first day the walk goes to the next business day, inside the calendar.
        assert_eq!(
            add_business_days("0001-01-01", 1).as_deref(),
            Ok("0001-01-02")
        );
        // 0001-01-01 is a holiday, so the walk back from 0001-01-02 leaves the calendar.
        assert_eq!(
            sub_business_days("0001-01-02", 1).map_err(|e| e.kind),
            Err(ErrorKind::OutOfRange)
        );
    }

    #[test]
    fn convert_to_words_writes_an_existing_date_and_rejects_the_rest() {
        assert_eq!(
            convert_to_words("2024-03-02").unwrap(),
            "dois de março de dois mil e vinte e quatro"
        );
        assert!(convert_to_words("2024-04-31").is_err());
    }

    #[test]
    fn easter_matches_known_dates() {
        for (year, date) in [
            (1583, "1583-04-10"),
            (1961, "1961-04-02"),
            (2024, "2024-03-31"),
            (2025, "2025-04-20"),
            (2038, "2038-04-25"),
        ] {
            assert_eq!(iso_date(easter(year)).as_deref(), Some(date));
        }
    }

    #[test]
    fn holidays_work_at_both_ends_of_the_calendar() {
        for year in [1, 9999] {
            let holidays = get_holidays(year).unwrap();
            assert!(holidays.iter().all(|h| is_holiday(&h.date) == Ok(true)));
        }
    }
}
