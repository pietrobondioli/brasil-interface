//! Business days (`date.R17`-`date.R20`): Monday to Friday that is not a holiday of the scope.
//!
//! The holidays of a state count with the option `uf`, as for [`is_holiday_with`](super::is_holiday_with).

use super::{day_of_row, rows};
use crate::Error;
use crate::calendar::{day, iso_date, parse, weekday, year_of};
use crate::error::{invalid_argument, invalid_input, out_of_range};
use crate::generated_data::DateHolidaysRow;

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
/// As [`super::is_holiday_with`] for the UF.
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
    // Each business day is at least one day away, so a walk that leaves the calendar is out of range.
    let mut cur = day;
    let mut left = n;
    while left > 0 {
        cur += step;
        if calendar.business(cur) {
            left -= 1;
        }
        // Once the walk leaves the calendar it never comes back: `iso_date` refuses that date.
        if !(FIRST_DAY..=LAST_DAY).contains(&cur) {
            break;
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
