# Copyright 2023-2026 Pietro Bondioli
"""Banco Central series: ten-year windows, the series code and the range order (bcbSgs.R1 to R3)."""

from collections.abc import Callable

import pytest

from brasil_interface_apis import bcb_sgs
from brasil_interface_apis.errors import ApiErrorKind, BrasilInterfaceApiError
from tests.support import Answer, Request, Serve


def windows(requests: list[Request]) -> list[str]:
    """Return the data range of each request, as `dataInicial&dataFinal`."""
    return [path.split("dataInicial=")[1] for _, path in requests]


def test_windows_are_requested_in_date_order_without_gaps(
    offline: Callable[[str], list[Request]],
) -> None:
    """A range of more than ten years is cut into windows that touch but do not overlap."""
    requests = offline("[]")
    bcb_sgs.get_series(433, "2010-01-01", "2025-06-30")
    assert windows(requests) == [
        "01/01/2010&dataFinal=31/12/2019",
        "01/01/2020&dataFinal=30/06/2025",
    ]


def test_a_range_that_ends_on_the_last_day_of_its_window_is_one_window(
    offline: Callable[[str], list[Request]],
) -> None:
    """A window that ends exactly on the end date is the last one, with no empty window after it."""
    requests = offline("[]")
    bcb_sgs.get_series(433, "2010-01-01", "2019-12-31")
    assert windows(requests) == ["01/01/2010&dataFinal=31/12/2019"]


def test_the_last_decade_ends_on_the_last_day_of_year_9999(
    offline: Callable[[str], list[Request]],
) -> None:
    """From 9989 the first window ends on 31/12/9998; the next ends on the last day of 9999."""
    requests = offline("[]")
    bcb_sgs.get_series(433, "9989-01-01", "9999-12-31")
    assert windows(requests) == [
        "01/01/9989&dataFinal=31/12/9998",
        "01/01/9999&dataFinal=31/12/9999",
    ]


@pytest.mark.parametrize("code", [1, 9007199254740991])
def test_a_series_code_from_one_to_the_largest_safe_integer_is_requested(
    code: int,
    offline: Callable[[str], list[Request]],
) -> None:
    """The series code range is 1 to 2^53 - 1, both included."""
    requests = offline("[]")
    bcb_sgs.get_series(code, "2024-01-01", "2024-01-01")
    assert f"/bcdata.sgs.{code}/dados?" in requests[0][1]


def test_a_series_code_above_the_largest_safe_integer_is_invalid_argument(
    offline: Callable[[str], list[Request]],
) -> None:
    """The code 2^53 is refused before any request, naming the code."""
    requests = offline("[]")
    with pytest.raises(BrasilInterfaceApiError) as caught:
        bcb_sgs.get_series(9007199254740992, "2024-01-01", "2024-01-01")
    assert (caught.value.kind, caught.value.field) == (ApiErrorKind.INVALID_ARGUMENT, "code")
    assert requests == []


def test_a_start_after_the_end_is_invalid_argument_naming_start_date(
    offline: Callable[[str], list[Request]],
) -> None:
    """A start after the end is refused before any request, and names startDate (C-ERR-3)."""
    requests = offline("[]")
    with pytest.raises(BrasilInterfaceApiError) as caught:
        bcb_sgs.get_series(433, "2024-01-02", "2024-01-01")
    error = caught.value
    assert (error.kind, error.function, error.field, error.rule) == (
        ApiErrorKind.INVALID_ARGUMENT,
        "bcbSgs.getSeries",
        "startDate",
        "bcbSgs.R2",
    )
    assert requests == []


def test_a_date_that_is_not_iso_is_invalid_input_with_rule_r2(
    offline: Callable[[str], list[Request]],
) -> None:
    """A date that is not YYYY-MM-DD is refused before any request, with rule bcbSgs.R2."""
    requests = offline("[]")
    with pytest.raises(BrasilInterfaceApiError) as caught:
        bcb_sgs.get_series(433, "01/01/2024", "2024-01-01")
    error = caught.value
    assert (error.kind, error.function, error.rule) == (
        ApiErrorKind.INVALID_INPUT,
        "bcbSgs.getSeries",
        "bcbSgs.R2",
    )
    assert requests == []


def test_a_404_without_an_erro_object_is_not_found_with_rule_r7(serve: Serve) -> None:
    """A 404 whose body has no `erro` object means the series is not found (bcbSgs.R7)."""
    base, _ = serve([Answer(404, "{}")])
    with pytest.raises(BrasilInterfaceApiError) as caught:
        bcb_sgs.get_series(433, "2024-01-01", "2024-01-01", base_url=base)
    error = caught.value
    assert (error.kind, error.rule) == (ApiErrorKind.NOT_FOUND, "bcbSgs.R7")
