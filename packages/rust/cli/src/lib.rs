//! The `brasili` library: the command table, the call helpers and the MCP server. `main.rs`
//! is the command line on top of it. Internal: nothing here is a stable API.

#[doc(hidden)]
pub mod call;
#[doc(hidden)]
pub mod csv;
#[doc(hidden)]
pub mod data;
#[doc(hidden)]
pub mod explain;
#[doc(hidden)]
pub mod generated;
#[doc(hidden)]
pub mod generated_tables;
#[doc(hidden)]
pub mod mcp;
#[doc(hidden)]
pub mod output;
