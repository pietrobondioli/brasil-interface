defmodule BrasilInterface.CaepfTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Caepf
  alias BrasilInterface.Error

  test "valid? checks the shape and both check digits, and gives false for a bad value" do
    assert Caepf.valid?("12345678900100")
    assert Caepf.valid?(" 123.456.789/001-00 ")
    refute Caepf.valid?("12345678900101")
    refute Caepf.valid?("12345678900110")
    refute Caepf.valid?("1234567890010")
    refute Caepf.valid?("1234567890010A")
    refute Caepf.valid?("１２３４５６７８９００１００")
    refute Caepf.valid?(nil)
    refute Caepf.valid?(12_345_678_900_100)
    long = String.duplicate("0", 257)
    refute Caepf.valid?(long)
  end

  test "format masks the 14 digits, and parse gives them back, with no check on the digits" do
    assert Caepf.format("12345678900101") == {:ok, "123.456.789/001-01"}
    assert Caepf.format!(" 123.456.789/001-00 ") == "123.456.789/001-00"
    assert Caepf.parse(" 123 456 789 001 00 ") == {:ok, "12345678900100"}
    assert Caepf.parse!("12.345.678/900-101") == "12345678900101"
  end

  test "an error names the rule that failed: a letter or full-width digit R2, a wrong length R1" do
    assert {:error, %Error{kind: :invalid_input, function: "caepf.format", rule: "caepf.R1"}} =
             Caepf.format("1234567890010")

    assert {:error, %Error{kind: :invalid_input, rule: "caepf.R2"}} =
             Caepf.format("1234567890010A")

    assert {:error, %Error{kind: :invalid_input, rule: "caepf.R2"}} =
             Caepf.parse("１２３４５６７８９００１００")

    assert {:error, %Error{kind: :invalid_input, rule: "caepf.R2"}} =
             Caepf.parse("123_456_789_001_00")

    assert {:error, %Error{kind: :invalid_input, rule: "caepf.R1"}} = Caepf.parse(nil)
    assert {:error, %Error{kind: :invalid_input, rule: "caepf.R1"}} = Caepf.parse("")
  end

  test "the raising twins raise invalid_input for a bad value" do
    assert_raise Error, fn -> Caepf.format!("1") end
    assert_raise Error, fn -> Caepf.parse!("1") end
  end
end
