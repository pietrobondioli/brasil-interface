//! The client against raw replies from a local socket: what the replay fixtures cannot show
//! (refused connections, truncated bodies, the public host). The other cases, retries included,
//! run in the conformance crate.

use std::error::Error;
use std::io::{BufRead, BufReader, Write};
use std::net::{SocketAddr, TcpListener};
use std::process::Command;
use std::sync::mpsc;
use std::thread;
use std::time::Duration;

use brasil_interface_apis::{ApiError, ApiErrorKind, ClientOptions, bcb_sgs, ibge};

type TestResult = Result<(), Box<dyn Error>>;

/// Answers every connection with `reply`, then closes it. The receiver gets each request line.
fn fake(reply: &'static str) -> std::io::Result<(SocketAddr, mpsc::Receiver<String>)> {
    let listener = TcpListener::bind("127.0.0.1:0")?;
    let address = listener.local_addr()?;
    let (sender, lines) = mpsc::channel();
    thread::spawn(move || {
        for mut stream in listener.incoming().flatten() {
            let mut line = String::new();
            let mut reader = BufReader::new(&stream);
            let _ = reader.read_line(&mut line);
            // Read the headers too: closing with unread data resets the connection.
            let mut rest = String::new();
            while reader.read_line(&mut rest).is_ok_and(|n| n > 2) {
                rest.clear();
            }
            let _ = stream.write_all(reply.as_bytes());
            let _ = sender.send(line);
        }
    });
    Ok((address, lines))
}

fn at(address: SocketAddr) -> ClientOptions {
    ClientOptions {
        base_url: Some(format!("http://{address}")),
        ..ClientOptions::default()
    }
}

#[test]
fn a_truncated_body_is_a_network_error_after_two_retries() -> TestResult {
    // Promises 100 bytes, sends 2, then closes.
    let (address, lines) = fake("HTTP/1.1 200 OK\r\nContent-Length: 100\r\n\r\n[]")?;
    let error = ibge::list_states_with(at(address)).err().ok_or("states")?;
    assert_eq!(error.kind, ApiErrorKind::Network);
    assert_eq!(lines.try_iter().count(), 3);
    Ok(())
}

#[test]
fn a_refused_connection_is_a_network_error() -> TestResult {
    let address = TcpListener::bind("127.0.0.1:0")?.local_addr()?;
    let error = ibge::list_regions_with(at(address))
        .err()
        .ok_or("regions")?;
    assert_eq!(error.kind, ApiErrorKind::Network);
    Ok(())
}

#[test]
fn a_base_url_with_no_host_is_refused() {
    for url in ["https://", "https:host", "https:///host", "http://:80"] {
        let options = ClientOptions {
            base_url: Some(url.to_owned()),
            ..ClientOptions::default()
        };
        let kind = ibge::list_states_with(options).err().map(|e| e.kind);
        assert_eq!(kind, Some(ApiErrorKind::InvalidArgument), "{url}");
    }
}

#[test]
fn a_timeout_of_0_is_refused_by_every_function() {
    let zero = || ClientOptions {
        timeout: Some(Duration::ZERO),
        ..ClientOptions::default()
    };
    for error in [
        bcb_sgs::get_series_with(433, "2024-01-01", "2024-01-01", zero()).err(),
        ibge::list_regions_with(zero()).err(),
        ibge::list_states_with(zero()).err(),
        ibge::list_municipalities_with("SP", zero()).err(),
        ibge::get_municipality_with("3550308", zero()).err(),
        ibge::get_cnae_with("4929902", zero()).err(),
    ] {
        let kind = error.map(|e| e.kind);
        assert_eq!(kind, Some(ApiErrorKind::InvalidArgument));
    }
}

#[test]
fn an_error_displays_its_function_kind_and_message() {
    let options = ClientOptions {
        timeout: Some(Duration::ZERO),
        ..ClientOptions::default()
    };
    let shown = ibge::list_regions_with(options)
        .err()
        .map(|e| (e.to_string(), e.message));
    let want = shown
        .as_ref()
        .map(|(_, message)| format!("ibge.listRegions (invalid_argument): {message}"));
    assert!(want.is_some());
    assert_eq!(shown.map(|(text, _)| text), want);
}

/// Each function that takes no options calls the public host. A child process runs them behind a
/// proxy that refuses to connect, and the proxy sees which host they asked for.
#[test]
fn the_default_host_is_the_public_one() -> TestResult {
    let (address, lines) = fake("HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n")?;
    let status = Command::new(std::env::current_exe()?)
        .args(["--exact", "calls_without_options", "--ignored"])
        .env("ALL_PROXY", format!("http://{address}"))
        .env("NO_PROXY", "")
        .status()?;
    assert!(status.success());
    let mut hosts: Vec<String> = lines.try_iter().collect();
    hosts.sort();
    hosts.dedup();
    assert_eq!(
        hosts,
        [
            "CONNECT api.bcb.gov.br:443 HTTP/1.1\r\n",
            "CONNECT servicodados.ibge.gov.br:443 HTTP/1.1\r\n"
        ]
    );
    Ok(())
}

#[test]
#[ignore = "run by the_default_host_is_the_public_one, behind its proxy"]
fn calls_without_options() {
    // Without the proxy these would reach the live services.
    assert!(std::env::var_os("ALL_PROXY").is_some());
    let calls: [fn() -> Option<ApiError>; 6] = [
        || bcb_sgs::get_series(433, "2024-01-01", "2024-01-01").err(),
        || ibge::list_regions().err(),
        || ibge::list_states().err(),
        || ibge::list_municipalities("SP").err(),
        || ibge::get_municipality("3550308").err(),
        || ibge::get_cnae("4929902").err(),
    ];
    let kinds: Vec<_> = calls
        .map(thread::spawn)
        .into_iter()
        .map(|call| call.join().ok().flatten().map(|error| error.kind))
        .collect();
    assert_eq!(kinds, [Some(ApiErrorKind::Network); 6]);
}

#[test]
fn error_kinds_have_their_spec_names() {
    use ApiErrorKind::{
        Auth, InvalidArgument, InvalidInput, Network, NotFound, RateLimited, Timeout, Upstream,
    };
    for (kind, name) in [
        (Network, "network"),
        (Timeout, "timeout"),
        (NotFound, "not_found"),
        (RateLimited, "rate_limited"),
        (Auth, "auth"),
        (Upstream, "upstream"),
        (InvalidArgument, "invalid_argument"),
        (InvalidInput, "invalid_input"),
    ] {
        assert_eq!(kind.as_str(), name);
    }
}

#[test]
fn a_404_without_an_erro_object_is_a_series_not_found() -> TestResult {
    let (address, _lines) = fake("HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\n\r\n")?;
    let error = bcb_sgs::get_series_with(433, "2024-01-01", "2024-01-01", at(address))
        .err()
        .ok_or("series")?;
    assert_eq!(
        (error.kind, error.rule),
        (ApiErrorKind::NotFound, "bcbSgs.R7")
    );
    Ok(())
}
