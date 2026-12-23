defmodule BrasilInterface.BoletoTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Boleto
  alias BrasilInterface.Error

  test "format masks a bancario barcode into its digitable line" do
    assert Boleto.format("00196100000000123450000001234567890123456789") ==
             {:ok, "00190.00009 01234.567897 01234.567897 6 10000000012345"}
  end

  test "format splits an arrecadacao barcode into four blocks" do
    assert {:ok, line} = Boleto.format("82600000000" <> "1" <> String.duplicate("0", 32))
    assert length(String.split(line, " ")) == 4
  end

  test "format rejects an arrecadacao identifier outside 6 to 9" do
    assert {:error, %Error{kind: :invalid_input, function: "boleto.format", rule: "boleto.R8"}} =
             Boleto.format("8" <> String.duplicate("0", 43))
  end

  test "generate returns a valid barcode, or its line when formatted" do
    for _attempt <- 1..20, do: assert(Boleto.valid?(Boleto.generate()))
    line = Boleto.generate(formatted: true)
    assert String.length(line) == 54
    assert Boleto.valid?(line)
  end
end
