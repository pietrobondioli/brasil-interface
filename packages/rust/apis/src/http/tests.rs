use super::*;

#[test]
fn the_longest_timeout_is_a_year() {
    assert_eq!(LONGEST, Duration::from_hours(365 * 24));
}

#[test]
fn retry_after_reads_both_forms() {
    assert_eq!(retry_after("\t 30 "), Some(Duration::from_secs(30)));
    for (text, seconds) in [
        ("Wed, 21 Oct 2015 07:28:05 GMT", 1_445_412_485),
        ("Sun, 06 Nov 1994 08:49:37 GMT", 784_111_777),
        ("Sunday, 06-Nov-94 08:49:37 GMT", 784_111_777),
        ("Sun Nov  6 08:49:37 1994", 784_111_777),
        ("Wed Nov 16 08:49:37 1994", 784_975_777),
    ] {
        assert_eq!(http_date(text, 2026), Some(seconds), "{text}");
    }
    assert_eq!(
        retry_after("Wed, 21 Oct 2015 07:28:00 GMT"),
        Some(Duration::ZERO)
    );
    // A date before 1970 is in the past too (C-NET-3).
    assert_eq!(
        retry_after("Wed, 31 Dec 1969 07:28:00 GMT"),
        Some(Duration::ZERO)
    );
}

#[test]
fn a_wait_or_a_count_over_2_147_483_647_seconds_gives_nothing() {
    assert_eq!(
        retry_after("2147483647"),
        Some(Duration::from_secs(2_147_483_647))
    );
    assert_eq!(retry_after("2147483648"), None);
    assert_eq!(retry_after("Fri, 31 Dec 9999 23:59:59 GMT"), None);
}

#[test]
fn a_base_url_takes_each_character_c_net_2_allows() {
    for c in (b'!'..=b'~')
        .map(char::from)
        .filter(|c| !"?#\\".contains(*c))
    {
        let url = format!("http://127.0.0.1:1/a{c}b");
        assert!(is_web_root(&encoded(&url)), "{url}");
    }
    assert_eq!(encoded("http://h/a{b}|c"), "http://h/a%7Bb%7D%7Cc");
    assert!(!is_web_root("http://h/a\\b"));
}

#[test]
fn a_host_with_an_underscore_or_an_ipv6_literal_is_a_web_root() {
    assert!(is_web_root("http://my_host.example:8080"));
    assert!(is_web_root("http://[::1]:8080"));
    assert!(is_web_root("http://[::1]"));
    assert!(!is_web_root("http://[abc]:80"));
    assert!(!is_web_root("http://[::1]x:80"));
}

#[test]
fn a_two_digit_year_is_at_most_50_years_ahead() {
    assert_eq!(full_year("26", 2026), Some(2026));
    assert_eq!(full_year("76", 2026), Some(2076));
    assert_eq!(full_year("77", 2026), Some(1977));
    assert_eq!(full_year("1994", 2026), None);
}

#[test]
fn retry_after_ignores_anything_else() {
    for bad in [
        "soon",
        "",
        "-1",
        "1.5",
        "99999999999999999999",
        "Wed, 21 Oct 2015 07:28:00 UTC",
        "Wed, 21 Out 2015 07:28:00 GMT",
        "Wed, 32 Oct 2015 07:28:00 GMT",
        "Wed, 21 Oct 2015 xx:28:00 GMT",
        "Wed, 21 Oct 2015 07:99:00 GMT",
        "Wed, 21 Oct 2015 07:28:-1 GMT",
        "Wed, 21 Oct 2015 25:00:00 GMT",
        "Wed, 21 Oct 2015 23:59:60 GMT",
        "Wed, 21 Oct 2015 7:28:00 GMT",
        "Wed, 31 Feb 2015 07:28:00 GMT",
        "Sun, 29 Feb 2026 08:49:37 GMT",
        "Sun, 01 Jan 0000 00:00:00 GMT",
        "Xyz, 21 Oct 2015 07:28:00 GMT",
        "Sunnyday, 06-Nov-94 08:49:37 GMT",
        "Sun Nov  6 25:00:00 1994",
        "Wed, 21 Oct 2015 07:28 GMT",
        "Wed 21 Oct 2015 07:28:00 GMT",
        "Sunday 06-Nov-94 08:49:37 GMT",
        "Sunday, 06 08:49:37 GMT",
        "Sunday, 06-Nov 08:49:37 GMT",
        "Sunday, 06-Nov-1994 08:49:37 GMT",
    ] {
        assert_eq!(retry_after(bad), None, "{bad}");
    }
}

#[test]
fn a_two_digit_year_in_the_future_waits_until_then() {
    // Year 2060 is decades away from now, so the wait is long, not 0.
    let wait = retry_after("Sunday, 06-Nov-60 08:49:37 GMT").unwrap();
    assert!(wait > Duration::from_hours(24 * 365), "{wait:?}");
}
