defmodule BrasilInterface.NcmTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Data.NcmNcm
  alias BrasilInterface.Error
  alias BrasilInterface.Ncm

  test "the table holds the 10,516 items of the Siscomex file" do
    assert length(NcmNcm.rows()) == 10_516
  end

  test "valid? accepts an item with its dots, without them, and with dots or spaces anywhere" do
    assert Ncm.valid?("0101.21.00")
    assert Ncm.valid?("01012100")
    assert Ncm.valid?("0101 21 00")
    assert Ncm.valid?("0101 .21.00")
    assert Ncm.valid?(" 9706.90.00 ")
  end

  test "valid? and format and parse refuse a dot outside the printed places on a complete code, as ncm.R3" do
    refute Ncm.valid?("01.01.21.00")
    refute Ncm.valid?("0101.2100")

    assert {:error, %Error{kind: :invalid_input, function: "ncm.format", rule: "ncm.R3"}} =
             Ncm.format("0101.2100")

    assert {:error, %Error{kind: :invalid_input, function: "ncm.parse", rule: "ncm.R3"}} =
             Ncm.parse("01.01.21.00")
  end

  test "valid? rejects a heading, a subheading, a subdivision, an unknown item, a letter and a non-text value" do
    refute Ncm.valid?("0101.2")
    refute Ncm.valid?("0101.21")
    refute Ncm.valid?("0102.29.1")
    refute Ncm.valid?("0101.21.01")
    refute Ncm.valid?("0101.21.00 Ex 01")
    refute Ncm.valid?("0101.21.0A")
    refute Ncm.valid?("")
    refute Ncm.valid?(nil)
  end

  test "format returns the mask, and parse returns the eight digits" do
    assert Ncm.format("01012100") == {:ok, "0101.21.00"}
    assert Ncm.format("0101.21.01") == {:ok, "0101.21.01"}
    assert Ncm.parse("0101.21.00") == {:ok, "01012100"}
    assert Ncm.parse(" 0101 21 00 ") == {:ok, "01012100"}
    assert Ncm.format!("01012100") == "0101.21.00"
    assert Ncm.parse!("0101.21.00") == "01012100"
  end

  test "format and parse name ncm.R1 for a wrong shape" do
    assert {:error, %Error{kind: :invalid_input, function: "ncm.format", rule: "ncm.R1"}} =
             Ncm.format("0101.21")

    assert {:error, %Error{kind: :invalid_input, function: "ncm.parse", rule: "ncm.R1"}} =
             Ncm.parse("0101-21.00")

    assert {:error, %Error{kind: :invalid_input, rule: "ncm.R1"}} = Ncm.parse(nil)
    assert_raise Error, fn -> Ncm.format!("0101.21") end
    assert_raise Error, fn -> Ncm.parse!("0101.21") end
  end
end
