defmodule BrasilInterface.CnoTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Cno
  alias BrasilInterface.Error

  test "valid? checks the shape and the check digit, and gives false for a bad value" do
    assert Cno.valid?("212345678916")
    assert Cno.valid?(" 21.234.56789/16 ")
    refute Cno.valid?("212345678915")
    refute Cno.valid?("21234567891")
    refute Cno.valid?("21234567891A")
    refute Cno.valid?("２１２３４５６７８９１６")
    refute Cno.valid?(nil)
    refute Cno.valid?(212_345_678_916)
    long = String.duplicate("0", 257)
    refute Cno.valid?(long)
  end

  test "format masks the 12 digits, and parse gives them back, with no check on the digit" do
    assert Cno.format("212345678915") == {:ok, "21.234.56789/15"}
    assert Cno.format!(" 21 234 567 891 6 ") == "21.234.56789/16"
    assert Cno.parse("21.234.56789/15") == {:ok, "212345678915"}
    assert Cno.parse!(" 21-234-567-891-6 ") == "212345678916"
  end

  test "an error names the rule that failed: a letter or full-width digit R2, a wrong length R1" do
    assert {:error, %Error{kind: :invalid_input, function: "cno.format", rule: "cno.R1"}} =
             Cno.format("21234567891")

    assert {:error, %Error{kind: :invalid_input, rule: "cno.R2"}} = Cno.format("21234567891A")
    assert {:error, %Error{kind: :invalid_input, rule: "cno.R2"}} = Cno.parse("21_234_5678916")
    assert {:error, %Error{kind: :invalid_input, rule: "cno.R1"}} = Cno.parse(nil)
    assert {:error, %Error{kind: :invalid_input, rule: "cno.R1"}} = Cno.parse("")
  end

  test "the raising twins raise invalid_input for a bad value" do
    assert_raise Error, fn -> Cno.format!("1") end
    assert_raise Error, fn -> Cno.parse!("1") end
  end
end
