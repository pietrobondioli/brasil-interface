defmodule BrasilInterface.CnhTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Cnh
  alias BrasilInterface.Error

  test "valid? uses the dsc step for the second check digit" do
    assert Cnh.valid?("52361898337")
    assert Cnh.valid?("00000018200")
    refute Cnh.valid?("52361898338")
    refute Cnh.valid?("11111111111")
  end

  test "parse checks shape only" do
    assert Cnh.parse("523 618 983 37") == {:ok, "52361898337"}
    assert Cnh.parse!("52361898337") == "52361898337"
    assert {:error, %Error{kind: :invalid_input}} = Cnh.parse("5236189833")
    assert_raise Error, fn -> Cnh.parse!("5236189833") end
  end

  test "generate returns valid numbers" do
    for _draw <- 1..50, do: assert(Cnh.valid?(Cnh.generate()))
  end
end
