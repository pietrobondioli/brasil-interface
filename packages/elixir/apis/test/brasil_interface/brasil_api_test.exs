defmodule BrasilInterface.BrasilApiTest do
  # Values the rules refuse, and options the client refuses, are checked before any request, so these
  # calls never reach a host. The calls without options are in default_host_test.exs.
  use ExUnit.Case, async: true

  alias BrasilInterface.Apis.Error
  alias BrasilInterface.BrasilApi
  alias BrasilInterface.Cep

  test "a value the rules refuse is invalid_argument, naming its field" do
    assert {:error, %Error{kind: :invalid_argument, field: "cnpj", rule: "brasilApi.R3"}} =
             BrasilApi.cnpj("0000000000A100")

    assert {:error, %Error{kind: :invalid_argument, field: "ddd", rule: "brasilApi.R6"}} =
             BrasilApi.ddd("1")

    assert {:error, %Error{kind: :invalid_argument, field: "year", rule: "brasilApi.R8"}} =
             BrasilApi.holidays(2200)

    assert {:error, %Error{kind: :invalid_argument, field: "isbn", rule: "brasilApi.R11"}} =
             BrasilApi.isbn("12345")

    assert {:error, %Error{kind: :invalid_argument, field: "code", rule: "brasilApi.R13"}} =
             BrasilApi.ncm("1")

    assert {:error, %Error{kind: :invalid_argument, field: "domain", rule: "brasilApi.R16"}} =
             BrasilApi.registro_br_availability("exemplo.com")

    assert {:error, %Error{kind: :invalid_argument, field: "domain"}} =
             BrasilApi.registro_br_availability(String.duplicate("a", 251) <> ".br")

    assert {:error, %Error{kind: :invalid_argument, field: "cityId", rule: "brasilApi.R19"}} =
             BrasilApi.cptec(0)
  end

  test "text that is not valid UTF-8 is invalid_input, before any request" do
    assert {:error, %Error{kind: :invalid_input, field: "cnpj", rule: "C-NORM-1"}} =
             BrasilApi.cnpj(<<0xFF, "0000000000000">>)

    assert {:error, %Error{kind: :invalid_input, field: "ddd", rule: "C-NORM-1"}} =
             BrasilApi.ddd(<<0xC3>>)

    assert {:error, %Error{kind: :invalid_input, field: "domain", rule: "C-NORM-1"}} =
             BrasilApi.registro_br_availability(<<"exemplo", 0x80, ".br">>)
  end

  test "an option the client does not take, or a bad one, is invalid_argument" do
    assert {:error, %Error{kind: :invalid_argument, field: "nope"}} = BrasilApi.banks(nope: 1)

    assert {:error, %Error{kind: :invalid_argument, field: "timeout"}} =
             BrasilApi.rates(timeout: 0)

    assert {:error, %Error{kind: :invalid_argument, field: "options"}} = BrasilApi.fipe("x")
  end

  test "every raising twin raises the error of its function" do
    assert_raise Error, fn -> BrasilApi.cnpj!("1") end
    assert_raise Error, fn -> BrasilApi.ddd!("1") end
    assert_raise Error, fn -> BrasilApi.holidays!(1899) end
    assert_raise Error, fn -> BrasilApi.isbn!("1") end
    assert_raise Error, fn -> BrasilApi.ncm!("1") end
    assert_raise Error, fn -> BrasilApi.registro_br_availability!("x") end
    assert_raise Error, fn -> BrasilApi.cptec!(0) end
  end

  test "a null identifier is invalid_input before any request (DEC-342)" do
    assert {:error, %Error{kind: :invalid_input, field: "cnpj"}} = BrasilApi.cnpj(nil)
    assert {:error, %Error{kind: :invalid_input, field: "ddd"}} = BrasilApi.ddd(nil)
    assert {:error, %Error{kind: :invalid_input, field: "isbn"}} = BrasilApi.isbn(nil)
    assert {:error, %Error{kind: :invalid_input, field: "code"}} = BrasilApi.ncm(nil)

    assert {:error, %Error{kind: :invalid_input, field: "domain"}} =
             BrasilApi.registro_br_availability(nil)
  end

  test "a city over 256 code points is invalid_input (cep.R13)" do
    assert {:error, %Error{kind: :invalid_input, field: "city", rule: "cep.R13"}} =
             Cep.get_info_by_address("SP", String.duplicate("a", 257), "Rua")
  end

  test "a CEP that is not 8 digits is invalid_input before any request, in every provider" do
    assert {:error, %Error{kind: :invalid_input, field: "cep", rule: "cep.R1"}} =
             Cep.get_address_info("1310100")

    assert {:error, %Error{kind: :invalid_input}} =
             Cep.get_address_info("1310100", provider: :brasilApi)

    assert_raise Error, fn -> Cep.get_address_info!("1") end
  end

  test "a provider that is not viaCep or brasilApi is invalid_argument, naming the provider" do
    assert {:error, %Error{kind: :invalid_argument, field: "provider", rule: "C-OPT-2"}} =
             Cep.get_address_info("01001000", provider: :cepAberto)

    assert {:error, %Error{kind: :invalid_argument, field: "provider"}} =
             Cep.get_address_info("01001000", provider: "viaCep")
  end

  test "options that are not a keyword list are invalid_argument, for the CEP calls too" do
    assert {:error, %Error{kind: :invalid_argument, field: "options"}} =
             Cep.get_address_info("01001000", "x")
  end

  test "a UF, city or street that the search refuses is invalid_argument or invalid_input" do
    assert {:error, %Error{kind: :invalid_argument, field: "uf", rule: "C-NORM-9"}} =
             Cep.get_info_by_address("XX", "São Paulo", "Paulista")

    assert {:error, %Error{kind: :invalid_input, field: "city", rule: "cep.R13"}} =
             Cep.get_info_by_address("SP", "Sa", "Paulista")

    assert {:error, %Error{kind: :invalid_input, field: "street", rule: "cep.R13"}} =
             Cep.get_info_by_address("SP", "São Paulo", "Pa")

    assert {:error, %Error{kind: :invalid_input, field: "street", rule: "C-NORM-1"}} =
             Cep.get_info_by_address("SP", "São Paulo", <<0xFF, 0xFE, 0xFD>>)

    assert {:error, %Error{kind: :invalid_input, field: "city", rule: "C-NORM-1"}} =
             Cep.get_info_by_address("SP", nil, "Paulista")

    assert {:error, %Error{kind: :invalid_input, field: "street", rule: "C-NORM-1"}} =
             Cep.get_info_by_address("SP", "São Paulo", 42)

    assert {:error, %Error{kind: :invalid_input, field: "cep", rule: "C-NORM-1"}} =
             Cep.get_address_info(nil)

    assert {:error, %Error{kind: :invalid_input, field: "cep", rule: "C-NORM-1"}} =
             Cep.get_address_info(42)

    assert_raise Error, fn -> Cep.get_info_by_address!("XX", "São Paulo", "Paulista") end
  end
end
