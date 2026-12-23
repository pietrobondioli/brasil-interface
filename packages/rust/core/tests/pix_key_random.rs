//! Random Pix keys (pixKey.R6): 36 characters in the form 8-4-4-4-12, lower-case hexadecimal.
//! The version and variant bits are not checked (open point 2 in the spec), so only the form is.

use brasil_interface::ErrorKind;
use brasil_interface::pix_key;

#[test]
fn a_random_key_in_the_lower_case_form_is_a_random_key() {
    let info = pix_key::get_info("123e4567-e89b-12d3-a456-426614174000").expect("random key");
    assert_eq!(info.r#type, "random");
}

#[test]
fn a_random_key_with_upper_case_hexadecimal_is_invalid_input() {
    let error = pix_key::get_info("123E4567-E89B-12D3-A456-426614174000").err();
    let error = error.expect("upper case");
    assert_eq!(
        (error.kind, error.rule),
        (ErrorKind::InvalidInput, "pixKey.R6")
    );
}
