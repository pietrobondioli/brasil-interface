# Copyright 2023-2026 Pietro Bondioli
"""Every network case through respond(), judged as tools/conformance/run.py judges it.

The cases run against tools/replay/server.py, a local script. No live service is reached.
Retry waits are real, so the cases run side by side.
"""

import http.client
import importlib.util
import json
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import ModuleType
from typing import Any, Final, cast

import pytest

from brasil_interface_apis._eval import respond

DOMAINS: tuple[str, ...] = ("bcbSgs", "brasilApi", "cep", "ibge")
RETRY_SLACK: Final = 2  # seconds a retryAfter may differ from the spec's value


def repo_root() -> Path:
    """Return the nearest ancestor of this file that has spec/cases."""
    for parent in Path(__file__).resolve().parents:
        if (parent / "spec" / "cases").is_dir():
            return parent
    msg = "spec/cases not found above the test file"
    raise FileNotFoundError(msg)


ROOT = repo_root()
CASES: list[dict[str, Any]] = [
    case
    for path in [
        *(ROOT / "spec" / "cases" / f"{d}.json" for d in DOMAINS),
        *(ROOT / "tools" / "replay" / "cases" / f"{d}.json" for d in DOMAINS),
    ]
    for case in json.loads(path.read_text())["cases"]
]


def load_replay_server() -> ModuleType:
    """Load tools/replay/server.py by path. It is stdlib only, so it runs in this process."""
    path = ROOT / "tools" / "replay" / "server.py"
    spec = importlib.util.spec_from_file_location("replay_server", path)
    if spec is None or spec.loader is None:
        msg = f"cannot load {path}"
        raise ImportError(msg)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def replay() -> Iterator[str]:
    """Serve the replays on a free local port until the module's tests end."""
    server = load_replay_server().start()
    yield server.url
    server.shutdown()
    server.server_close()


def check(base: str, key: str) -> str:
    """Return what the replay server says it missed for one case."""
    connection = http.client.HTTPConnection(base.removeprefix("http://"))
    try:
        connection.request("GET", f"/_check/{key}")
        return connection.getresponse().read().decode()
    finally:
        connection.close()


def run(case: dict[str, Any], base: str) -> tuple[dict[str, object], str]:
    """Run one case against the replay server, and read what the server says it missed."""
    key = f"{case['id']}/{case['fn'].split('.')[0]}/{case['fixture']}"
    given = case.get("options", {})
    if case["fixture"] == "sem-requisicao" and "baseUrl" in given:
        options = given  # its own URL is the point: no request may reach the replay server
    else:
        own = str(given.get("baseUrl"))
        options = {**given, "baseUrl": f"{base}/{key}{'/' if own.endswith('/') else ''}"}
    line = json.dumps({"fn": case["fn"], "args": case["args"], "options": options})
    return respond(line.encode()), check(base, key)


@pytest.fixture(scope="module")
def results(replay: str) -> list[tuple[dict[str, object], str]]:
    """Every case, run side by side, in the order of CASES."""
    with ThreadPoolExecutor(max_workers=16) as pool:
        futures = [pool.submit(run, case, replay) for case in CASES]
        return [f.result() for f in futures]


def test_finds_the_cases() -> None:
    """An empty case list would pass every case vacuously."""
    assert CASES


@pytest.mark.parametrize("index", range(len(CASES)), ids=[c["id"] for c in CASES])
def test_case(index: int, results: list[tuple[dict[str, object], str]]) -> None:
    """One case: the reply, the tolerance on retryAfter, and no recorded request left unmet."""
    expect = CASES[index]["expect"]
    got, unmet = results[index]
    if "error" not in expect:
        assert got == {"returns": expect["returns"]}
    else:
        assert "error" in got, got
        error = dict(cast("dict[str, Any]", got["error"]))
        wait = error.pop("retryAfter", None)
        message, field = error.pop("message"), error.pop("field")
        assert isinstance(error.pop("rule"), str), got
        want = {"kind": expect["error"]["kind"], "function": CASES[index]["fn"]}
        assert error == want, got
        assert message, got
        assert field is not None or error["kind"] != "invalid_argument", got
        want = expect["error"].get("retryAfter")
        if isinstance(want, int):
            assert wait is not None
            assert abs(wait - want) <= RETRY_SLACK, got
        elif "retryAfter" in expect["error"]:
            assert wait == want, got
        # A case that does not name retryAfter does not judge it, as tools/conformance/run.py does.
    assert unmet == ""


def test_a_sem_requisicao_case_keeps_its_own_base_url(replay: str) -> None:
    """A sem-requisicao case keeps its own baseUrl, so it reaches no replay server."""
    case: dict[str, Any] = {
        "id": "own-url",
        "fn": "ibge.listStates",
        "fixture": "sem-requisicao",
        "args": [],
        "options": {"baseUrl": "https:host"},
    }
    got, unmet = run(case, replay)
    error = cast("dict[str, Any]", got["error"])
    assert (error["kind"], error["field"]) == ("invalid_argument", "baseUrl"), got
    assert unmet == ""
