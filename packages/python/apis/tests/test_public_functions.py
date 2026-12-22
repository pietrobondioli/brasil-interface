# Copyright 2023-2026 Pietro Bondioli
"""The public functions: defaults and options reach the request. No connection is made."""

from collections.abc import Callable
from typing import Final

import pytest

from brasil_interface_apis import bcb_sgs, ibge
from brasil_interface_apis.http import VERSION
from tests.support import Request

BCB_ROOT: Final = "https://api.bcb.gov.br"
IBGE_ROOT: Final = "https://servicodados.ibge.gov.br"
CALLS: Final = [
    pytest.param(bcb_sgs.get_series, (433, "2024-01-01", "2024-01-01"), BCB_ROOT, id="get_series"),
    pytest.param(ibge.list_states, (), IBGE_ROOT, id="list_states"),
    pytest.param(ibge.list_regions, (), IBGE_ROOT, id="list_regions"),
    pytest.param(ibge.list_municipalities, ("SP",), IBGE_ROOT, id="list_municipalities"),
    pytest.param(ibge.get_municipality, ("3550308",), IBGE_ROOT, id="get_municipality"),
    pytest.param(ibge.get_cnae, ("4929902",), IBGE_ROOT, id="get_cnae"),
]


@pytest.mark.parametrize(("call", "args", "root"), CALLS)
def test_the_defaults_reach_the_request(
    call: Callable[..., object],
    args: tuple[object, ...],
    root: str,
    offline: Callable[[str], list[Request]],
) -> None:
    """Without options a call uses its service, a 10 s timeout and the default User-Agent."""
    requests = offline("[]")
    call(*args)
    assert len(requests) == 1
    client = requests[0][0]
    assert (client.base_url, client.timeout, client.user_agent) == (
        root,
        10.0,
        f"brasil-interface/{VERSION}",
    )


@pytest.mark.parametrize(("call", "args", "root"), CALLS)
def test_the_given_options_reach_the_request(
    call: Callable[..., object],
    args: tuple[object, ...],
    root: str,
    offline: Callable[[str], list[Request]],
) -> None:
    """Given options replace the defaults; a trailing slash of the base URL is dropped."""
    requests = offline("[]")
    call(*args, base_url="http://127.0.0.1:9/root/", timeout=3, user_agent="tool/1.2")
    client = requests[0][0]
    assert root not in client.base_url
    assert (client.base_url, client.timeout, client.user_agent) == (
        "http://127.0.0.1:9/root",
        3.0,
        "tool/1.2",
    )
