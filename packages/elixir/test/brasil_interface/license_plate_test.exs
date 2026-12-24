defmodule BrasilInterface.LicensePlateTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Error
  alias BrasilInterface.LicensePlate
  alias BrasilInterface.LicensePlate.Format

  test "valid? accepts both forms, folds case and trims, and gives false for a bad value" do
    assert LicensePlate.valid?("ABC1D23")
    assert LicensePlate.valid?("ABC1234")
    assert LicensePlate.valid?("ABC1D24")
    assert LicensePlate.valid?("abc-1d23")
    assert LicensePlate.valid?(" ABC 1234 ")
    refute LicensePlate.valid?("ABC/1234")
    refute LicensePlate.valid?("ABC123")
    refute LicensePlate.valid?("ABC1DE3")
    refute LicensePlate.valid?("AB1C234")
    refute LicensePlate.valid?("ABC1Ç23")
    refute LicensePlate.valid?(nil)

    long = String.duplicate("A", 257)
    refute LicensePlate.valid?(long)
  end

  test "format gives the mask of each form and raises invalid_input for a bad value" do
    assert LicensePlate.format("abc1d23") == {:ok, "ABC1D23"}
    assert LicensePlate.format("ABC1234") == {:ok, "ABC-1234"}
    assert LicensePlate.format!("ABC 1234") == "ABC-1234"

    assert {:error, %Error{kind: :invalid_input, function: "licensePlate.format"}} =
             LicensePlate.format("ABC123")

    assert_raise Error, fn -> LicensePlate.format!("ABC/1234") end
  end

  test "an error names the rule that failed: a bad separator R2, a symbol or a non-ASCII letter R2, a length R1, the positions R4" do
    assert {:error, %Error{kind: :invalid_input, rule: "licensePlate.R2"}} =
             LicensePlate.format("ABC/1234")

    assert {:error, %Error{kind: :invalid_input, rule: "licensePlate.R2"}} =
             LicensePlate.format("ABC1Ç23")

    assert {:error, %Error{kind: :invalid_input, rule: "licensePlate.R2"}} =
             LicensePlate.format("ABC١D23")

    assert {:error, %Error{kind: :invalid_input, rule: "licensePlate.R1"}} =
             LicensePlate.format("ABC123")

    assert {:error, %Error{kind: :invalid_input, rule: "licensePlate.R1"}} =
             LicensePlate.format(nil)

    assert {:error, %Error{kind: :invalid_input, rule: "licensePlate.R4"}} =
             LicensePlate.format("ABC1DE3")
  end

  test "get_format names the form, and raises invalid_input for a bad value" do
    assert LicensePlate.get_format("ABC1D23") == {:ok, %Format{format: "mercosul"}}
    assert LicensePlate.get_format("ABC-1234") == {:ok, %Format{format: "legacy"}}
    assert LicensePlate.get_format!("abc1234") == %Format{format: "legacy"}

    assert {:error, %Error{kind: :invalid_input, function: "licensePlate.getFormat"}} =
             LicensePlate.get_format("ABC123")

    assert_raise Error, fn -> LicensePlate.get_format!("") end
  end

  test "convert_to_mercosul maps the fifth position of an old plate, for every digit" do
    for digit <- 0..9 do
      assert LicensePlate.convert_to_mercosul("ABC1" <> Integer.to_string(digit) <> "34") ==
               {:ok, "ABC1" <> <<?A + digit>> <> "34"}
    end

    assert LicensePlate.convert_to_mercosul("ABC-1234") == {:ok, "ABC1C34"}
    assert LicensePlate.convert_to_mercosul("ABC1D23") == {:ok, "ABC1D23"}
    assert LicensePlate.convert_to_mercosul!("abc1234") == "ABC1C34"

    assert {:error, %Error{kind: :invalid_input, function: "licensePlate.convertToMercosul"}} =
             LicensePlate.convert_to_mercosul("ABC123")

    assert_raise Error, fn -> LicensePlate.convert_to_mercosul!("") end
  end

  test "generate returns a plate of the asked form, masked with formatted: true" do
    for _draw <- 1..50 do
      assert LicensePlate.valid?(LicensePlate.generate())
      assert LicensePlate.generate() =~ ~r/\A[A-Z]{3}[0-9][A-Z][0-9]{2}\z/
      assert LicensePlate.generate(formatted: true) =~ ~r/\A[A-Z]{3}[0-9][A-Z][0-9]{2}\z/
      assert LicensePlate.generate(plate_format: :legacy) =~ ~r/\A[A-Z]{3}[0-9]{4}\z/

      assert LicensePlate.generate(plate_format: :legacy, formatted: true) =~
               ~r/\A[A-Z]{3}-[0-9]{4}\z/
    end
  end

  test "generate raises invalid_argument for a bad option, with the option named" do
    error = assert_raise Error, fn -> LicensePlate.generate(plate_format: :old) end

    assert error.kind == :invalid_argument
    assert error.function == "licensePlate.generate"
    assert error.field == "plateFormat"
    assert error.rule == "C-OPT-2"

    formatted_error = assert_raise Error, fn -> LicensePlate.generate(formatted: "yes") end

    assert formatted_error.field == "formatted"
    assert formatted_error.rule == "C-OPT-2"
  end

  test "parse returns the canonical plate with no mask, and names the failing rule" do
    assert LicensePlate.parse("abc-1d23") == {:ok, "ABC1D23"}
    assert LicensePlate.parse("ABC 1234") == {:ok, "ABC1234"}

    assert {:error,
            %Error{kind: :invalid_input, rule: "licensePlate.R2", function: "licensePlate.parse"}} =
             LicensePlate.parse("ABÇ!D23")

    assert {:error, %Error{kind: :invalid_input, rule: "licensePlate.R2"}} =
             LicensePlate.parse("ABC1Ç23")

    assert {:error, %Error{kind: :invalid_input, rule: "licensePlate.R1"}} =
             LicensePlate.parse("ABC123")

    assert {:error, %Error{kind: :invalid_input, rule: "licensePlate.R4"}} =
             LicensePlate.parse("ABC1DE3")

    assert {:error, %Error{kind: :invalid_input, rule: "licensePlate.R1"}} =
             LicensePlate.parse(nil)
  end
end
