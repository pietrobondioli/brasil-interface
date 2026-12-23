defmodule BrasilInterface.CurrencyParseTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Currency
  alias BrasilInterface.Error

  test "a value that is not valid UTF-8 is currency.R20, and over 256 characters is currency.R23" do
    assert {:error, %Error{kind: :invalid_input, rule: "currency.R20"}} = Currency.parse(<<0xFF>>)

    long = String.duplicate("1", 257)

    assert {:error, %Error{kind: :invalid_input, rule: "currency.R23"}} = Currency.parse(long)
  end
end
