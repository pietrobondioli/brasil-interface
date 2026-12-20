//! IBGE client against the recorded fixtures. A Python replay server serves them on localhost (`tools/replay/`).
//! Nothing here calls the network.

use std::io::{BufRead, BufReader};
use std::path::PathBuf;
use std::process::{Child, Command, Stdio};
use std::time::Duration;

use brasil_interface_apis::ibge::Client;
use brasil_interface_apis::{ApiError, ErrorKind};

struct Replay {
    child: Child,
    base_url: String,
}

impl Replay {
    fn start() -> Result<Self, String> {
        let root = std::env::var_os("BRASIL_REPO_ROOT").map_or_else(
            || PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../.."),
            PathBuf::from,
        );
        let mut child = Command::new("python3")
            .arg("-I")
            .arg(root.join("tools/replay/server.py"))
            .arg("--fixtures")
            .arg(root.join("spec-draft/apis/ibge/fixtures"))
            .stdout(Stdio::piped())
            .spawn()
            .map_err(|error| format!("python3 must be on PATH for the replay server: {error}"))?;
        let mut line = String::new();
        let stdout = child.stdout.as_mut().ok_or("piped stdout")?;
        BufReader::new(stdout)
            .read_line(&mut line)
            .map_err(|error| format!("replay server output: {error}"))?;
        let port = line
            .trim()
            .strip_prefix("LISTENING ")
            .ok_or("replay server did not report its port")?;
        Ok(Self {
            child,
            base_url: format!("http://127.0.0.1:{port}/api/v1/localidades"),
        })
    }

    fn client(&self) -> Client {
        Client {
            base_url: self.base_url.clone(),
            ..Client::default()
        }
    }
}

impl Drop for Replay {
    fn drop(&mut self) {
        let _ = self.child.kill();
        let _ = self.child.wait();
    }
}

#[test]
fn list_states_returns_the_27_states() {
    let replay = Replay::start().expect("replay server");
    let states = replay.client().list_states().expect("listStates");
    assert_eq!(states.len(), 27);
    let sp = states.iter().find(|state| state.code == "SP").expect("SP");
    assert_eq!((sp.id, sp.name.as_str()), (35, "São Paulo"));
    assert_eq!(sp.region.code, "SE");
    assert_eq!(sp.region.name, "Sudeste");
}

#[test]
fn list_regions_returns_the_5_regions() {
    let replay = Replay::start().expect("replay server");
    let regions = replay.client().list_regions().expect("listRegions");
    let codes: Vec<&str> = regions.iter().map(|region| region.code.as_str()).collect();
    assert_eq!(codes, ["N", "NE", "SE", "S", "CO"]);
}

#[test]
fn list_municipalities_takes_a_case_insensitive_uf() {
    let replay = Replay::start().expect("replay server");
    let municipalities = replay
        .client()
        .list_municipalities(" rr ")
        .expect("listMunicipalities");
    assert_eq!(municipalities.len(), 15);
    assert!(
        municipalities
            .iter()
            .all(|municipality| municipality.uf == "RR")
    );
    assert_eq!(municipalities[0].name, "Amajari");
    assert_eq!(municipalities[0].id.len(), 7);
}

#[test]
fn get_municipality_returns_a_known_code() {
    let replay = Replay::start().expect("replay server");
    let municipality = replay
        .client()
        .get_municipality("3550308")
        .expect("getMunicipality")
        .expect("São Paulo");
    assert_eq!(municipality.id, "3550308");
    assert_eq!(municipality.name, "São Paulo");
    assert_eq!(municipality.uf, "SP");
}

#[test]
fn get_municipality_maps_an_unknown_code_to_none() {
    let replay = Replay::start().expect("replay server");
    assert_eq!(
        replay
            .client()
            .get_municipality("9999999")
            .expect("getMunicipality"),
        None
    );
}

#[test]
fn get_municipality_404_is_not_found() {
    let replay = Replay::start().expect("replay server");
    let error = replay.client().get_municipality("1100015").unwrap_err();
    assert_eq!(error.kind, ErrorKind::NotFound);
    assert_eq!(error.function, "ibge.getMunicipality");
}

#[test]
fn server_error_is_upstream() {
    let replay = Replay::start().expect("replay server");
    let error = replay.client().list_municipalities("MG").unwrap_err();
    assert_eq!(error.kind, ErrorKind::Upstream);
    assert_eq!(error.function, "ibge.listMunicipalities");
}

#[test]
fn service_unavailable_is_upstream_after_retries() {
    let replay = Replay::start().expect("replay server");
    let error = replay.client().list_municipalities("AM").unwrap_err();
    assert_eq!(error.kind, ErrorKind::Upstream);
}

#[test]
fn too_many_requests_is_rate_limited_with_retry_after() {
    let replay = Replay::start().expect("replay server");
    let error: ApiError = replay.client().list_municipalities("PA").unwrap_err();
    assert_eq!(error.kind, ErrorKind::RateLimited);
    assert_eq!(error.retry_after, Some(Duration::from_secs(7)));
}
