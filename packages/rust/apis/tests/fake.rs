//! The client against raw replies from a local socket: what the replay fixtures cannot show
//! (refused connections, truncated bodies, the public host). The other cases, retries included,
//! run in the conformance crate.

use std::error::Error;
use std::io::{BufRead, BufReader, Write};
use std::net::{SocketAddr, TcpListener};
use std::process::Command;
use std::sync::mpsc;
use std::thread;
use std::time::{Duration, Instant};

use brasil_interface_apis::cep::{GetAddressInfoOptions, Provider};
use brasil_interface_apis::{
    ApiError, ApiErrorKind, ClientOptions, bcb_focus, bcb_ptax, bcb_sgs, brasil_api, cep, ibge,
};

type TestResult = Result<(), Box<dyn Error>>;

/// Answers every connection with `reply`, then closes it. The receiver gets each request line.
fn fake(
    reply: impl AsRef<[u8]> + Send + 'static,
) -> std::io::Result<(SocketAddr, mpsc::Receiver<String>)> {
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
            let _ = sender.send(line);
            let _ = stream.write_all(reply.as_ref());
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
fn a_body_over_10_mib_is_upstream_and_is_not_asked_again() -> TestResult {
    const MIB10: usize = 10 * 1024 * 1024;
    let mut reply =
        format!("HTTP/1.1 200 OK\r\nContent-Length: {}\r\n\r\n", MIB10 + 1).into_bytes();
    reply.extend(std::iter::repeat_n(b' ', MIB10 + 1));
    let (address, lines) = fake(reply)?;
    let error = ibge::list_states_with(at(address)).err().ok_or("states")?;
    assert_eq!(error.kind, ApiErrorKind::Upstream);
    assert_eq!(lines.try_iter().count(), 1);
    Ok(())
}

#[test]
fn a_body_that_is_not_utf_8_is_upstream_and_is_not_asked_again() -> TestResult {
    let (address, lines) = fake(&b"HTTP/1.1 200 OK\r\nContent-Length: 5\r\n\r\n[\"\xff\"]"[..])?;
    let error = ibge::list_states_with(at(address)).err().ok_or("states")?;
    assert_eq!(error.kind, ApiErrorKind::Upstream);
    assert_eq!(lines.try_iter().count(), 1);
    Ok(())
}

#[test]
fn a_connection_closed_with_no_reply_gets_our_two_retries_and_no_more() -> TestResult {
    // The HTTP library must not resend the GET on its own (DEC-347): one request per attempt.
    let (address, lines) = fake(b"")?;
    let error = ibge::list_states_with(at(address)).err().ok_or("states")?;
    assert_eq!(error.kind, ApiErrorKind::Network);
    assert_eq!(lines.try_iter().count(), 3);
    Ok(())
}

#[test]
fn a_base_url_character_the_uri_parser_refuses_is_sent_percent_encoded() -> TestResult {
    let (address, lines) = fake("HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\n[]")?;
    let options = ClientOptions {
        base_url: Some(format!("http://{address}/a{{b}}")),
        ..ClientOptions::default()
    };
    assert!(ibge::list_states_with(options).is_ok());
    let line = lines
        .recv_timeout(Duration::from_secs(5))
        .map_err(|_| "no request")?;
    assert!(
        line.starts_with("GET /a%7Bb%7D/api/v1/localidades/estados "),
        "{line}"
    );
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
        brasil_api::cnpj_with("00000000000191", zero()).err(),
        brasil_api::banks_with(zero()).err(),
        brasil_api::ddd_with("11", zero()).err(),
        brasil_api::holidays_with(2026, zero()).err(),
        brasil_api::fipe_with(zero()).err(),
        brasil_api::isbn_with("9788535902778", zero()).err(),
        brasil_api::ncm_with("84713012", zero()).err(),
        brasil_api::pix_participants_with(zero()).err(),
        brasil_api::registro_br_availability_with("exemplo.com.br", zero()).err(),
        brasil_api::rates_with(zero()).err(),
        brasil_api::cptec_with(244, zero()).err(),
        cep::get_address_info_with("01001000", zero()).err(),
        cep::get_info_by_address_with("SP", "São Paulo", "Paulista", zero()).err(),
    ] {
        let kind = error.map(|e| e.kind);
        assert_eq!(kind, Some(ApiErrorKind::InvalidArgument));
    }
}

