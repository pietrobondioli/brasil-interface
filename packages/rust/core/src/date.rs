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
use crate::error::{invalid_argument, invalid_input, out_of_range, unsupported};
use crate::generated_data::{DATE_HOLIDAYS, DateHolidaysRow};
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

/// Options of the business-day functions (`date.R17`). The default is the national holidays only.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct BusinessDayOptions {
    /// The state whose holidays count too.
    pub uf: Option<String>,
}

/// Options for [`is_business_day_with`].
pub type IsBusinessDayOptions = BusinessDayOptions;
/// Options for [`add_business_days_with`].
pub type AddBusinessDaysOptions = BusinessDayOptions;
/// Options for [`sub_business_days_with`].
pub type SubBusinessDaysOptions = BusinessDayOptions;
/// Options for [`difference_in_business_days_with`].
pub type DifferenceInBusinessDaysOptions = BusinessDayOptions;

/// The first and the last day of the calendar (C-SIG-10): 0001-01-01 and 9999-12-31.
const FIRST_DAY: i64 = day(1, 1, 1);
const LAST_DAY: i64 = day(9999, 12, 31);
const RANGE: &str = "the result is outside 0001-01-01 to 9999-12-31";

/// The business days of one scope (`date.R17`). The holidays of a year are read once per call,
/// when the walk first reaches that year (DEC-261). A walk visits each year in one run, so the
/// last year read is enough.
struct Calendar {
    rows: Vec<&'static DateHolidaysRow>,
    /// The last year read, with the days of its holidays.
    year: Option<(i64, Vec<i64>)>,
}

impl Calendar {
    fn new(function: &'static str, uf: Option<&str>) -> Result<Self, Error> {
        Ok(Self {
            rows: rows(function, uf)?.collect(),
            year: None,
        })
    }

    /// Monday to Friday, and not a holiday of the scope.
    fn business(&mut self, day: i64) -> bool {
        if matches!(weekday(day), 0 | 6) {
            return false;
        }
        let year = year_of(day);
        if self.year.as_ref().is_none_or(|(read, _)| *read != year) {
            let holidays = self
                .rows
                .iter()
                .filter_map(|row| day_of_row(row, year))
                .collect();
            self.year = Some((year, holidays));
        }
        self.year
            .as_ref()
            .is_some_and(|(_, holidays)| !holidays.contains(&day))
    }
}

/// Whether a date is a business day: Monday to Friday and not a holiday (`date.R17`). A date that
/// does not exist gives `false` (DEC-260).
///
/// # Errors
///
/// None without options; see [`is_business_day_with`].
pub fn is_business_day(date: &str) -> Result<bool, Error> {
    is_business_day_with(date, IsBusinessDayOptions::default())
}

/// [`is_business_day`], counting the holidays of a state too.
///
/// # Errors
///
/// As [`is_holiday_with`] for the UF.
pub fn is_business_day_with(date: &str, options: IsBusinessDayOptions) -> Result<bool, Error> {
    let BusinessDayOptions { uf } = options;
    let mut calendar = Calendar::new("date.isBusinessDay", uf.as_deref())?;
    Ok(parse(date).is_some_and(|day| calendar.business(day)))
}

/// Steps `n` business days from a date: forward for `step` 1, back for `step` -1. The options,
/// then `n`, then the date are checked (C-SIG-12). Each business day is at least one day away, so
/// more days than are left is out of range (DEC-261).
fn walk(
    function: &'static str,
    rule: &'static str,
    date: &str,
    n: i64,
    uf: Option<&str>,
    step: i64,
) -> Result<String, Error> {
    let mut calendar = Calendar::new(function, uf)?;
    if n < 0 {
        return Err(invalid_argument(
            function,
            "n",
            rule,
            "n must be a whole number, 0 or more",
        ));
    }
    let day = parse(date).ok_or_else(|| invalid_input(function, "date.R2"))?;
    let room = if step > 0 {
        LAST_DAY - day
    } else {
        day - FIRST_DAY
    };
    if n > room {
        return Err(out_of_range(function, rule, RANGE));
    }
    // Once the walk leaves the calendar it never comes back, so the end is the only check.
    let mut cur = day;
    let mut left = n;
    while left > 0 {
        cur += step;
        if calendar.business(cur) {
            left -= 1;
        }
    }
    iso_date(cur).ok_or_else(|| out_of_range(function, rule, RANGE))
}

