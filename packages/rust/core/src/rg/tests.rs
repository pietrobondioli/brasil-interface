use super::*;

fn no_check(value: &str, uf: &str) -> Result<bool, Error> {
    is_valid_with(value, uf, IsValidOptions { check_digit: false })
}

#[test]
fn sp_has_a_check_character() {
    for v in [
        "12.030.001-1",
        "24.598.973-0",
        "24.598.981-X",
        "24.598.981-x",
        "12.345.678-2",
        "11.111.111-0",
    ] {
        assert_eq!(is_valid(v, "SP"), Ok(true), "{v}");
    }
    for v in ["24.598.981-1", "12.030.001-2"] {
        assert_eq!(is_valid(v, "SP"), Ok(false), "{v}");
        assert_eq!(no_check(v, "SP"), Ok(true), "{v}");
    }
}

#[test]
fn sp_shape_is_checked_before_the_check_digit() {
    for v in [
        "",
        "12030001",
        "1203000111",
        "12030001A",
        "1203000é1",
        "120300011/",
        "24.598.98X-1",
    ] {
        let error = format(v, "SP").unwrap_err();
        assert_eq!(error.kind.as_str(), "invalid_input", "{v}");
        assert_eq!(error.rule, "rg.R2", "{v}");
        assert_eq!(is_valid(v, "SP"), Ok(false), "{v}");
    }
}

#[test]
fn rj_has_a_check_digit() {
    for v in ["2.799.811-1", "1.234.567-4", "27998111", " 2799811-1 "] {
        assert_eq!(is_valid(v, "RJ"), Ok(true), "{v}");
    }
    assert_eq!(is_valid("2.799.811-2", "RJ"), Ok(false));
    assert_eq!(no_check("2.799.811-2", "RJ"), Ok(true));
    assert_eq!(format("2.799.811", "RJ").unwrap_err().rule, "rg.R4");
    assert_eq!(parse("2.799.811-1", "RJ").unwrap(), "27998111");
}

#[test]
fn mg_takes_an_optional_m_and_checks_the_digits() {
    for v in ["M27998111", "m27998111", "27998111"] {
        assert_eq!(is_valid(v, "MG"), Ok(true), "{v}");
    }
    assert_eq!(is_valid("M27998112", "MG"), Ok(false));
    assert_eq!(no_check("M27998112", "MG"), Ok(true));
    for v in ["M2799811", "MM27998111", ""] {
        assert_eq!(parse(v, "MG").unwrap_err().rule, "rg.R6", "{v}");
    }
    assert_eq!(format("27998111", "MG").unwrap(), "M27998111");
    assert_eq!(parse("27998111", "MG").unwrap(), "M27998111");
}

#[test]
fn other_ufs_are_shape_only_and_refuse_the_check_digit() {
    assert_eq!(
        is_valid("1234567890", "RS").unwrap_err().kind.as_str(),
        "unsupported"
    );
    assert_eq!(no_check("1234567890", "RS"), Ok(true));
    for v in ["", "12/3", "12!"] {
        assert_eq!(no_check(v, "RS"), Ok(false), "{v}");
    }
    assert_eq!(format("ab-12", "rs").unwrap(), "AB12");
    assert_eq!(parse(" ab 12 ", "RS").unwrap(), "AB12");
    let error = format("", "RS").unwrap_err();
    assert_eq!(
        (error.kind.as_str(), error.rule),
        ("invalid_input", "rg.R8")
    );
}

#[test]
fn an_over_long_value_is_not_a_value() {
    let long = "1".repeat(257);
    assert_eq!(format(&long, "SP").unwrap_err().rule, "rg.R2");
    assert_eq!(parse(&long, "RS").unwrap_err().rule, "rg.R8");
    assert_eq!(parse(&long, "MG").unwrap_err().rule, "rg.R6");
    assert_eq!(is_valid(&long, "RJ"), Ok(false));
}