#[test]
fn a_malformed_argument_is_refused_before_any_request() -> TestResult {
    let error = brasil_api::ncm("123").err().ok_or("ncm")?;
    assert_eq!(
        (error.kind, error.field),
        (ApiErrorKind::InvalidArgument, Some("code"))
    );
    Ok(())
}

#[test]
fn a_city_id_outside_1_to_2_to_53_minus_1_is_refused_before_any_request() -> TestResult {
    const EMPTY: &str = "HTTP/1.1 200 OK\r\nConnection: close\r\n\r\n{}";
    for city_id in [0, -1, 9_007_199_254_740_992] {
        let (address, lines) = fake(EMPTY)?;
        let error = brasil_api::cptec_with(city_id, at(address))
            .err()
            .ok_or("cityId")?;
        assert_eq!(error.kind, ApiErrorKind::InvalidArgument);
        assert_eq!(error.field, Some("cityId"));
        assert!(lines.try_recv().is_err(), "{city_id} reached the network");
    }
    Ok(())
}

#[test]
fn a_reply_outside_the_shape_is_upstream() -> TestResult {
    const EMPTY: &str = "HTTP/1.1 200 OK\r\nConnection: close\r\n\r\n{}";
    let (address, _) = fake(EMPTY)?;
    let error = brasil_api::registro_br_availability_with("exemplo.com.br", at(address))
        .err()
        .ok_or("registro")?;
    assert_eq!(error.kind, ApiErrorKind::Upstream);
    let (address, _) = fake(EMPTY)?;
    let error = cep::get_address_info_with("01001000", at(address))
        .err()
        .ok_or("viacep")?;
    assert_eq!(error.kind, ApiErrorKind::Upstream);
    let (address, _) = fake(EMPTY)?;
    let brasil = cep_at(address, Provider::BrasilApi);
    let error = cep::get_address_info_with("01001000", brasil)
        .err()
        .ok_or("brasilApi cep")?;
    assert_eq!(error.kind, ApiErrorKind::Upstream);
    Ok(())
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

#[test]
fn a_cep_reply_that_is_not_json_or_has_a_bad_cep_is_upstream() -> TestResult {
    let (address, _) = fake("HTTP/1.1 200 OK\r\nConnection: close\r\n\r\nnot json")?;
    let error = cep::get_address_info_with("01001000", at(address))
        .err()
        .ok_or("text")?;
    assert_eq!(error.kind, ApiErrorKind::Upstream);
    let body = r#"{"cep": "1234", "state": "SP", "city": "a", "neighborhood": "", "street": ""}"#;
    let reply = format!("HTTP/1.1 200 OK\r\nConnection: close\r\n\r\n{body}");
    let (address, _) = fake(Box::leak(reply.into_boxed_str()))?;
    let brasil = cep_at(address, Provider::BrasilApi);
    let error = cep::get_address_info_with("01001000", brasil)
        .err()
        .ok_or("bad cep")?;
    assert_eq!(error.kind, ApiErrorKind::Upstream);
    Ok(())
}

#[test]
fn a_viacep_404_is_not_found_and_a_cep_of_the_wrong_length_never_asks() -> TestResult {
    let (address, _) = fake("HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\n\r\n")?;
    let error = cep::get_address_info_with("01001000", at(address))
        .err()
        .ok_or("viacep")?;
    assert_eq!(error.kind, ApiErrorKind::NotFound);
    let error = cep::get_address_info("1310100").err().ok_or("short")?;
    assert_eq!(error.kind, ApiErrorKind::InvalidInput);
    Ok(())
}

#[test]
fn a_viacep_reply_of_the_wrong_shape_or_a_bad_base_url_fails_a_call_with_provider_options()
-> TestResult {
    let (address, _) = fake("HTTP/1.1 200 OK\r\nConnection: close\r\n\r\n{}")?;
    let error = cep::get_address_info_with("01001000", cep_at(address, Provider::ViaCep))
        .err()
        .ok_or("shape")?;
    assert_eq!(error.kind, ApiErrorKind::Upstream);
    let options = GetAddressInfoOptions {
        base_url: Some("ftp://127.0.0.1:9".to_owned()),
        ..GetAddressInfoOptions::default()
    };
    let error = cep::get_address_info_with("01001000", options)
        .err()
        .ok_or("base url")?;
    assert_eq!(error.kind, ApiErrorKind::InvalidArgument);
    Ok(())
}

#[test]
fn a_cep_search_or_brasil_api_reply_that_is_not_json_is_upstream() -> TestResult {
    let (address, _) = fake("HTTP/1.1 200 OK\r\nConnection: close\r\n\r\nnot json")?;
    let error = cep::get_address_info_with("01001000", cep_at(address, Provider::BrasilApi))
        .err()
        .ok_or("brasil api")?;
    assert_eq!(error.kind, ApiErrorKind::Upstream);
    let (address, _) = fake("HTTP/1.1 200 OK\r\nConnection: close\r\n\r\nnot json")?;
    let error = cep::get_info_by_address_with("SP", "São Paulo", "Paulista", at(address))
        .err()
        .ok_or("search")?;
    assert_eq!(error.kind, ApiErrorKind::Upstream);
    Ok(())
}

/// The options that send a CEP call to `address`, for one provider.
fn cep_at(address: SocketAddr, provider: Provider) -> GetAddressInfoOptions {
    GetAddressInfoOptions {
        provider,
        base_url: Some(format!("http://{address}")),
        ..GetAddressInfoOptions::default()
    }
}

#[test]
fn a_400_that_refuses_the_value_is_invalid_input_with_its_field_and_rule() -> TestResult {
    let (address, _) = fake("HTTP/1.1 400 Bad Request\r\nContent-Length: 0\r\n\r\n")?;
    let error = brasil_api::ddd_with("00", at(address)).err().ok_or("ddd")?;
    assert_eq!(error.kind, ApiErrorKind::InvalidInput);
    assert_eq!((error.field, error.rule), (Some("ddd"), "brasilApi.R6"));
    Ok(())
}

#[test]
fn a_404_is_none_for_a_ddd_and_not_found_for_a_list() -> TestResult {
    let (address, _) = fake("HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\n\r\n")?;
    assert!(brasil_api::ddd_with("11", at(address))?.is_none());
    let error = brasil_api::banks_with(at(address)).err().ok_or("banks")?;
    assert_eq!(error.kind, ApiErrorKind::NotFound);
    Ok(())
}

#[test]
fn a_404_is_none_for_a_brasil_api_cep_and_erro_is_none_for_viacep() -> TestResult {
    let (address, _) = fake("HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\n\r\n")?;
    let brasil = cep_at(address, Provider::BrasilApi);
    assert!(cep::get_address_info_with("01001000", brasil)?.is_none());
    let (address, _) = fake("HTTP/1.1 200 OK\r\nConnection: close\r\n\r\n{\"erro\": true}")?;
    assert!(cep::get_address_info_with("01001000", at(address))?.is_none());
    Ok(())
}

#[test]
fn a_429_is_rate_limited_with_its_wait() -> TestResult {
    let (address, _) =
        fake("HTTP/1.1 429 Too Many Requests\r\nRetry-After: 30\r\nContent-Length: 0\r\n\r\n")?;
    let error = brasil_api::banks_with(at(address)).err().ok_or("banks")?;
    assert_eq!(error.kind, ApiErrorKind::RateLimited);
    assert_eq!(error.retry_after, Some(Duration::from_secs(30)));
    Ok(())
}

#[test]
fn a_viacep_cep_that_is_not_8_digits_is_upstream() -> TestResult {
    let body = r#"{"cep": "1234", "uf": "SP", "localidade": "a", "bairro": "", "logradouro": ""}"#;
    let (address, _) = fake(Box::leak(
        format!("HTTP/1.1 200 OK\r\nConnection: close\r\n\r\n{body}").into_boxed_str(),
    ))?;
    let error = cep::get_address_info_with("01001000", at(address))
        .err()
        .ok_or("cep")?;
    assert_eq!(error.kind, ApiErrorKind::Upstream);
    Ok(())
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
            "CONNECT brasilapi.com.br:443 HTTP/1.1\r\n",
            "CONNECT olinda.bcb.gov.br:443 HTTP/1.1\r\n",
            "CONNECT servicodados.ibge.gov.br:443 HTTP/1.1\r\n",
            "CONNECT viacep.com.br:443 HTTP/1.1\r\n"
        ]
    );
    Ok(())
}

