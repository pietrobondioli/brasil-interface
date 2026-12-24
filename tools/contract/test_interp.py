"""Interpreter branches on small contracts, plus the real contracts through `call`."""

import re
from collections.abc import Callable

import pytest

from tools.contract import interp
from tools.contract.interp import Obj


def contract(**over: object) -> Obj:
    """Return a contract with one check digit: the digit at 2 is the digit at 1, mod 10."""
    base: Obj = {
        "normalisation": {"alphabet": "digits", "length": [2], "separators": ""},
        "rules": [{"descriptor": descriptor()}],
        "functions": {},
        "data": {},
    }
    base.update(over)
    return base


def descriptor(**over: object) -> Obj:
    """Return a weighted-sum descriptor for the check digit at 2."""
    base: Obj = {
        "type": "weighted-sum",
        "target": 2,
        "inputs": [1],
        "charValue": "digit",
        "weights": [1],
        "modulus": 10,
        "value": "remainder",
    }
    base.update(over)
    return base


def loads(c: Obj) -> Callable[[str], Obj]:
    """Return a stand-in for interp.load that always gives `c`."""
    return lambda _domain: c


def test_contract_path_is_under_spec() -> None:
    """A domain resolves to its contract."""
    assert interp.contract_path("cpf") == interp.ROOT / "spec/domains/cpf/contract.json"


def test_error_carries_kind() -> None:
    """Error keeps its kind as the message and as an attribute."""
    e = interp.Error(kind="invalid_input")
    assert e.kind == "invalid_input"
    assert str(e) == "invalid_input"


def test_alphabet_named_and_explicit() -> None:
    """Named alphabets and explicit lists both give their characters."""
    assert interp.alphabet("digits") == "0123456789"
    assert interp.alphabet("alnum-upper") == "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    assert interp.alphabet(["a", "b"]) == "ab"


def test_trim_strips_unicode_white_space() -> None:
    """Trim removes Unicode White_Space at both ends and leaves inner spaces."""
    assert interp.trim("　 a b\t\n") == "a b"
    assert interp.trim("   ") == ""
    assert interp.trim("") == ""


def test_white_space_is_unicode_white_space() -> None:
    """The WHITE_SPACE set is exactly the 25 code points of Unicode White_Space."""
    expected = {0x09, 0x0A, 0x0B, 0x0C, 0x0D, 0x20, 0x85, 0xA0, 0x1680, *range(0x2000, 0x200B)}
    expected |= {0x2028, 0x2029, 0x202F, 0x205F, 0x3000}
    assert {ord(c) for c in interp.WHITE_SPACE} == expected


def test_normalise_rejects_non_strings_and_long_values() -> None:
    """A non-string or a value over CAP characters is invalid_input."""
    n: Obj = {"alphabet": "digits", "length": [1], "separators": ""}
    with pytest.raises(interp.Error) as bad_type:
        interp.normalise(n, 5)
    assert bad_type.value.kind == "invalid_input"
    with pytest.raises(interp.Error):
        interp.normalise(n, "1" * (interp.CAP + 1))


def test_normalise_separators_and_upper_case() -> None:
    """Separators go first, then lower case becomes upper case."""
    n: Obj = {"alphabet": "alnum-upper", "length": [3], "separators": ".", "case": "upper"}
    assert interp.normalise(n, "a.b1") == "AB1"


def test_normalise_separators_only_where_the_mask_prints_them() -> None:
    """DEC-292: the mask's separators go only in the mask's places; a value of another shape keeps them and fails."""
    n: Obj = {"alphabet": "digits", "length": [4], "separators": [], "separatorsAt": "mask", "mask": "dd.dd"}
    assert interp.normalise(n, "12.34") == "1234"
    assert interp.normalise(n, "1234") == "1234"
    for bad in ["1.234", "12.3.", "12345"]:
        with pytest.raises(interp.Error, match="invalid_input"):
            interp.normalise(n, bad)


def test_normalise_rejects_bad_length_and_characters() -> None:
    """Wrong length or a character outside the alphabet is invalid_input."""
    n: Obj = {"alphabet": "digits", "length": [2], "separators": ""}
    for bad in ("1", "1a", "123"):
        with pytest.raises(interp.Error):
            interp.normalise(n, bad)


def test_normalise_position_alphabet() -> None:
    """A position alphabet checks the characters at its positions only."""
    n: Obj = {"alphabet": "alnum-upper", "length": [3], "separators": "", "positionAlphabet": {"1-1": "digits"}}
    assert interp.normalise(n, "1AB") == "1AB"
    with pytest.raises(interp.Error):
        interp.normalise(n, "A1B")


