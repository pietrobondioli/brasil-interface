//! Brazilian documents (CPF, CNPJ, PIS, CNH, voter ID, RENAVAM, state registration, CNJ process
//! number), phone numbers, municipalities, holidays, amounts in words, Pix codes and boletos.
//!
//! `is_valid` never fails because of the value: a bad value gives `false`. The other functions
//! return [`Error`] with a spec kind. `generate` returns test data only.
//!
//! ```
//! use brasil_interface::{cpf, Error};
//! assert!(cpf::is_valid("172.868.097-25"));
//! assert_eq!(cpf::parse("172 868 097 25").unwrap(), "17286809725");
//! let err: Error = cpf::parse("123").unwrap_err();
//! assert_eq!(err.kind.as_str(), "invalid_input");
//! ```

pub mod area_code;
pub mod bank;
pub mod boleto;
pub mod caepf;
pub mod cbo;
pub mod cei;
pub mod cep;
pub mod certidao;
pub mod cest;
pub mod cfop;
pub mod cid10;
pub mod class_trib;
pub mod cnae;
pub mod cnh;
pub mod cno;
pub mod cnpj;
pub mod cns;
pub mod cpf;
pub mod credit_card;
pub mod csosn;
pub mod cst;
pub mod cst_ibs_cbs;
pub mod currency;
pub mod date;
pub mod email;
#[doc(hidden)]
pub mod explain;
pub mod gtin;
pub mod iban;
pub mod ie;
pub mod isbn;
pub mod legal_nature;
pub mod legal_process;
pub mod license_plate;
pub mod municipality;
pub mod nbs;
pub mod ncm;
pub mod nfe_key;
pub mod nfse_key;
pub mod number;
pub mod passport;
pub mod phone;
pub mod pis;
pub mod pix_code;
pub mod pix_key;
pub mod renavam;
pub mod rg;
pub mod service_item;
pub mod state;
pub mod suframa;
pub mod text;
pub mod vin;
pub mod voter_id;

mod calendar;
mod check;
mod error;
#[doc(hidden)]
pub mod generated_area_code_area_codes;
#[doc(hidden)]
pub mod generated_bank_banks;
#[doc(hidden)]
pub mod generated_cbo_cbo;
mod generated_cep_cep_ranges;
#[doc(hidden)]
pub mod generated_cest_cest;
#[doc(hidden)]
pub mod generated_cest_segments;
#[doc(hidden)]
pub mod generated_cfop_cfop;
#[doc(hidden)]
pub mod generated_cid10_cid10;
#[doc(hidden)]
pub mod generated_class_trib_class_trib;
#[doc(hidden)]
pub mod generated_cnae_cnae;
#[doc(hidden)]
pub mod generated_cst_ibs_cbs_cst_ibs_cbs;
mod generated_data;
#[doc(hidden)]
pub mod generated_legal_nature_legal_nature;
#[doc(hidden)]
pub mod generated_municipality_municipalities;
#[doc(hidden)]
pub mod generated_nbs_codes;
#[doc(hidden)]
pub mod generated_ncm_ncm;
#[doc(hidden)]
pub mod generated_pix_key_area_codes;
#[doc(hidden)]
pub mod generated_service_item_subitems;
#[doc(hidden)]
pub mod generated_state_states;
mod norm;
mod random;
mod uf;

pub use error::{Error, ErrorKind};

/// The spec version this crate implements (C-VER-1).
pub const SPEC_VERSION: &str = "0.1.0";
