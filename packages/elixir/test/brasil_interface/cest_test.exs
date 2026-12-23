defmodule BrasilInterface.CestTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Cest
  alias BrasilInterface.Data.CestCest
  alias BrasilInterface.Error

  test "format gives SS.III.SS, with or without separators, without checking the segment list" do
    assert Cest.format("0100100") == {:ok, "01.001.00"}
    assert Cest.format(" 01 001 00 ") == {:ok, "01.001.00"}
    assert Cest.format("99.999.99") == {:ok, "99.999.99"}
    assert Cest.format!("0100100") == "01.001.00"
  end

  test "format names R1 for a wrong length or a letter, and R3 for another symbol" do
    assert {:error, %Error{kind: :invalid_input, function: "cest.format", rule: "cest.R1"}} =
             Cest.format("01.001.0")

    assert {:error, %Error{kind: :invalid_input, rule: "cest.R1"}} = Cest.format("01.001.0A")
    assert {:error, %Error{kind: :invalid_input, rule: "cest.R3"}} = Cest.format("01/001/00")
    assert {:error, %Error{kind: :invalid_input, rule: "cest.R1"}} = Cest.format("")
    assert {:error, %Error{kind: :invalid_input, rule: "cest.R1"}} = Cest.format(nil)

    assert {:error, %Error{kind: :invalid_input, rule: "cest.R3"}} =
             Cest.format("\uff10\uff11.\uff10\uff10\uff11.\uff10\uff10")

    assert_raise Error, fn -> Cest.format!("01.001.0") end
  end

  test "parse gives the 7-digit canonical form" do
    assert Cest.parse("01.001.00") == {:ok, "0100100"}
    assert Cest.parse("0100100") == {:ok, "0100100"}
    assert Cest.parse("27.000.00") == {:ok, "2700000"}
    assert Cest.parse!("27.000.00") == "2700000"

    assert {:error, %Error{kind: :invalid_input, function: "cest.parse", rule: "cest.R1"}} =
             Cest.parse("01.001.0")

    assert_raise Error, fn -> Cest.parse!("01.001.0") end
  end

  test "valid? and get read only the items in force" do
    assert Cest.valid?("03.010.00")
    refute Cest.valid?("01.110.00")

    assert %Cest.Info{cest: "0100100", segment: "Autopeças", items: [item]} =
             Cest.get("01.001.00")

    assert {item.annex, item.item, item.ncm} == {"II", "1.0", ["3815.12.10", "3815.12.90"]}
    refute Cest.get("01.110.00")
  end

  test "the table holds one row per item of the approved table" do
    # The index is built at compile time, so the rows are read here to count them.
    assert length(CestCest.rows()) == 1259
  end
end
