use super::*;

#[test]
fn crc_check_value() {
    assert_eq!(crc16("123456789", &mut ()), "29B1");
}

#[test]
fn what_build_writes_get_info_reads() {
    let input = PixCodeInput {
        amount: Some("0.5".to_owned()),
        txid: Some("A1".to_owned()),
        description: Some("Conta 12".to_owned()),
        ..PixCodeInput::new("+5561912345678", "Fulano de Tal", "BRASILIA")
    };
    let code = build(&input).unwrap();
    assert!(is_valid(&code));
    let info = get_info(&code).unwrap();
    assert_eq!(info.pix_key.as_ref(), Some(&input.pix_key));
    assert_eq!((info.amount, info.url), (input.amount, None));
    assert_eq!(info.txid, "A1");
    let wrong_crc = format!("{}0000", code.get(..code.len() - 4).unwrap());
    assert_eq!(
        get_info(&wrong_crc),
        Err(bad_check_digit("pixCode.getInfo", "pixCode.R9"))
    );
}

#[test]
fn an_amount_is_a_number_or_a_form_problem() {
    for amount in ["1.00", "0", "10.5", "12.34"] {
        assert_eq!(amount_rule(amount), None, "{amount}");
    }
    // A number that is written right but too long or too big breaks R22.
    for amount in ["12345678901", "1234567890123", "-1.00", "1.000", "+7"] {
        assert_eq!(amount_rule(amount), Some("pixCode.R22"), "{amount}");
    }
    // Anything else is the form, R21: a comma, letters, nothing, or 14 characters.
    for amount in [
        "1,00",
        "1.a",
        "a.1",
        "",
        "12345678901234",
        "1.",
        ".5",
        "--1",
    ] {
        assert_eq!(amount_rule(amount), Some("pixCode.R21"), "{amount}");
    }
}

#[test]
fn written_needs_digits_on_both_sides_of_one_point() {
    for (text, want) in [
        ("1", true),
        ("12.34", true),
        ("+1.5", true),
        ("-1.5", true),
        ("", false),
        ("+", false),
        ("-", false),
        (".5", false),
        ("1.", false),
        ("1.a", false),
        ("a.1", false),
        ("1..2", false),
        ("1.2.3", false),
        ("1,00", false),
        ("--1", false),
    ] {
        assert_eq!(written(text), want, "{text:?}");
    }
}

#[test]
fn a_txid_of_25_characters_fits_field_62() {
    let input = PixCodeInput {
        txid: Some("A".repeat(25)),
        ..PixCodeInput::new("+5561912345678", "Fulano de Tal", "BRASILIA")
    };
    let code = build(&input).unwrap();
    assert!(is_valid(&code));
}

#[test]
fn the_crc_is_read_at_the_last_four_positions() {
    let code = build(&PixCodeInput::new(
        "+5561912345678",
        "Fulano de Tal",
        "BRASILIA",
    ))
    .unwrap();
    let mut recorder = Recorder::default();
    assert!(explain(&code, &mut recorder).unwrap().1);
    let crc = recorder
        .checks
        .iter()
        .find(|check| check.rule == "pixCode.R9")
        .unwrap();
    let end = code.len();
    assert_eq!(crc.positions, (end - 3..=end).collect::<Vec<_>>());
}

#[test]
fn only_a_real_scheme_counts_as_one() {
    for url in ["https://a", "FTP://a", "a+b.c-1://a"] {
        assert!(has_scheme(url), "{url}");
    }
    for url in ["a.com/x", "1a://b", "://b", "a/b://c"] {
        assert!(!has_scheme(url), "{url}");
    }
}
