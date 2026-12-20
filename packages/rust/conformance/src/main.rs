//! Eval program entry point: the request loop on stdin and stdout (see `lib.rs`).

use std::io;

fn main() -> io::Result<()> {
    brasil_interface_conformance::serve(&mut io::stdin().lock(), &mut io::stdout().lock())
}
