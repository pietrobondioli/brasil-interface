defmodule BrasilInterface.RenavamTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Renavam

  test "valid? accepts 11 digits and pads a 9-digit code with 00" do
    assert Renavam.valid?("63977791104")
    assert Renavam.valid?("123456789")
    refute Renavam.valid?("639777911")
    refute Renavam.valid?("63977791105")
    refute Renavam.valid?("6397779110")
  end

  test "generate returns valid numbers of 11 digits" do
    for _draw <- 1..50 do
      value = Renavam.generate()
      assert byte_size(value) == 11
      assert Renavam.valid?(value)
    end
  end
end
