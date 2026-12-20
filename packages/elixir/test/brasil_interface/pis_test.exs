defmodule BrasilInterface.PisTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.{Error, Pis}

  test "valid? checks the check digit and rejects all-same digits" do
    assert Pis.valid?("100.27230.88-8")
    assert Pis.valid?("13333333332")
    refute Pis.valid?("00000000000")
    refute Pis.valid?("100.27230.88-9")
  end

  test "format masks the canonical form" do
    assert Pis.format("10027230888") == {:ok, "100.27230.88-8"}

    assert {:error, %Error{kind: :invalid_input, function: "pis.format"}} =
             Pis.format("1002723088")
  end

  test "generate returns valid values" do
    for _ <- 1..50, do: assert(Pis.valid?(Pis.generate()))
  end
end
