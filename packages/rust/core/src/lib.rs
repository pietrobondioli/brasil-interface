//! Brazilian document identifiers: CPF, CNPJ, PIS, CNH, voter ID and RENAVAM.
//!
//! `is_valid` never fails: a bad value gives `false`. `format`, `parse` and
//! `get_info` return [`Error`] with a spec kind. `generate` returns test data only.
//!
//! ```
//! use brasil_interface::{cpf, Error};
//! assert!(cpf::is_valid("529.982.247-25"));
//! assert_eq!(cpf::parse("529 982 247 25").unwrap(), "52998224725");
//! let err: Error = cpf::parse("123").unwrap_err();
//! assert_eq!(err.kind(), "invalid_input");
//! ```

pub mod cnh;
pub mod cnpj;
pub mod cpf;
pub mod pis;
pub mod renavam;
pub mod voter_id;

mod check;
mod error;
mod generated_data;
mod norm;
mod random;

pub use error::Error;
