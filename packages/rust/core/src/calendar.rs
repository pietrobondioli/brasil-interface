//! Calendar days as whole numbers: days since 1970-01-01, Gregorian, with no time or time zone.

use crate::norm::all_digits;

/// Days from 1970-01-01 to a date. Years count from March, so a leap day ends its year.
pub const fn day(year: i64, month: i64, day: i64) -> i64 {
    let y = if month > 2 { year } else { year - 1 };
    let days_before_month = (153 * ((month + 9) % 12) + 2) / 5;
    365 * y + y.div_euclid(4) - y.div_euclid(100) + y.div_euclid(400) + days_before_month + day
        - 719_469
}

/// The year, month and day of a day in years 1 to 9999.
const fn civil(n: i64) -> (i64, i64, i64) {
    let z = n + 719_468;
    let era = z.div_euclid(146_097);
    let of_era = z.rem_euclid(146_097);
    let year_of_era = (of_era - of_era / 1460 + of_era / 36_524 - of_era / 146_096) / 365;
    let of_year = of_era - (365 * year_of_era + year_of_era / 4 - year_of_era / 100);
    let m = (5 * of_year + 2) / 153;
    let month = if m < 10 { m + 3 } else { m - 9 };
    let year = year_of_era + era * 400 + (month <= 2) as i64;
    (year, month, of_year - (153 * m + 2) / 5 + 1)
}

/// The ISO date of a day, or `None` outside years 0001 to 9999 (C-SIG-10).
pub fn iso_date(n: i64) -> Option<String> {
    let (year, month, day) = civil(n);
    (1..=9999)
        .contains(&year)
        .then(|| format!("{year:04}-{month:02}-{day:02}"))
}

/// The day of an ISO date, or `None` when the text is not one or the date does not exist (C-SIG-10).
pub fn parse(value: &str) -> Option<i64> {
    // The length bounds the numbers, so `day` cannot overflow.
    let mut parts = Some(value)
        .filter(|v| v.len() == 10)?
        .split('-')
        .map(|p| p.parse::<i64>().ok().filter(|_| all_digits(p)));
    let mut next = || parts.next().flatten();
    let n = day(next()?, next()?, next()?);
    // Only a real date, written with every digit, prints back as it came.
    (iso_date(n).as_deref() == Some(value)).then_some(n)
}

/// The year of a day in years 1 to 9999.
pub const fn year_of(n: i64) -> i64 {
    civil(n).0
}

/// 0 for Sunday to 6 for Saturday.
pub const fn weekday(n: i64) -> i64 {
    (n + 4).rem_euclid(7)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_day_from_year_1_to_9999_round_trips() {
        let (first, last) = (day(1, 1, 1), day(9999, 12, 31));
        assert_eq!((first, day(1970, 1, 1), last), (-719_162, 0, 2_932_896));
        for n in first..=last {
            let (y, m, d) = civil(n);
            assert_eq!(day(y, m, d), n);
        }
        assert_eq!(iso_date(first).as_deref(), Some("0001-01-01"));
        assert_eq!(iso_date(last).as_deref(), Some("9999-12-31"));
        assert_eq!((iso_date(first - 1), iso_date(last + 1)), (None, None));
    }

    #[test]
    fn parse_refuses_what_is_not_an_iso_date() {
        for bad in [
            "",
            "2026",
            "2026-02",
            "2026010100",
            "2026-01010",
            "2026-02-30",
            "2026-2-3",
            "0000-01-01",
            "2026-13-01",
            "2026-01-01 ",
            "+026-01-01",
            "2026-01-01-01",
            "99999999999999999999-01-01",
            "9223372036854775807-01-01",
        ] {
            assert_eq!(parse(bad), None, "{bad}");
        }
        assert_eq!(parse("2024-02-29"), Some(19_782));
    }

    #[test]
    fn weekday_counts_from_sunday() {
        // 1970-01-01 was a Thursday, and 2026-11-25 a Wednesday.
        assert_eq!(weekday(0), 4);
        assert_eq!(weekday(day(2026, 11, 25)), 3);
        assert_eq!(weekday(day(1, 1, 1)), 1);
    }
}
