//! E-mail address by the WHATWG "valid e-mail address" syntax (`email.R1`-`email.R12`).
//! It checks the syntax only, never DNS or the mailbox.
//!
//! ```
//! use brasil_interface::email;
//! assert!(email::is_valid("pietro@example.com"));
//! assert!(!email::is_valid("user@-example.com"));
//! ```

use crate::norm::bounded;

/// The local-part characters besides ASCII letters and digits (WHATWG `atext`, plus `.`).
const LOCAL_SYMBOLS: &str = ".!#$%&'*+/=?^_`{|}~-";

/// Whether `value` is an e-mail address by the WHATWG syntax (`email.R1`-`email.R9`).
///
/// Never fails: any bad value gives `false`. There are no options (`email.R10`).
#[must_use]
pub fn is_valid(value: &str) -> bool {
    bounded(value).is_some_and(holds)
}

/// One `@`, a local part of one or more allowed characters, and a domain of labels.
fn holds(address: &str) -> bool {
    address.split_once('@').is_some_and(|(local, domain)| {
        !local.is_empty() && local.chars().all(is_local_char) && domain.split('.').all(is_label)
    })
}

fn is_local_char(c: char) -> bool {
    c.is_ascii_alphanumeric() || LOCAL_SYMBOLS.contains(c)
}

/// 1 to 63 ASCII letters, digits or hyphens, not starting or ending with a hyphen (`email.R4`).
fn is_label(label: &str) -> bool {
    let bytes = label.as_bytes();
    (1..=63).contains(&bytes.len())
        && bytes
            .iter()
            .all(|b| b.is_ascii_alphanumeric() || *b == b'-')
        && bytes.first().is_some_and(u8::is_ascii_alphanumeric)
        && bytes.last().is_some_and(u8::is_ascii_alphanumeric)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn accepts_the_whatwg_forms() {
        for v in [
            "pietro@example.com",
            "a@b",
            "a@b.c",
            "user@192.168.0.1",
            "user@localhost",
            "a..b@example.com",
            ".a@example.com",
            "a.@example.com",
            "USER@EXAMPLE.COM",
            "user@exemplo.com.br",
            "user@xn--exemplo-9ta.com.br",
            "user@ex-ample.com",
            "a!#$%&'*+/=?^_`{|}~-b@example.com",
            "user@example.com ",
            "\tuser@example.com ",
        ] {
            assert!(is_valid(v), "{v}");
        }
    }

    #[test]
    fn rejects_bad_labels_separators_and_text() {
        for v in [
            "",
            "   ",
            "userexample.com",
            "@example.com",
            "user@",
            "user@-example.com",
            "user@example-.com",
            "user@exa_mple.com",
            "user@example.com.",
            "user@example..com",
            "user@.example.com",
            "user name@example.com",
            "\"a b\"@example.com",
            "user@@example.com",
            "a@b@c",
            "user@[192.168.0.1]",
            "usuário@exemplo.com.br",
            "user@exemplo.çom",
        ] {
            assert!(!is_valid(v), "{v}");
        }
    }

    #[test]
    fn label_length_is_63() {
        let ok = format!("user@{}.com", "a".repeat(63));
        let too_long = format!("user@{}.com", "a".repeat(64));
        assert!(is_valid(&ok));
        assert!(!is_valid(&too_long));
    }

    #[test]
    fn length_cap_counts_the_raw_value() {
        let at_cap = format!("{}@example.com", "a".repeat(244));
        assert_eq!(at_cap.chars().count(), 256);
        assert!(is_valid(&at_cap));
        assert!(!is_valid(&format!("{at_cap}a")));
        assert!(!is_valid(&format!(" {at_cap}")));
        assert!(!is_valid(&"😀".repeat(257)));
    }
}
