//! Pix payloads that miss a field, which the spec cases do not show one by one.

use brasil_interface::pix_code;

#[test]
fn a_payload_without_a_field_it_needs_has_the_wrong_shape() {
    let head = "00020126270014br.gov.bcb.pix0105a@b.c5204000053039865802BR5901A";
    let kind = |fields: &str| {
        // The CRC is wrong on purpose: it is looked at only when the shape is right.
        let result = pix_code::get_info(&format!("{fields}63040000"));
        result.err().map(|error| error.kind.as_str())
    };
    assert_eq!(
        kind(&format!("{head}6001B62050501X")),
        Some("invalid_check_digit")
    );
    for rest in ["", "6001B", "6001B6201X", "6001B62050501X27060102AB"] {
        assert_eq!(
            kind(&format!("{head}{rest}")),
            Some("invalid_input"),
            "{rest}"
        );
    }
    assert!(!pix_code::is_valid(""));
}

#[test]
fn a_merchant_category_code_is_exactly_four_digits() {
    // Tag 52 with a two-digit value, then with four letters. The CRC is wrong on purpose.
    let rest = "53039865802BR5901A6001B62050501X63040000";
    for mcc in ["12", "ABCD"] {
        let payload = format!(
            "00020126270014br.gov.bcb.pix0105a@b.c52{:02}{mcc}{rest}",
            mcc.len()
        );
        let kind = pix_code::get_info(&payload)
            .err()
            .map(|error| error.kind.as_str());
        assert_eq!(kind, Some("invalid_input"), "{mcc}");
    }
}
