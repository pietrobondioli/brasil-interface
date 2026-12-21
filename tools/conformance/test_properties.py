"""Named properties: they hold on good answers and report the first violation."""

import pytest

from tools.conformance.evalproc import JSON, Call, Response
from tools.conformance.properties import CHECKS, check


def responder(answers: dict[str, Response]) -> Call:
    """Return a call that answers by function name; any other function crashes."""

    def call(fn: str, _args: list[JSON], _opts: dict[str, JSON] | None) -> Response:
        return answers.get(fn, {"crash": f"no answer for {fn}"})

    return call


def test_generate_is_valid_holds_when_every_draw_is_valid() -> None:
    """A draw that is always valid passes generateIsValid."""
    call = responder({"cpf.generate": {"returns": "v"}, "cpf.isValid": {"returns": True}})
    assert check(call, "generateIsValid", "cpf.generate", [], {}) is None


def test_generate_is_valid_reports_a_generate_error() -> None:
    """A draw that does not return fails generateIsValid."""
    call = responder({"cpf.generate": {"crash": "boom"}})
    assert check(call, "generateIsValid", "cpf.generate", [], {}) == "generate gave {'crash': 'boom'}"


def test_generate_is_valid_reports_an_invalid_draw() -> None:
    """The first draw that isValid rejects fails generateIsValid."""
    call = responder({"cpf.generate": {"returns": "v"}, "cpf.isValid": {"returns": False}})
    assert check(call, "generateIsValid", "cpf.generate", [], {}) == "isValid('v') gave {'returns': False}"


def test_format_parse_round_trip_holds_for_an_identity_library() -> None:
    """A round trip holds when parse echoes and format is the identity; a crashing parse is skipped."""

    def call(fn: str, args: list[JSON], _opts: dict[str, JSON] | None) -> Response:
        if fn == "cpf.parse" and args == ["bad"]:
            return {"crash": "no"}
        if fn == "cpf.parse":
            return {"returns": args[0]}
        if fn == "cpf.format":
            return {"returns": args[0]}
        return {"returns": "g"}

    assert check(call, "formatParseRoundTrip", "cpf.parse", ["bad", "a"], {}) is None


def test_format_parse_round_trip_reports_a_changed_value() -> None:
    """A round trip that lands on another value is reported with both answers."""

    def call(fn: str, args: list[JSON], _opts: dict[str, JSON] | None) -> Response:
        if fn == "cpf.parse":
            return {"returns": args[0]}
        if fn == "cpf.format":
            return {"returns": "f"}
        return {"returns": "g"}

    reason = check(call, "formatParseRoundTrip", "cpf.parse", ["g"], {})
    assert reason == "parse(format(parse('g'))) gave {'returns': 'f'}, want {'returns': 'g'}"


def test_format_parse_round_trip_reports_a_failed_format() -> None:
    """A format that does not return is compared as the error response itself."""
    call = responder({"cpf.generate": {"returns": "g"}, "cpf.parse": {"returns": "g"}, "cpf.format": {"crash": "no"}})
    reason = check(call, "formatParseRoundTrip", "cpf.parse", ["g"], {})
    assert reason == "parse(format(parse('g'))) gave {'crash': 'no'}, want {'returns': 'g'}"


def test_valid_iff_valid_formatted_holds_when_both_agree() -> None:
    """Both forms get the same answer."""
    call = responder({"cpf.format": {"returns": "F"}, "cpf.isValid": {"returns": True}})
    assert check(call, "validIffValidFormatted", "cpf.format", ["g"], {}) is None


def test_valid_iff_valid_formatted_reports_a_disagreement() -> None:
    """A value whose formatted form is judged differently fails validIffValidFormatted."""

    def call(fn: str, args: list[JSON], _opts: dict[str, JSON] | None) -> Response:
        if fn == "cpf.format":
            return {"returns": "F"}
        return {"returns": args == ["g"]}

    assert check(call, "validIffValidFormatted", "cpf.format", ["g"], {}) == "isValid differs for 'g' and 'F'"


def test_normalisation_idempotent_reports_a_second_parse_that_changes() -> None:
    """A second parse that changes the first result fails normalisationIdempotent."""

    def call(_fn: str, args: list[JSON], _opts: dict[str, JSON] | None) -> Response:
        if args == ["g"]:
            return {"returns": "p"}
        if args == ["p"]:
            return {"returns": "q"}
        return {"crash": "no"}

    assert check(call, "normalisationIdempotent", "cpf.parse", ["g", "x"], {}) == "parse not idempotent on 'g'"
    echo = responder({"cpf.generate": {"returns": "p"}, "cpf.parse": {"returns": "p"}})
    assert check(echo, "normalisationIdempotent", "cpf.parse", [], {}) is None


@pytest.mark.parametrize("name", sorted(CHECKS))
def test_a_property_with_nothing_to_check_fails(name: str) -> None:
    """A library whose parse, format and isValid give no value, or whose generate fails, proves nothing."""
    broken = responder({"cpf.generate": {"returns": "g"}})
    assert check(broken, name, "cpf.parse", ["x"], {}) == f"{name}: nothing to check in 101 inputs"
    assert check(responder({}), name, "cpf.parse", [], {}) == f"{name}: nothing to check in 100 inputs"


def test_strict_implies_permissive_reports_a_strict_only_value() -> None:
    """A value valid in strict but not permissive is reported."""

    def call(_fn: str, _args: list[JSON], opts: dict[str, JSON] | None) -> Response:
        return {"returns": (opts or {}).get("mode") == "strict"}

    assert check(call, "strictImpliesPermissive", "cpf.isValid", ["g"], {}) == "'g' valid in strict but not permissive"
    assert (
        check(responder({"cpf.isValid": {"returns": True}}), "strictImpliesPermissive", "cpf.isValid", ["g"], {})
        is None
    )


def test_all_same_rejected_reports_the_first_accepted_run() -> None:
    """The first accepted run of one repeated digit is reported; none accepted passes."""
    assert (
        check(responder({"cpf.isValid": {"returns": True}}), "allSameRejected", "cpf.isValid", [], {}) == "0 accepted"
    )
    assert check(responder({"cpf.isValid": {"returns": False}}), "allSameRejected", "cpf.isValid", [], {}) is None


def test_an_unknown_property_is_reported() -> None:
    """A property name that is not in the table is reported, not ignored."""
    assert (
        check(responder({"cpf.generate": {"returns": "v"}}), "nope", "cpf.isValid", [], {}) == "unknown property nope"
    )
