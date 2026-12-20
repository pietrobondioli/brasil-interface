"""Tests for the name transforms (C-NAME-1..3)."""

from tools.codegen import names


def test_naming_json_examples() -> None:
    assert names.snake("licensePlate") == "license_plate"
    assert names.pascal("nfeKey") == "NfeKey"
    assert names.kebab("convertToMercosul") == "convert-to-mercosul"
    assert names.lower("licensePlate") == "licenseplate"
    assert names.snake("cid10") == "cid10"
    assert names.snake(names.strip_is("isValidMobile")) == "valid_mobile"
    assert names.pascal("voterId") == "VoterId"
    assert names.camel("getInfo") == "getInfo"


def test_upper_snake_and_strip_is_keep_other_names() -> None:
    assert names.upper_snake("voterIdUfCodes") == "VOTER_ID_UF_CODES"
    assert names.strip_is("cpf") == "cpf"
