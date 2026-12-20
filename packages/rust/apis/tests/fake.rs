//! The client against raw HTTP replies from a local socket: the failures the replay fixtures
//! cannot show (timeouts, refused connections, bad status codes, truncated or wrong bodies).

use std::io::{Read, Write};
use std::net::TcpListener;
use std::thread;
use std::time::Duration;

use brasil_interface_apis::ibge::Client;
use brasil_interface_apis::{ApiError, ErrorKind};

/// Answers every connection with `reply`, then closes it. Returns the base URL.
fn fake(reply: &str) -> Result<String, std::io::Error> {
    let listener = TcpListener::bind("127.0.0.1:0")?;
    let addr = listener.local_addr()?;
    let reply = reply.to_owned();
    thread::spawn(move || {
        for mut stream in listener.incoming().flatten() {
            let mut request = [0u8; 2048];
            let _ = stream.read(&mut request);
            let _ = stream.write_all(reply.as_bytes());
        }
    });
    Ok(format!("http://{addr}/api/v1/localidades"))
}

fn client(base_url: String) -> Client {
    Client {
        base_url,
        timeout: Duration::from_millis(300),
        ..Client::default()
    }
}

fn states_error(reply: &str) -> Result<ApiError, Box<dyn std::error::Error>> {
    client(fake(reply)?)
        .list_states()
        .err()
        .ok_or_else(|| "list_states succeeded".into())
}

#[test]
fn a_bad_status_is_upstream_and_not_retried() -> Result<(), Box<dyn std::error::Error>> {
    let error = states_error("HTTP/1.1 500 Internal Server Error\r\nContent-Length: 0\r\n\r\n")?;
    assert_eq!(
        (error.kind, error.message.as_str()),
        (ErrorKind::Upstream, "HTTP 500")
    );
    Ok(())
}

#[test]
fn unauthorised_and_forbidden_are_auth() -> Result<(), Box<dyn std::error::Error>> {
    for status in ["401 Unauthorized", "403 Forbidden"] {
        let reply = format!("HTTP/1.1 {status}\r\nContent-Length: 0\r\n\r\n");
        let error = states_error(&reply)?;
        assert_eq!(error.kind, ErrorKind::Auth, "{status}");
    }
    Ok(())
}

#[test]
fn rate_limit_without_a_usable_retry_after_has_none() -> Result<(), Box<dyn std::error::Error>> {
    let error = states_error(
        "HTTP/1.1 429 Too Many Requests\r\nRetry-After: soon\r\nContent-Length: 0\r\n\r\n",
    )?;
    assert_eq!(
        (error.kind, error.retry_after),
        (ErrorKind::RateLimited, None)
    );
    let error = states_error("HTTP/1.1 429 Too Many Requests\r\nContent-Length: 0\r\n\r\n")?;
    assert_eq!(error.retry_after, None);
    Ok(())
}

#[test]
fn a_body_of_the_wrong_shape_is_upstream() -> Result<(), Box<dyn std::error::Error>> {
    let body = "{}";
    let error = states_error(&format!(
        "HTTP/1.1 200 OK\r\nContent-Length: {}\r\n\r\n{body}",
        body.len()
    ))?;
    assert_eq!(error.kind, ErrorKind::Upstream);
    assert!(
        error.message.starts_with("body does not match"),
        "{}",
        error.message
    );
    Ok(())
}

#[test]
fn a_municipality_reply_of_the_wrong_shape_is_upstream() -> Result<(), Box<dyn std::error::Error>> {
    for body in ["\"x\"", "[{}]", "{\"id\":\"x\"}"] {
        let reply = format!(
            "HTTP/1.1 200 OK\r\nContent-Length: {}\r\n\r\n{body}",
            body.len()
        );
        let client = client(fake(&reply)?);
        let error = client.get_municipality("3550308").unwrap_err();
        assert_eq!(error.kind, ErrorKind::Upstream, "{body}");
    }
    Ok(())
}

#[test]
fn a_truncated_body_is_a_network_error_after_retries() -> Result<(), Box<dyn std::error::Error>> {
    // Promises 100 bytes, sends 2, then closes.
    let error = states_error("HTTP/1.1 200 OK\r\nContent-Length: 100\r\n\r\n[]")?;
    assert_eq!(error.kind, ErrorKind::Network);
    Ok(())
}

#[test]
fn a_refused_connection_is_a_network_error() -> Result<(), Box<dyn std::error::Error>> {
    let port = TcpListener::bind("127.0.0.1:0")?.local_addr()?.port();
    let error = client(format!("http://127.0.0.1:{port}"))
        .list_regions()
        .unwrap_err();
    assert_eq!(error.kind, ErrorKind::Network);
    Ok(())
}

#[test]
fn a_silent_server_is_a_timeout() -> Result<(), Box<dyn std::error::Error>> {
    let listener = TcpListener::bind("127.0.0.1:0")?;
    let addr = listener.local_addr()?;
    thread::spawn(move || {
        for stream in listener.incoming().flatten() {
            thread::sleep(Duration::from_secs(2));
            drop(stream);
        }
    });
    let error = client(format!("http://{addr}")).list_regions().unwrap_err();
    assert_eq!(error.kind, ErrorKind::Timeout);
    Ok(())
}

#[test]
fn error_kinds_have_their_spec_names_and_errors_display_them() {
    let names: Vec<&str> = [
        ErrorKind::Network,
        ErrorKind::Timeout,
        ErrorKind::NotFound,
        ErrorKind::RateLimited,
        ErrorKind::Auth,
        ErrorKind::Upstream,
        ErrorKind::InvalidArgument,
    ]
    .into_iter()
    .map(ErrorKind::as_str)
    .collect();
    assert_eq!(
        names,
        [
            "network",
            "timeout",
            "not_found",
            "rate_limited",
            "auth",
            "upstream",
            "invalid_argument"
        ]
    );
    let error = ApiError {
        kind: ErrorKind::Auth,
        function: "ibge.listStates",
        message: "HTTP 401".to_owned(),
        field: None,
        retry_after: None,
    };
    assert_eq!(error.to_string(), "ibge.listStates (auth): HTTP 401");
}
