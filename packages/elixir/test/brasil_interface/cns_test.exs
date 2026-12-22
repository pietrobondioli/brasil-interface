defmodule BrasilInterface.CnsTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Cns
  alias BrasilInterface.Error

  test "valid? accepts a definitive number with the check digit right" do
    assert Cns.valid?("123456789010000")
    assert Cns.valid?("200055910360003")
    assert Cns.valid?("111111111110000")
  end

  test "valid? accepts the remainder 0 and remainder 1 cases" do
    assert Cns.valid?("100700000000000")
    assert Cns.valid?("100000000060018")
  end

  test "valid? accepts a provisional number whose weighted sum is a multiple of 11" do
    assert Cns.valid?("700000000000005")
    assert Cns.valid?("898001161218361")
    assert Cns.valid?("900012345678906")
  end

  test "valid? is false for a wrong check digit or prefix" do
    for value <- [
          "123456789010001",
          "111111111111111",
          "100700000000001",
          "100700000001000",
          "100000000060010",
          "100000000060008",
          "123456789011000",
          "700000000000006"
        ] do
      refute Cns.valid?(value), value
    end
  end

  test "valid? is false for a first digit with no type, and for a bad value" do
    refute Cns.valid?("000000000000000")
    refute Cns.valid?("300000000000000")
    refute Cns.valid?("123.456.789-010000")
    refute Cns.valid?("")
    refute Cns.valid?(nil)
  end

  test "spaces are dropped from the value" do
    assert Cns.valid?("123 456 789 010 000")
    assert Cns.valid?("  123456789010000\t")
  end

  test "format and parse give the digits with no check" do
    assert Cns.format("123 456 789 010 000") == {:ok, "123456789010000"}
    assert Cns.format!("123456789010001") == "123456789010001"
    assert Cns.parse("  100000000060010  ") == {:ok, "100000000060010"}
    assert Cns.parse!("700000000000006") == "700000000000006"
  end

  test "a wrong length is cns.R1, a non-digit is cns.R2" do
    assert {:error, %Error{kind: :invalid_input, function: "cns.format", rule: "cns.R1"}} =
             Cns.format("12345")

    assert {:error, %Error{rule: "cns.R1"}} = Cns.parse("")
    assert {:error, %Error{rule: "cns.R2"}} = Cns.format("123.456.789-010000")
    assert {:error, %Error{rule: "cns.R2"}} = Cns.parse("１２３４５６７８９０１００００")
  end
end