def test_normalise_pads_only_listed_lengths() -> None:
    """Padding applies to the listed lengths and nothing else."""
    n: Obj = {"alphabet": "digits", "length": [2, 4], "separators": "", "padding": {"from": [2], "to": 4}}
    assert interp.normalise(n, "12") == "0012"
    assert interp.normalise(n, "1234") == "1234"


def test_printed_separator_counts_only_at_its_places() -> None:
    """A complete value carries the printed separator at its places (DEC-122, DEC-244). Any other place is invalid."""
    n: Obj = {"alphabet": "digits", "length": [4], "separators": [" "], "printed": {"separator": ".", "after": [2]}}
    assert interp.normalise(n, "12.34") == "1234"
    assert interp.normalise(n, "1 2.34") == "1234"
    with pytest.raises(interp.Error):
        interp.normalise(n, "1.234")
    with pytest.raises(interp.Error):
        interp.normalise(n, "1234.")


def test_char_value_digit_and_letter() -> None:
    """A digit is its value; any other character is its code minus 48."""
    assert interp.char_value("7", "digit") == 7
    assert interp.char_value("A", "letter") == 17


def test_weights_list_and_cycles() -> None:
    """An explicit list is returned as is; a cycle repeats from the left or the right."""
    assert interp.weights({"weights": [5, 6]}, 2) == [5, 6]
    assert interp.weights({"weights": {"cycle": [1, 2, 3], "from": "left"}}, 4) == [1, 2, 3, 1]
    assert interp.weights({"weights": {"cycle": [1, 2, 3], "from": "right"}}, 4) == [1, 3, 2, 1]


def test_accepted_rejects_lean_only_descriptors() -> None:
    """A descriptor that is not weighted-sum raises NotInContractError."""
    with pytest.raises(interp.NotInContractError, match="only executable in Lean"):
        interp.accepted({"type": "custom", "lean": "X"}, "00", None)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("remainder", "3"),
        ("complement", "7"),
        ("times10-remainder", "0"),
        ("complement-mod", "7"),
    ],
)
def test_accepted_value_formulas(value: str, expected: str) -> None:
    """Each value formula gives its check digit for total 3 mod 10."""
    d = descriptor(value=value, weights=[3])
    assert interp.accepted(d, "13", None) == [expected]


def test_accepted_digit_sum_transform() -> None:
    """With digit-sum, each product is replaced by the sum of its digits."""
    d = descriptor(weights=[10], productTransform="digit-sum")
    assert interp.accepted(d, "91", None) == ["9"]


def test_accepted_map_and_map_when() -> None:
    """A map rewrites the value; mapWhen adds its map when the positions match."""
    assert interp.accepted(descriptor(map={"9": "N"}), "91", None) == ["N"]
    d = descriptor(mapWhen=[{"if": {"positions": [1], "in": ["9"]}, "map": {"9": "Y"}}])
    assert interp.accepted(d, "91", None) == ["Y"]
    assert interp.accepted(d, "11", None) == ["1"]


def test_accepted_mode_map_and_list_outputs() -> None:
    """A mode map picks by mode (strict when none is given); a list output is a list of choices."""
    d = descriptor(map={"9": {"strict": "S", "permissive": "P"}})
    assert interp.accepted(d, "91", "permissive") == ["P"]
    assert interp.accepted(d, "91", None) == ["S"]
    assert interp.accepted(descriptor(map={"9": ["A", "B"]}), "91", None) == ["A", "B"]


def test_descriptors_sorted_and_checked() -> None:
    """Descriptors come back sorted by target; a non-weighted-sum one raises."""
    c = contract(rules=[{"descriptor": descriptor(target=3)}, {"descriptor": descriptor(target=2)}, {"x": 1}])
    assert [d["target"] for d in interp.descriptors(c)] == [2, 3]
    with pytest.raises(interp.NotInContractError):
        interp.descriptors(contract(rules=[{"descriptor": {"type": "custom"}}]))


def test_check_options_fills_defaults_and_rejects_bad_values() -> None:
    """Options are checked against their spec, and defaults fill the missing ones."""
    fn: Obj = {
        "options": [
            {"name": "mode", "type": "enum<a,b>", "default": "a"},
            {"name": "flag", "type": "bool", "default": False},
        ]
    }
    assert interp.check_options(fn, {}) == {"mode": "a", "flag": False}
    assert interp.check_options(fn, {"mode": "b", "flag": True}) == {"mode": "b", "flag": True}
    for bad in ({"nope": 1}, {"mode": "c"}, {"flag": "yes"}):
        with pytest.raises(interp.Error) as e:
            interp.check_options(fn, bad)
        assert e.value.kind == "invalid_argument"