#[test]
fn the_uf_is_checked_first() {
    for error in [
        is_valid("", "XX").unwrap_err(),
        format("", "XX").unwrap_err(),
        parse("", "XX").unwrap_err(),
        generate_with(GenerateOptions {
            uf: Some("XX".to_owned()),
            formatted: false,
        })
        .unwrap_err(),
    ] {
        assert_eq!(error.kind.as_str(), "invalid_argument");
        assert_eq!((error.field, error.rule), (Some("uf"), "C-NORM-9"));
    }
    assert_eq!(is_valid("", "SP"), Ok(false));
}

#[test]
fn check_digit_defaults_to_true() {
    assert!(IsValidOptions::default().check_digit);
    assert_eq!(is_valid("1234567890", "RS").unwrap_err().rule, "rg.R9");
}

#[test]
fn formats_each_uf_and_masks_the_right_way() {
    assert_eq!(format("120300011", "SP").unwrap(), "12.030.001-1");
    assert_eq!(format("24.598.981-x", "SP").unwrap(), "24.598.981-X");
    assert_eq!(format("2799811-1", "RJ").unwrap(), "2.799.811-1");
    assert_eq!(format("1234567890", "RS").unwrap(), "1234567890");
}

#[test]
fn generates_valid_values_for_each_uf() {
    for _ in 0..200 {
        for (uf, formatted) in [
            ("SP", false),
            ("SP", true),
            ("RJ", false),
            ("RJ", true),
            ("MG", false),
            ("MG", true),
        ] {
            let value = generate_with(GenerateOptions {
                uf: Some(uf.to_owned()),
                formatted,
            })
            .unwrap();
            assert_eq!(is_valid(&value, uf), Ok(true), "{uf} {value}");
        }
    }
}

#[test]
fn generate_without_a_uf_picks_one_of_the_three() {
    for _ in 0..200 {
        let value = generate().unwrap();
        assert!(
            ["SP", "RJ", "MG"]
                .iter()
                .any(|uf| is_valid(&value, uf) == Ok(true)),
            "{value}"
        );
        let masked = generate_with(GenerateOptions {
            uf: None,
            formatted: true,
        })
        .unwrap();
        assert!(
            ["SP", "RJ", "MG"]
                .iter()
                .any(|uf| is_valid(&masked, uf) == Ok(true)),
            "{masked}"
        );
    }
}

#[test]
fn generate_refuses_the_other_ufs() {
    let error = generate_with(GenerateOptions {
        uf: Some("RS".to_owned()),
        formatted: false,
    })
    .unwrap_err();
    assert_eq!((error.kind.as_str(), error.rule), ("unsupported", "rg.R10"));
}

#[test]
fn an_unspecified_uf_draws_each_of_the_three_rules() {
    let (mut mg, mut sp, mut rj) = (false, false, false);
    for _ in 0..300 {
        let value = generate().unwrap_or_default();
        // An SP value always passes the SP check, and an RJ value always passes the RJ one.
        // A value that passes only one of them can come from that rule alone.
        let sp_ok = is_valid(&value, "SP") == Ok(true);
        let rj_ok = is_valid(&value, "RJ") == Ok(true);
        mg |= value.starts_with('M');
        sp |= sp_ok && !rj_ok;
        rj |= rj_ok && !sp_ok;
    }
    assert!(mg && sp && rj);
}

#[test]
fn explain_says_what_a_remainder_of_0_or_1_writes() {
    for (value, note) in [
        ("11.111.111-0", "11 - 0 = 11, written 0"),
        ("00.000.005-X", "11 - 1 = 10, written X"),
    ] {
        let mut recorder = Recorder::default();
        assert!(explain(value, "SP", &mut recorder).unwrap().1, "{value}");
        let said = recorder.checks[0]
            .steps
            .iter()
            .any(|step| matches!(step, crate::explain::Step::Note { text, .. } if text == note));
        assert!(said, "{value}");
    }
}

#[test]
fn the_rj_check_digit_stands_at_position_8() {
    let mut recorder = Recorder::default();
    assert!(explain("1.234.567-4", "RJ", &mut recorder).unwrap().1);
    let check = recorder
        .checks
        .iter()
        .find(|check| check.rule == "rg.R5")
        .unwrap();
    assert_eq!(check.positions, vec![8]);
}
