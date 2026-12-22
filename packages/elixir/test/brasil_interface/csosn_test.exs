defmodule BrasilInterface.CsosnTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Csosn

  test "valid? accepts the 10 codes of Annex III-A, with spaces at the ends" do
    for value <- ~w(101 102 103 201 202 203 300 400 500 900) do
      assert Csosn.valid?(value)
    end

    assert Csosn.valid?(" 101 ")
  end

  test "valid? rejects another code, a wrong length, a letter, a space inside and an empty string" do
    for value <- ~w(104 000 012 1001 10 A01) ++ ["1 01", ""] do
      refute Csosn.valid?(value)
    end
  end

  test "valid? gives false, not a raise, for a value that is not text" do
    refute Csosn.valid?(nil)
    refute Csosn.valid?(101)
  end
end