def test_require_valid_reasons() -> None:
    """Each shape fault is invalid_input and a wrong check digit is invalid_check_digit."""
    assert interp.require_valid(contract(), "11") == "11"
    assert interp.is_valid(contract(), "11") is True
    assert interp.is_valid(contract(), "12") is False
    with pytest.raises(interp.Error) as wrong_digit:
        interp.require_valid(contract(), "12")
    assert wrong_digit.value.kind == "invalid_check_digit"

    same = contract(normalisation={"alphabet": "digits", "length": [2], "separators": "", "rejectAllSame": True})
    with pytest.raises(interp.Error) as all_same:
        interp.require_valid(same, "11")
    assert all_same.value.kind == "invalid_input"

    constrained = contract(constraints=[{"positions": [1], "in": ["1"]}])
    with pytest.raises(interp.Error) as constraint:
        interp.require_valid(constrained, "22")
    assert constraint.value.kind == "invalid_input"


def test_pick_mask_named_single_and_missing() -> None:
    """A mask is chosen by name from a dict, or taken as the one string; a missing mask raises."""
    assert interp.pick_mask({"mask": {"default": "dd", "obf": "d*"}}, "12", "obf") == "d*"
    assert interp.pick_mask({"mask": "dd"}, "12") == "dd"
    with pytest.raises(interp.NotInContractError, match="no mask"):
        interp.pick_mask({"mask": {"default": "dd"}}, "12", "nope")
    with pytest.raises(interp.NotInContractError):
        interp.pick_mask({}, "12")


def test_pick_mask_position_class_follows_the_canonical_char() -> None:
    """A position-class selector picks `digit` or `letter` by the char at `position`; a bad position raises."""
    n = {"mask": {"position": 5, "digit": "ddd-dddd", "letter": "ddddddd"}}
    assert interp.pick_mask(n, "ABC1D23") == "ddddddd"  # 5th char is D: letter
    assert interp.pick_mask(n, "AAA1234") == "ddd-dddd"  # 5th char is 2: digit
    with pytest.raises(ValueError, match="outside the canonical length"):
        interp.pick_mask({"mask": {"position": 9, "digit": "d", "letter": "d"}}, "ABC1D23")


def test_apply_mask_prints_digits_and_consumes_for_stars() -> None:
    """`d` prints the next character; `*` consumes one and prints a star."""
    assert interp.apply_mask("d*d", "123") == "1*3"


def test_generate_gives_strict_valid_values() -> None:
    """A generated value is valid under strict rules and has the normalised length."""
    value = interp.generate(contract(), {})
    assert len(value) == 2
    assert interp.is_valid(contract(), value, "strict")


def test_generate_keeps_drawing_until_strictly_valid() -> None:
    """When most draws fail a constraint, generate keeps drawing; here the only valid value is 55."""
    c = contract(constraints=[{"positions": [1], "in": ["5"]}])
    assert interp.generate(c, {}) == "55"


def test_generate_formats_with_the_default_mask() -> None:
    """With formatted set, the default mask is applied to the value."""
    c = contract(normalisation={"alphabet": "digits", "length": [2], "separators": "", "mask": "d-d"})
    assert re.fullmatch(r"\d-\d", interp.generate(c, {"formatted": True}))


def test_generate_respects_position_alphabet() -> None:
    """A position alphabet draws the first character from its own alphabet."""
    n: Obj = {"alphabet": "alnum-upper", "length": [2], "separators": "", "positionAlphabet": {"1-1": "digits"}}
    assert interp.generate(contract(normalisation=n), {})[0].isdigit()


def test_generate_without_descriptors_raises() -> None:
    """A contract with no check digits cannot generate: NotInContractError."""
    with pytest.raises(interp.NotInContractError, match="no executable descriptors"):
        interp.generate(contract(rules=[]), {})


def test_format_value_uses_the_option_mask() -> None:
    """The mask named by a set option is used; without it the default mask is."""
    n: Obj = {"alphabet": "digits", "length": [1], "separators": "", "mask": {"default": "d", "obf": "*"}}
    fn: Obj = {"options": [{"name": "obf", "type": "bool", "default": False, "mask": "obf"}]}
    assert interp.format_value(contract(normalisation=n), fn, {"obf": True}, "5") == "*"
    assert interp.format_value(contract(normalisation=n), fn, {"obf": False}, "5") == "5"