/// The n-th business day after a date. `n` 0 gives the date unchanged (`date.R18`).
///
/// # Errors
///
/// None without options; see [`add_business_days_with`].
pub fn add_business_days(date: &str, n: i64) -> Result<String, Error> {
    add_business_days_with(date, n, AddBusinessDaysOptions::default())
}

/// [`add_business_days`], counting the holidays of a state too.
///
/// # Errors
///
/// `invalid_argument` for a negative `n` or a bad UF, `invalid_input` for a date that is not a
/// real ISO date, `out_of_range` past 9999-12-31, and `unsupported` for a UF on hold.
pub fn add_business_days_with(
    date: &str,
    n: i64,
    options: AddBusinessDaysOptions,
) -> Result<String, Error> {
    let BusinessDayOptions { uf } = options;
    walk(
        "date.addBusinessDays",
        "date.R18",
        date,
        n,
        uf.as_deref(),
        1,
    )
}

/// The n-th business day before a date. `n` 0 gives the date unchanged (`date.R19`).
///
/// # Errors
///
/// None without options; see [`sub_business_days_with`].
pub fn sub_business_days(date: &str, n: i64) -> Result<String, Error> {
    sub_business_days_with(date, n, SubBusinessDaysOptions::default())
}

/// [`sub_business_days`], counting the holidays of a state too.
///
/// # Errors
///
/// As [`add_business_days_with`], with `out_of_range` before 0001-01-01.
pub fn sub_business_days_with(
    date: &str,
    n: i64,
    options: SubBusinessDaysOptions,
) -> Result<String, Error> {
    let BusinessDayOptions { uf } = options;
    walk(
        "date.subBusinessDays",
        "date.R19",
        date,
        n,
        uf.as_deref(),
        -1,
    )
}

/// The business days after `start_date` up to and including `end_date` (`date.R20`). The count is
/// negative when `end_date` comes first.
///
/// # Errors
///
/// None without options; see [`difference_in_business_days_with`].
pub fn difference_in_business_days(start_date: &str, end_date: &str) -> Result<i64, Error> {
    difference_in_business_days_with(
        start_date,
        end_date,
        DifferenceInBusinessDaysOptions::default(),
    )
}

/// [`difference_in_business_days`], counting the holidays of a state too.
///
/// # Errors
///
/// `invalid_input` for a date that is not a real ISO date, and the option errors of
/// [`add_business_days_with`].
pub fn difference_in_business_days_with(
    start_date: &str,
    end_date: &str,
    options: DifferenceInBusinessDaysOptions,
) -> Result<i64, Error> {
    const FUNCTION: &str = "date.differenceInBusinessDays";
    let BusinessDayOptions { uf } = options;
    let mut calendar = Calendar::new(FUNCTION, uf.as_deref())?;
    let (Some(start), Some(end)) = (parse(start_date), parse(end_date)) else {
        return Err(invalid_input(FUNCTION, "date.R2"));
    };
    let mut count = 0;
    for day in start.min(end) + 1..=start.max(end) {
        if calendar.business(day) {
            count += 1;
        }
    }
    Ok(if start <= end { count } else { -count })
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
        // 0001-01-01 is a holiday, so the walk back from 0001-01-02 leaves the calendar.
        assert_eq!(
            sub_business_days("0001-01-02", 1).map_err(|e| e.kind),
            Err(ErrorKind::OutOfRange)
        );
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
