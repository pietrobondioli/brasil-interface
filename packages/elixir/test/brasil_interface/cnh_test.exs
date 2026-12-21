defmodule BrasilInterface.CnhTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Cnh
  alias BrasilInterface.Error

  test "valid? uses the dsc step for the second check digit" do
    assert Cnh.valid?("62472927637")
    assert Cnh.valid?("00000018200")
    refute Cnh.valid?("62472927638")
    refute Cnh.valid?("11111111111")
  end

  test "parse checks shape only" do
    assert Cnh.parse("624 729 276 37") == {:ok, "62472927637"}
    assert Cnh.parse!("62472927637") == "62472927637"
    assert {:error, %Error{kind: :invalid_input}} = Cnh.parse("6247292763")
    assert_raise Error, fn -> Cnh.parse!("6247292763") end
  end

  test "generate returns valid numbers" do
    for _draw <- 1..50, do: assert(Cnh.valid?(Cnh.generate()))
  end
end