def test_lookup_row_with_and_without_key() -> None:
    """A lookup returns the table row; with keyField it also returns the key."""
    data: Obj = {"t": {"values": {"1": "X"}}}
    plain: Obj = {"table": "t", "key": [1], "field": "name"}
    assert interp.lookup(contract(data=data), plain, "11") == {"name": "X"}
    assert interp.lookup(contract(data=data), {**plain, "keyField": "k"}, "11") == {"k": "1", "name": "X"}


def test_call_dispatches_each_kind(monkeypatch: pytest.MonkeyPatch) -> None:
    """Each function kind runs its own path through `call`."""
    fns: Obj = {
        "isValid": {"kind": "predicate", "errors": []},
        "parse": {"kind": "parse", "errors": []},
        "format": {
            "kind": "format",
            "errors": [],
            "options": [{"name": "obf", "type": "bool", "default": False, "mask": "obf"}],
        },
        "gen": {"kind": "generate", "errors": []},
        "unsupported": {"kind": "format", "errors": ["unsupported"]},
        "weird": {"kind": "weird", "errors": []},
        "info": {"kind": "inspect", "errors": [], "lookup": {"table": "t", "key": [1], "field": "name"}},
    }
    n: Obj = {"alphabet": "digits", "length": [2], "separators": "", "mask": {"default": "dd", "obf": "**"}}
    monkeypatch.setattr(
        interp, "load", loads(contract(normalisation=n, functions=fns, data={"t": {"values": {"1": "X"}}}))
    )
    assert interp.call("zz.isValid", ["11"]) is True
    assert interp.call("zz.parse", [" 11 "]) == "11"
    assert interp.call("zz.format", ["11"]) == "11"
    assert interp.call("zz.format", ["11"], {"obf": True}) == "**"
    assert len(str(interp.call("zz.gen", []))) == 2
    assert interp.call("zz.info", ["11"]) == {"name": "X"}
    with pytest.raises(interp.Error) as unsupported:
        interp.call("zz.unsupported", ["11"])
    assert unsupported.value.kind == "unsupported"
    with pytest.raises(interp.NotInContractError, match="no machine form"):
        interp.call("zz.weird", ["11"])
    with pytest.raises(interp.Error) as bad_option:
        interp.call("zz.parse", ["11"], {"nope": 1})
    assert bad_option.value.kind == "invalid_argument"


def test_predicate_without_check_descriptor_is_a_gap(monkeypatch: pytest.MonkeyPatch) -> None:
    """A predicate with no check-digit descriptor has its rules in prose: the contract cannot answer it."""
    fns: Obj = {"isValid": {"kind": "predicate", "errors": []}}
    monkeypatch.setattr(interp, "load", loads(contract(rules=[], functions=fns)))
    with pytest.raises(interp.NotInContractError, match="check-digit descriptor"):
        interp.call("zz.isValid", ["11"])


def test_real_contracts_answer_through_call() -> None:
    """The real CPF contract answers a valid value, rejects a wrong check digit, and formats."""
    assert interp.call("cpf.isValid", ["17286809725"]) is True
    assert interp.call("cpf.isValid", ["17286809726"]) is False
    assert interp.call("cpf.format", ["17286809725"]) == "172.868.097-25"


def test_format_value_refuses_a_position_class_mask_with_option_masks() -> None:
    """A position-class mask never combines with a named option mask (DEC-114)."""
    n: Obj = {
        "alphabet": "alnum-upper",
        "length": [7],
        "separators": "",
        "mask": {"position": 5, "digit": "ddd-dddd", "letter": "ddddddd"},
    }
    fn: Obj = {"options": [{"name": "obf", "type": "bool", "default": False, "mask": "obf"}]}
    with pytest.raises(ValueError, match="cannot combine"):
        interp.format_value(contract(normalisation=n), fn, {"obf": True}, "ABC1D23")


def test_reference_domain_op_without_a_row_is_a_gap() -> None:
    """ie.generate is answered by the reference evaluator, which has no generate rows: a gap, not a crash."""
    with pytest.raises(interp.NotInContractError, match="has no row for generate"):
        interp.call("ie.generate", [], {"uf": "SP", "formatted": True})


def test_parse_refuses_a_fixed_prefix_its_constraint_names() -> None:
    """C-SIG-2: parse checks the constraints marked parseAndFormat (suframa.R4), not the check digits."""
    c = interp.load("suframa")
    assert interp.parse_value(c, "200123459") == "200123459"
    with pytest.raises(interp.Error, match="invalid_input"):
        interp.parse_value(c, "001234560")
