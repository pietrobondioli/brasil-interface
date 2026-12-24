defmodule BrasilInterface.BcbChecksTest do
  # The refusals of the PTAX, Focus and Selic calls. Each one is made before any request, so no test
  # reaches a host. The replies of these calls are replayed in conformance_test.exs.
  use ExUnit.Case, async: true

  alias BrasilInterface.Apis.Error
  alias BrasilInterface.BcbFocus
  alias BrasilInterface.BcbPtax
  alias BrasilInterface.BcbSgs

  test "a PTAX currency that is not three ASCII letters is invalid_argument, naming it" do
    assert {:error, %Error{kind: :invalid_argument, field: "currency", rule: "bcbPtax.R1"}} =
             BcbPtax.get_rate("US", "2024-03-15")

    assert {:error, %Error{kind: :invalid_argument, field: "currency"}} =
             BcbPtax.get_rate("ÚSD", "2024-03-15")

    assert {:error, %Error{kind: :invalid_argument, field: "currency"}} =
             BcbPtax.get_rate("\uFEFFUSD", "2024-03-15")
  end

  test "a PTAX currency that is not text is invalid_input, and one over 256 code points is invalid_argument (bcbPtax.R1)" do
    assert {:error, %Error{kind: :invalid_input, field: "currency", rule: "bcbPtax.R1"}} =
             BcbPtax.get_rate(nil, "2024-03-15")

    assert {:error, %Error{kind: :invalid_input, field: "currency"}} =
             BcbPtax.get_rate(<<0xED, 0xA0, 0x80, "USD">>, "2024-03-15")

    long = String.duplicate("A", 257)

    assert {:error, %Error{kind: :invalid_argument, field: "currency", rule: "bcbPtax.R1"}} =
             BcbPtax.get_rate(long, "2024-03-15")

    invalid_bytes = String.duplicate(<<0xFF>>, 257)

    assert {:error, %Error{kind: :invalid_argument, field: "currency", rule: "bcbPtax.R1"}} =
             BcbPtax.get_rate(invalid_bytes, "2024-03-15")
  end

  test "a PTAX date that does not exist is invalid_input, naming the date" do
    assert {:error, %Error{kind: :invalid_input, field: "date", rule: "bcbPtax.R2"}} =
             BcbPtax.get_rate("USD", "2024-02-30")

    assert {:error, %Error{kind: :invalid_input, field: "date"}} = BcbPtax.get_rate("USD", nil)
  end

  test "a PTAX timeout of 0 is invalid_argument, before the currency and date are read" do
    assert {:error, %Error{kind: :invalid_argument, field: "timeout"}} =
             BcbPtax.get_rate("US", "2024-02-30", timeout: 0)

    assert_raise Error, fn -> BcbPtax.get_rate!("US", "2024-03-15") end
  end

  test "a Focus indicator that is empty after trim is invalid_argument" do
    assert {:error, %Error{kind: :invalid_argument, field: "indicator", rule: "bcbFocus.R1"}} =
             BcbFocus.get_expectations("  ")

    assert_raise Error, fn -> BcbFocus.get_expectations!("") end
  end

  test "a Focus indicator that is not text is invalid_input, and one over 256 code points is invalid_argument (bcbFocus.R1)" do
    assert {:error, %Error{kind: :invalid_input, field: "indicator", rule: "bcbFocus.R1"}} =
             BcbFocus.get_expectations(42)

    assert {:error, %Error{kind: :invalid_input, field: "indicator"}} =
             BcbFocus.get_expectations(<<0xFF, "IPCA">>)

    long = String.duplicate("A", 257)

    assert {:error, %Error{kind: :invalid_argument, field: "indicator", rule: "bcbFocus.R1"}} =
             BcbFocus.get_expectations(long)

    invalid_bytes = String.duplicate(<<0xFF>>, 257)

    assert {:error, %Error{kind: :invalid_argument, field: "indicator", rule: "bcbFocus.R1"}} =
             BcbFocus.get_expectations(invalid_bytes)
  end

  test "a Focus timeout of 0 is invalid_argument, before the indicator is read" do
    assert {:error, %Error{kind: :invalid_argument, field: "timeout"}} =
             BcbFocus.get_expectations("IPCA", timeout: 0)
  end

  test "Selic checks its dates before any request, and names its own function" do
    assert {:error, %Error{kind: :invalid_argument, function: "bcbSgs.selic", field: "startDate"}} =
             BcbSgs.selic("2021-01-02", "2021-01-01")

    assert {:error, %Error{kind: :invalid_input, function: "bcbSgs.selic"}} =
             BcbSgs.selic("2020-02-30", "2020-01-02")

    assert {:error, %Error{kind: :invalid_argument, field: "timeout"}} =
             BcbSgs.selic("2020-01-01", "2020-01-02", timeout: 0)

    assert_raise Error, fn -> BcbSgs.selic!("2020-02-30", "2020-01-02") end
  end

  test "IPCA and CDI check their dates before any request, and name their own functions" do
    assert {:error, %Error{kind: :invalid_argument, function: "bcbSgs.ipca", field: "startDate"}} =
             BcbSgs.ipca("2021-01-02", "2021-01-01")

    assert {:error, %Error{kind: :invalid_input, function: "bcbSgs.ipca"}} =
             BcbSgs.ipca("2020-02-30", "2020-01-02")

    assert {:error, %Error{kind: :invalid_argument, field: "timeout"}} =
             BcbSgs.ipca("2020-01-01", "2020-01-02", timeout: 0)

    assert_raise Error, fn -> BcbSgs.ipca!("2020-02-30", "2020-01-02") end

    assert {:error, %Error{kind: :invalid_argument, function: "bcbSgs.cdi", field: "startDate"}} =
             BcbSgs.cdi("2021-01-02", "2021-01-01")

    assert {:error, %Error{kind: :invalid_input, function: "bcbSgs.cdi"}} =
             BcbSgs.cdi("2020-02-30", "2020-01-02")

    assert {:error, %Error{kind: :invalid_argument, field: "timeout"}} =
             BcbSgs.cdi("2020-01-01", "2020-01-02", timeout: 0)

    assert_raise Error, fn -> BcbSgs.cdi!("2020-02-30", "2020-01-02") end
  end
end
