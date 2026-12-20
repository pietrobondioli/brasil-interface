//! The library's dispatch refuses ids outside the spec table. The command line never sends
//! one, so these calls go to the library directly.

use std::error::Error;

use brasili::generated::{call, call_api};
use serde_json::Map;

#[test]
fn unknown_functions_and_api_operations_are_refused() -> Result<(), Box<dyn Error>> {
    let none = Map::new();
    for id in [
        "nope.isValid",
        "cpf.nope",
        "cnpj.nope",
        "pis.nope",
        "cnh.nope",
        "voterId.nope",
        "renavam.nope",
    ] {
        let error = call(id, "", &none).err().ok_or(id)?;
        assert_eq!(
            (error.kind(), error.function()),
            ("invalid_argument", "brasili"),
            "{id}"
        );
    }
    let error = call_api("nope", None, &none).err().ok_or("nope")?;
    assert_eq!(error.function, "brasili");
    Ok(())
}
