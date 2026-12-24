defmodule BrasilInterface.SuframaTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Error
  alias BrasilInterface.Registry
  alias BrasilInterface.Suframa

  @over_cap String.duplicate("1", 257)

  test "valid? checks the prefix and the check digit, and gives false for a bad value" do
    assert Suframa.valid?("200123459")
    assert Suframa.valid?("010234560")
    assert Suframa.valid?("10234560")
    assert Suframa.valid?(" 200123459\n")
    refute Suframa.valid?("200123450")
    refute Suframa.valid?("001234560")
    refute Suframa.valid?("12345678")
    refute Suframa.valid?("20.012.345-9")
    refute Suframa.valid?("200 123 459")
    refute Suframa.valid?(nil)
    refute Suframa.valid?(200_123_459)
    refute Suframa.valid?(@over_cap)
  end

  test "format and parse give the 9-digit form, with no check on the check digit" do
    assert Suframa.format("12345678") == {:ok, "012345678"}
    assert Suframa.format!("200123450") == "200123450"

    assert {:error, %Error{kind: :invalid_input, function: "suframa.format", rule: "suframa.R4"}} =
             Suframa.format("001234560")

    assert {:error, %Error{kind: :invalid_input, function: "suframa.parse", rule: "suframa.R4"}} =
             Suframa.parse("001234560")

    assert Suframa.parse!(" 10234560 ") == "010234560"
  end

  test "a symbol or a non-ASCII digit names R2, a letter, a length or a non-text value names R1" do
    assert {:error, %Error{kind: :invalid_input, function: "suframa.format", rule: "suframa.R2"}} =
             Suframa.format("20.012.345-9")

    assert {:error, %Error{kind: :invalid_input, rule: "suframa.R2"}} =
             Suframa.parse("200 123 459")

    assert {:error, %Error{kind: :invalid_input, rule: "suframa.R1"}} =
             Suframa.format("12345678A")

    assert {:error, %Error{kind: :invalid_input, rule: "suframa.R2"}} = Suframa.parse("12345678²")

    assert {:error, %Error{kind: :invalid_input, rule: "suframa.R2"}} =
             Suframa.parse("١٢٣٤٥٦٧٨")

    assert {:error, %Error{kind: :invalid_input, rule: "suframa.R1"}} =
             Suframa.parse("1234567890")

    assert {:error, %Error{kind: :invalid_input, rule: "suframa.R1"}} = Suframa.parse("")
    assert {:error, %Error{kind: :invalid_input, rule: "suframa.R1"}} = Suframa.parse(nil)

    assert {:error, %Error{kind: :invalid_input, rule: "suframa.R1"}} =
             Suframa.parse(@over_cap)
  end

  test "the raising twins raise invalid_input for a bad value" do
    assert_raise Error, fn -> Suframa.format!("1") end
    assert_raise Error, fn -> Suframa.parse!("1") end
  end

  test "generate gives 9 digits with no 00 prefix that pass valid?" do
    for _draw <- 1..200 do
      value = Suframa.generate()
      assert value =~ ~r/\A[0-9]{9}\z/
      refute String.starts_with?(value, "00")
      assert Suframa.valid?(value)
    end
  end

  test "registry: the suframa ids call their domain, generate is random, unknown ids are not found" do
    assert {:ok, {is_valid, _params, []}} = Registry.fetch("suframa.isValid")
    assert is_valid.(["200123459"], []) == true

    assert {:ok, {format, _params, []}} = Registry.fetch("suframa.format")
    assert format.(["12345678"], []) == {:ok, "012345678"}

    assert {:ok, {parse, _params, []}} = Registry.fetch("suframa.parse")
    assert parse.(["12345678"], []) == {:ok, "012345678"}

    assert {:ok, {generate, 0, []}} = Registry.fetch("suframa.generate")
    value = generate.([], [])
    assert Suframa.valid?(value)

    assert Registry.fetch("suframa.nope") == :error
  end
end
