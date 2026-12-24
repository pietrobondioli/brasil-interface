defmodule BrasilInterface.RgTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Error
  alias BrasilInterface.Rg

  test "valid? checks the shape and the check digit of SP, RJ and MG" do
    assert Rg.valid?("120300011", "SP")
    assert Rg.valid?("12.030.001-1", "sp")
    assert Rg.valid?("000000000", "SP")
    assert Rg.valid?("00000005X", "SP")
    assert Rg.valid?("00000005x", "SP")
    refute Rg.valid?("120300012", "SP")
    refute Rg.valid?("12030001", "SP")
    refute Rg.valid?("1203000X1", "SP")
    assert Rg.valid?("27998111", "RJ")
    assert Rg.valid?("2.799.811-1", "RJ")
    refute Rg.valid?("27998112", "RJ")
    refute Rg.valid?("2799811", "RJ")
    assert Rg.valid?("M27998111", "MG")
    assert Rg.valid?("m27998111", "MG")
    assert Rg.valid?("27998111", "MG")
    refute Rg.valid?("M27998112", "MG")
    refute Rg.valid?("MM27998111", "MG")
  end

  test "check_digit: false checks the shape only for SP, RJ and MG" do
    assert Rg.valid?("120300012", "SP", check_digit: false)
    assert Rg.valid?("27998112", "RJ", check_digit: false)
    assert Rg.valid?("27998112", "MG", check_digit: false)
    refute Rg.valid?("1203000", "SP", check_digit: false)
    refute Rg.valid?("2799811", "RJ", check_digit: false)
    refute Rg.valid?("M2799811", "MG", check_digit: false)
  end

  test "other UFs are checked for shape only, and check_digit: true raises unsupported" do
    assert Rg.valid?("AB123", "AC", check_digit: false)
    assert Rg.valid?("12.3-4 5", "rs", check_digit: false)
    refute Rg.valid?("12/3", "AC", check_digit: false)
    refute Rg.valid?("", "AC", check_digit: false)
    refute Rg.valid?(nil, "AC", check_digit: false)

    error = assert_raise Error, fn -> Rg.valid?("AB123", "AC") end
    assert error.kind == :unsupported
    assert error.function == "rg.isValid"
    assert error.rule == "rg.R9"

    assert_raise Error, fn -> Rg.valid?("!!", "AC", check_digit: true) end
  end

  test "a value that is not text, or is too long, is false and never raises" do
    refute Rg.valid?(nil, "SP")
    refute Rg.valid?(120_300_011, "SP")
    long = String.duplicate("1", 257)
    refute Rg.valid?(long, "SP")
  end

  test "options are checked first: an unknown key is C-OPT-1, a wrong checkDigit is C-OPT-2" do
    unknown_key = assert_raise Error, fn -> Rg.valid?("x", "XX", nope: 1) end
    assert unknown_key.kind == :invalid_argument
    assert unknown_key.field == "nope"
    assert unknown_key.rule == "C-OPT-1"

    wrong_value = assert_raise Error, fn -> Rg.valid?("120300011", "SP", check_digit: "yes") end
    assert wrong_value.kind == :invalid_argument
    assert wrong_value.function == "rg.isValid"
    assert wrong_value.field == "checkDigit"
    assert wrong_value.rule == "C-OPT-2"

    not_keyword = assert_raise Error, fn -> Rg.valid?("120300011", "SP", [:check_digit]) end
    assert not_keyword.kind == :invalid_argument
    assert not_keyword.field == "options"
    assert not_keyword.rule == "C-OPT-1"
  end

  test "a UF that is not one of the 27 codes is invalid_argument, rule C-NORM-9" do
    for uf <- ["XX", "", nil, 12, false] do
      error = assert_raise Error, fn -> Rg.valid?("120300011", uf) end
      assert error.kind == :invalid_argument
      assert error.function == "rg.isValid"
      assert error.field == "uf"
      assert error.rule == "C-NORM-9"
    end

    assert {:error, %Error{kind: :invalid_argument, function: "rg.format", rule: "C-NORM-9"}} =
             Rg.format("120300011", "XX")

    assert {:error, %Error{kind: :invalid_argument, function: "rg.parse", rule: "C-NORM-9"}} =
             Rg.parse("120300011", 12)
  end

  test "format masks SP and RJ, MG is unmasked, and other UFs give the normalised value" do
    assert Rg.format("120300011", "SP") == {:ok, "12.030.001-1"}
    assert Rg.format!(" 24.598.981-x ", "SP") == "24.598.981-X"
    assert Rg.format("27998111", "RJ") == {:ok, "2.799.811-1"}
    assert Rg.format!("m27998111", "MG") == "M27998111"
    assert Rg.format("27998111", "MG") == {:ok, "M27998111"}
    assert Rg.format(" ab 12-3 ", "ac") == {:ok, "AB123"}
  end

  test "parse gives the canonical form, and MG gets its M" do
    assert Rg.parse("12.030.001-1", "SP") == {:ok, "120300011"}
    assert Rg.parse!("2.799.811-1", "RJ") == "27998111"
    assert Rg.parse!("27998111", "MG") == "M27998111"
    assert Rg.parse!("M27998111", "mg") == "M27998111"
    assert Rg.parse!("ab 12-3", "AC") == "AB123"
  end

  test "a bad value gives invalid_input, named by the rule of its UF" do
    assert {:error, %Error{kind: :invalid_input, function: "rg.format", rule: "rg.R2"}} =
             Rg.format("1", "SP")

    assert {:error, %Error{kind: :invalid_input, rule: "rg.R2"}} = Rg.format("12/030001", "SP")
    assert {:error, %Error{kind: :invalid_input, rule: "rg.R2"}} = Rg.parse(nil, "SP")
    assert {:error, %Error{kind: :invalid_input, rule: "rg.R4"}} = Rg.format("2799811", "RJ")
    assert {:error, %Error{kind: :invalid_input, rule: "rg.R6"}} = Rg.parse("MM27998111", "MG")
    assert {:error, %Error{kind: :invalid_input, rule: "rg.R8"}} = Rg.format("12/3", "AC")
    assert {:error, %Error{kind: :invalid_input, rule: "rg.R8"}} = Rg.parse("", "AC")
    assert_raise Error, fn -> Rg.format!("1", "SP") end
    assert_raise Error, fn -> Rg.parse!("1", "RJ") end
  end

  test "generate returns a valid RG of the UF asked for, masked with formatted: true" do
    for _draw <- 1..50 do
      sp = Rg.generate(uf: "SP")
      assert Rg.valid?(sp, "SP")
      assert sp =~ ~r/\A\d{8}[\dX]\z/
      assert Rg.generate(uf: "sp", formatted: true) =~ ~r/\A\d{2}\.\d{3}\.\d{3}-[\dX]\z/

      rj = Rg.generate(uf: "RJ")
      assert Rg.valid?(rj, "RJ")
      assert rj =~ ~r/\A\d{8}\z/
      assert Rg.generate(uf: "RJ", formatted: true) =~ ~r/\A\d\.\d{3}\.\d{3}-\d\z/

      mg = Rg.generate(uf: "MG")
      assert Rg.valid?(mg, "MG")
      assert mg =~ ~r/\AM\d{8}\z/
      assert Rg.generate(uf: "MG", formatted: true) =~ ~r/\AM\d{8}\z/
    end
  end

  test "generate without uf picks SP, RJ or MG, and each value is valid for its UF" do
    for _draw <- 1..50 do
      value = Rg.generate()
      assert Enum.any?(~w(SP RJ MG), &Rg.valid?(value, &1))
    end

    assert Rg.generate(uf: nil) =~ ~r/\A[\dX]{9}\z|\A\d{8}\z|\AM\d{8}\z/
  end

  test "generate raises for a bad option, a bad UF, or a UF without a check digit" do
    bad_formatted = assert_raise Error, fn -> Rg.generate(formatted: "yes") end
    assert bad_formatted.kind == :invalid_argument
    assert bad_formatted.function == "rg.generate"
    assert bad_formatted.field == "formatted"
    assert bad_formatted.rule == "C-OPT-2"

    unknown_option = assert_raise Error, fn -> Rg.generate(nope: 1) end
    assert unknown_option.kind == :invalid_argument
    assert unknown_option.field == "nope"
    assert unknown_option.rule == "C-OPT-1"

    for uf <- [12, false, "XX"] do
      bad_uf = assert_raise Error, fn -> Rg.generate(uf: uf) end
      assert bad_uf.kind == :invalid_argument
      assert bad_uf.field == "uf"
      assert bad_uf.rule == "C-NORM-9"
    end

    no_check_digit = assert_raise Error, fn -> Rg.generate(uf: "AC") end
    assert no_check_digit.kind == :unsupported
    assert no_check_digit.function == "rg.generate"
    assert no_check_digit.rule == "rg.R10"
  end
end
