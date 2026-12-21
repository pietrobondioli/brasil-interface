//! Calendar days as whole numbers: days since 1970-01-01, Gregorian, with no time or time zone.

/// Days from 1970-01-01 to a date. Years count from March, so a leap day ends its year.
pub const fn day(year: i64, month: i64, day: i64) -> i64 {
    let y = if month > 2 { year } else { year - 1 };
    let days_before_month = (153 * ((month + 9) % 12) + 2) / 5;
    365 * y + y.div_euclid(4) - y.div_euclid(100) + y.div_euclid(400) + days_before_month + day
        - 719_469
}

/// The year, month and day of a day.
pub const fn civil(n: i64) -> (i64, i64, i64) {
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

/// The day a text names in the form of `pattern`, where `y`, `m` and `d` mark the digits and any
/// other character is itself. `None` when the text differs or the date does not exist.
pub fn parse(pattern: &str, text: &str) -> Option<i64> {
    let (mut year, mut month, mut of_month) = (0, 0, 0);
    if pattern.len() != text.len() {
        return None;
    }
    for (p, c) in pattern.chars().zip(text.chars()) {
        let field = match p {
            'y' => &mut year,
            'm' => &mut month,
            'd' => &mut of_month,
            _ if p == c => continue,
            _ => return None,
        };
        *field = *field * 10 + i64::from(c.to_digit(10)?);
    }
    let n = day(year, month, of_month);
    (year > 0 && civil(n) == (year, month, of_month)).then_some(n)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_day_from_year_1_to_9999_round_trips() {
        for n in day(1, 1, 1)..=day(9999, 12, 31) {
            let (y, m, d) = civil(n);
            assert_eq!(day(y, m, d), n);
        }
        assert_eq!(civil(0), (1970, 1, 1));
    }

    #[test]
    fn parse_reads_only_the_pattern() {
        assert_eq!(parse("yyyy-mm-dd", "1970-01-02"), Some(1));
        assert_eq!(parse("dd/mm/yyyy", "02/01/1970"), Some(1));
        for bad in [
            "1970-1-2",
            "1970-02-30",
            "0000-01-01",
            "1970/01/02",
            "197a-01-02",
            "",
        ] {
            assert_eq!(parse("yyyy-mm-dd", bad), None, "{bad}");
        }
    }
}
