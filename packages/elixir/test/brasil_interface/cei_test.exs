defmodule BrasilInterface.CeiTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Cei
  alias BrasilInterface.Error

  test "valid? checks the shape and the check digit, and gives false for a bad value" do
    assert Cei.valid?("212345678916")
    assert Cei.valid?(" 21.234.56789/16 ")
    refute Cei.valid?("212345678915")
    refute Cei.valid?("21234567891")
    refute Cei.valid?("21234567891A")
    refute Cei.valid?("２１２３４５６７８９１６")
    refute Cei.valid?(nil)
    refute Cei.valid?(212_345_678_916)
    long = String.duplicate("0", 257)
    refute Cei.valid?(long)
  end

  test "format masks the 12 digits, and parse gives them back, with no check on the digit" do
    assert Cei.format("212345678915") == {:ok, "21.234.56789/15"}
    assert Cei.format!(" 21 234 567 891 6 ") == "21.234.56789/16"
    assert Cei.parse("21.234.56789/15") == {:ok, "212345678915"}
    assert Cei.parse!(" 21-234-567-891-6 ") == "212345678916"
  end

  test "an error names the rule that failed: a letter or full-width digit R2, a wrong length R1" do
    assert {:error, %Error{kind: :invalid_input, function: "cei.format", rule: "cei.R1"}} =
             Cei.format("21234567891")

    assert {:error, %Error{kind: :invalid_input, rule: "cei.R2"}} = Cei.format("21234567891A")
    assert {:error, %Error{kind: :invalid_input, rule: "cei.R2"}} = Cei.parse("21_234_5678916")
    assert {:error, %Error{kind: :invalid_input, rule: "cei.R1"}} = Cei.parse(nil)
    assert {:error, %Error{kind: :invalid_input, rule: "cei.R1"}} = Cei.parse("")
  end

  test "the raising twins raise invalid_input for a bad value" do
    assert_raise Error, fn -> Cei.format!("1") end
    assert_raise Error, fn -> Cei.parse!("1") end
  end
end