#[test]
#[ignore = "run by the_default_host_is_the_public_one, behind its proxy"]
fn calls_without_options() {
    // Without the proxy these would reach the live services.
    assert!(std::env::var_os("ALL_PROXY").is_some());
    let calls: [fn() -> Option<ApiError>; 24] = [
        || bcb_sgs::get_series(433, "2024-01-01", "2024-01-01").err(),
        || bcb_sgs::selic("2024-01-01", "2024-01-01").err(),
        || bcb_sgs::ipca("2024-01-01", "2024-01-01").err(),
        || bcb_sgs::cdi("2024-01-01", "2024-01-01").err(),
        || bcb_ptax::get_rate("USD", "2024-03-15").err(),
        || bcb_focus::get_expectations("IPCA").err(),
        || ibge::list_regions().err(),
        || ibge::list_states().err(),
        || ibge::list_municipalities("SP").err(),
        || ibge::get_municipality("3550308").err(),
        || ibge::get_cnae("4929902").err(),
        || brasil_api::cnpj("00000000000191").err(),
        || brasil_api::banks().err(),
        || brasil_api::ddd("11").err(),
        || brasil_api::holidays(2026).err(),
        || brasil_api::fipe().err(),
        || brasil_api::isbn("9788535902778").err(),
        || brasil_api::ncm("84713012").err(),
        || brasil_api::pix_participants().err(),
        || brasil_api::registro_br_availability("exemplo.com.br").err(),
        || brasil_api::rates().err(),
        || brasil_api::cptec(244).err(),
        || cep::get_address_info("01001000").err(),
        || cep::get_info_by_address("SP", "São Paulo", "Paulista").err(),
    ];
    let kinds: Vec<_> = calls
        .map(thread::spawn)
        .into_iter()
        .map(|call| call.join().ok().flatten().map(|error| error.kind))
        .collect();
    assert_eq!(kinds, [Some(ApiErrorKind::Network); 24]);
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

/// A reply that stops after its headers and some of its body, and keeps the connection open.
fn stalled(reply: &'static str) -> std::io::Result<SocketAddr> {
    let listener = TcpListener::bind("127.0.0.1:0")?;
    let address = listener.local_addr()?;
    thread::spawn(move || {
        for mut stream in listener.incoming().flatten() {
            let mut reader = BufReader::new(&stream);
            let mut line = String::new();
            let _ = reader.read_line(&mut line);
            let mut rest = String::new();
            while reader.read_line(&mut rest).is_ok_and(|n| n > 2) {
                rest.clear();
            }
            let _ = stream.write_all(reply.as_bytes());
            thread::sleep(Duration::from_secs(3));
        }
    });
    Ok(address)
}

#[test]
fn an_error_whose_body_stalls_is_decided_by_its_status_at_once() -> TestResult {
    let cases = [
        (
            "HTTP/1.1 500 Internal Server Error\r\nContent-Length: 100\r\n\r\nx",
            ApiErrorKind::Upstream,
        ),
        (
            "HTTP/1.1 429 Too Many Requests\r\nRetry-After: 7\r\nContent-Length: 100\r\n\r\nx",
            ApiErrorKind::RateLimited,
        ),
    ];
    for (reply, kind) in cases {
        let options = ClientOptions {
            timeout: Some(Duration::from_secs(1)),
            ..at(stalled(reply)?)
        };
        let started = Instant::now();
        let error = brasil_api::banks_with(options).err().ok_or("banks")?;
        assert_eq!(error.kind, kind, "{reply}");
        assert!(started.elapsed() < Duration::from_millis(900), "{reply}");
    }
    Ok(())
}

#[test]
fn a_chunked_body_without_its_last_chunk_is_a_network_error_after_two_retries() -> TestResult {
    let reply = "HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n5\r\n[\"a\"]\r\n";
    let (address, lines) = fake(reply)?;
    let error = ibge::list_states_with(at(address)).err().ok_or("states")?;
    assert_eq!(error.kind, ApiErrorKind::Network);
    assert_eq!(lines.try_iter().count(), 3);
    Ok(())
}

#[test]
fn a_body_that_starts_with_a_byte_order_mark_is_upstream_and_is_not_asked_again() -> TestResult {
    let (address, lines) =
        fake(&b"HTTP/1.1 200 OK\r\nContent-Length: 5\r\n\r\n\xEF\xBB\xBF[]"[..])?;
    let error = ibge::list_states_with(at(address)).err().ok_or("states")?;
    assert_eq!(error.kind, ApiErrorKind::Upstream);
    assert_eq!(lines.try_iter().count(), 1);
    Ok(())
}

#[test]
fn two_retry_after_headers_give_no_wait() -> TestResult {
    let reply = "HTTP/1.1 429 Too Many Requests\r\nRetry-After: 30\r\nRetry-After: 40\r\n\
                 Content-Length: 0\r\n\r\n";
    let (address, _) = fake(reply)?;
    let error = brasil_api::banks_with(at(address)).err().ok_or("banks")?;
    assert_eq!(error.kind, ApiErrorKind::RateLimited);
    assert_eq!(error.retry_after, None);
    Ok(())
}

#[test]
fn a_base_url_the_spec_refuses_is_invalid_argument_before_any_request() -> TestResult {
    const EMPTY: &str = "HTTP/1.1 200 OK\r\nConnection: close\r\n\r\n{}";
    let (address, lines) = fake(EMPTY)?;
    let port = address.port();
    for url in [
        format!("http://user:secret@{address}"),
        format!("http://@{address}"),
        format!("http://{address}\\@127.0.0.2:1"),
        format!("http://{address}/a\\b"),
        format!("http://{address}/a/../b"),
        format!("http://{address}/./b"),
        format!("http://{address}/%2e%2E/b"),
        "http://127.0.0.1:".to_owned(),
        format!("http://127.0.0.1:0{port}"),
        "http://127.0.0.1:65536".to_owned(),
        "http://127.0.0.1:123456".to_owned(),
        format!("http://a%41.example:{port}"),
        format!("http://[fe80::1%25eth0]:{port}"),
    ] {
        let options = ClientOptions {
            base_url: Some(url.clone()),
            ..ClientOptions::default()
        };
        let error = brasil_api::banks_with(options).err().ok_or("banks")?;
        assert_eq!(error.kind, ApiErrorKind::InvalidArgument, "{url}");
        assert!(!error.to_string().contains("secret"), "{url}");
        assert!(lines.try_recv().is_err(), "{url} reached the network");
    }
    Ok(())
}

#[test]
fn a_value_over_256_code_points_is_refused_before_the_trim_and_any_request() -> TestResult {
    const EMPTY: &str = "HTTP/1.1 200 OK\r\nConnection: close\r\n\r\n{}";
    let (address, lines) = fake(EMPTY)?;
    // 257 code points: the trim would leave a valid code, but the count comes first (C-NORM-8).
    let code = format!("{}3550308", " ".repeat(250));
    let error = ibge::get_municipality_with(&code, at(address))
        .err()
        .ok_or("code")?;
    assert_eq!(
        (error.kind, error.rule),
        (ApiErrorKind::InvalidArgument, "C-NORM-8")
    );
    let currency = format!("{}USD", " ".repeat(254));
    let error = bcb_ptax::get_rate_with(&currency, "2024-03-15", at(address))
        .err()
        .ok_or("currency")?;
    assert_eq!(
        (error.kind, error.rule),
        (ApiErrorKind::InvalidArgument, "C-NORM-8")
    );
    let indicator = format!("{}IPCA", " ".repeat(254));
    let error = bcb_focus::get_expectations_with(&indicator, at(address))
        .err()
        .ok_or("indicator")?;
    assert_eq!(
        (error.kind, error.rule),
        (ApiErrorKind::InvalidArgument, "C-NORM-8")
    );
    let city = "x".repeat(257);
    let error = cep::get_info_by_address_with("SP", &city, "Paulista", at(address))
        .err()
        .ok_or("city")?;
    assert_eq!(
        (error.kind, error.rule),
        (ApiErrorKind::InvalidInput, "C-NORM-8")
    );
    assert!(
        lines.try_recv().is_err(),
        "a value over the cap reached the network"
    );
    Ok(())
}
