defmodule BrasilInterface.NfeKeyTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Error
  alias BrasilInterface.NfeKey

  @valid "35260711222333000181550010000000011000000013"
  @cnpj_letters "35260712ABC34501DE35550010000000011100000008"

  test "valid? checks the shape and the check digit, and gives false for a bad value" do
    assert NfeKey.valid?(@valid)
    assert NfeKey.valid?(" 3526 0711 2223 3300 0181 5500 1000 0000 0110 0000 0013 ")
    assert NfeKey.valid?("35260712abc34501de35550010000000011100000008")
    assert NfeKey.valid?(@cnpj_letters)
    refute NfeKey.valid?("35260711222333000181550010000000011000000014")
    refute NfeKey.valid?("3526071122233300018155001000000001100000001")
    refute NfeKey.valid?("A5260711222333000181550010000000011000000013")
    refute NfeKey.valid?("3526-0711222333000181550010000000011000000013")
    refute NfeKey.valid?("3526071122233300018155001000000001100000001é")
    refute NfeKey.valid?(nil)
    refute NfeKey.valid?(35_260_711_222_333)
    refute NfeKey.valid?(<<0xFF, 0xFE>>)
    long = String.duplicate("0", 257)
    refute NfeKey.valid?(long)
  end

  test "format groups the 44 characters, and parse gives the canonical form, with no check on the digit" do
    assert NfeKey.format(@valid) ==
             {:ok, "3526 0711 2223 3300 0181 5500 1000 0000 0110 0000 0013"}

    assert NfeKey.format!("35260711222333000181550010000000011000000014") ==
             "3526 0711 2223 3300 0181 5500 1000 0000 0110 0000 0014"

    assert NfeKey.parse(" 3526 0711 2223 3300 0181 5500 1000 0000 0110 0000 0013 ") ==
             {:ok, @valid}

    assert NfeKey.parse!("35260712abc34501de35550010000000011100000008") == @cnpj_letters
  end

  test "an error names the rule that failed: a symbol R2, a letter or digit in the wrong place R4, a wrong length R1" do
    assert {:error, %Error{kind: :invalid_input, function: "nfeKey.format", rule: "nfeKey.R1"}} =
             NfeKey.format("3526071122233300018155001000000001100000001")

    assert {:error, %Error{kind: :invalid_input, rule: "nfeKey.R2"}} =
             NfeKey.parse("3526-0711222333000181550010000000011000000013")

    assert {:error, %Error{kind: :invalid_input, rule: "nfeKey.R4"}} =
             NfeKey.parse("A5260711222333000181550010000000011000000013")

    assert {:error, %Error{kind: :invalid_input, rule: "nfeKey.R2"}} =
             NfeKey.parse("３5260711222333000181550010000000011000000013")

    assert {:error, %Error{kind: :invalid_input, rule: "nfeKey.R2"}} =
             NfeKey.parse("é5260711222333000181550010000000011000000013")

    assert {:error, %Error{kind: :invalid_input, rule: "nfeKey.R1"}} =
             NfeKey.parse("350260711222333000181550010000000011000000013")

    assert {:error, %Error{kind: :invalid_input, rule: "nfeKey.R1"}} = NfeKey.parse(nil)
    assert {:error, %Error{kind: :invalid_input, rule: "nfeKey.R1"}} = NfeKey.parse("")
    assert {:error, %Error{kind: :invalid_input, rule: "nfeKey.R1"}} = NfeKey.parse(<<0xFF>>)
  end

  test "get_info gives the fields of a valid key, with the year read as 20AA" do
    assert {:ok, info} = NfeKey.get_info(@valid)

    assert info == %NfeKey.Info{
             uf: "35",
             year_month: "2026-07",
             issuer: "11222333000181",
             model: "55",
             series: "001",
             number: "000000001",
             emission_type: "1",
             numeric_code: "00000001",
             check_digit: "3"
           }

    assert {:ok, %NfeKey.Info{issuer: "12ABC34501DE35", numeric_code: "10000000"}} =
             NfeKey.get_info(@cnpj_letters)

    assert %NfeKey.Info{check_digit: "3"} = NfeKey.get_info!(@valid)
  end

  test "get_info of a wrong check digit is invalid_check_digit, and get_info! raises it" do
    bad = "35260711222333000181550010000000011000000014"

    assert {:error,
            %Error{
              kind: :invalid_check_digit,
              function: "nfeKey.getInfo",
              rule: "nfeKey.R5"
            }} = NfeKey.get_info(bad)

    assert_raise Error, fn -> NfeKey.get_info!(bad) end
    assert_raise Error, fn -> NfeKey.get_info!("1") end
    assert_raise Error, fn -> NfeKey.format!("1") end
    assert_raise Error, fn -> NfeKey.parse!("1") end
  end
end
