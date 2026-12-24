//! Every `generate` function in the command table answers with a value. The generated dispatch
//! lists each one by hand, so a removed arm or a stub that returns nothing would pass the other tests.

use brasili::call::{self, Request};
use brasili::generated::COMMANDS;
use serde_json::Map;

#[test]
fn every_generate_function_answers_with_a_value() {
    let options = Map::new();
    let mut seen = 0;
    for command in COMMANDS.iter().copied().flatten() {
        // Functions that take no arguments: the ones this test can call with an empty request.
        if command.op != "generate" || !command.params.is_empty() {
            continue;
        }
        seen += 1;
        let request = Request {
            id: command.id,
            args: &[],
            options: &options,
        };
        let value = call::run(&request).expect(command.id);
        assert!(
            value.as_str().is_some_and(|text| !text.is_empty()),
            "{} does not answer with text",
            command.id
        );
    }
    assert!(seen >= 4, "only {seen} generate functions in the table");
}
