defmodule BrasilInterface.PisTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Error
  alias BrasilInterface.Pis

  test "valid? checks the check digit and rejects all-same digits" do
    assert Pis.valid?("100.27230.88-8")
    assert Pis.valid?("13333333332")
    refute Pis.valid?("00000000000")
    refute Pis.valid?("100.27230.88-9")
  end

  test "format masks the canonical form" do
    assert Pis.format("10027230888") == {:ok, "100.27230.88-8"}
    assert Pis.format!("10027230888") == "100.27230.88-8"
    assert Pis.parse("100.27230.88-8") == {:ok, "10027230888"}
    assert Pis.parse!("100.27230.88-8") == "10027230888"

    assert {:error, %Error{kind: :invalid_input, function: "pis.format"}} =
             Pis.format("1002723088")

    assert_raise Error, fn -> Pis.format!("1002723088") end
    assert_raise Error, fn -> Pis.parse!("1002723088") end
  end

  test "generate returns valid values, masked with formatted: true" do
    for _draw <- 1..50 do
      assert Pis.valid?(Pis.generate())
      assert Pis.generate(formatted: true) =~ ~r/\A\d{3}\.\d{5}\.\d{2}-\d\z/
    end
  end
end
