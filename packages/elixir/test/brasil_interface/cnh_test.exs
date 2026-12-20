defmodule BrasilInterface.CnhTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Cnh

  test "valid? uses the dsc step for the second check digit" do
    assert Cnh.valid?("62472927637")
    assert Cnh.valid?("00000018200")
    refute Cnh.valid?("62472927638")
    refute Cnh.valid?("11111111111")
  end

  test "generate returns valid numbers" do
    for _ <- 1..50, do: assert(Cnh.valid?(Cnh.generate()))
  end
end
