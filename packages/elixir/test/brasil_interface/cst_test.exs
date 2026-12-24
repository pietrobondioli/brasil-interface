defmodule BrasilInterface.CstTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Cst

  test "valid? accepts an origin from 0 to 8 with a Table B code in force" do
    for value <- ~w(000 102 590 500 051 090 040 041 015 053 061 070) do
      assert Cst.valid?(value)
    end

    assert Cst.valid?(" 590 ")
  end

  test "valid? rejects the revoked codes, a code outside Table B, an origin of 9, and a wrong shape" do
    for value <- ~w(012 013 052 072 074 101 900 930 00 0000 A00 0A0) ++ ["0.00", ""] do
      refute Cst.valid?(value)
    end
  end

  test "valid? gives false, not a raise, for a value that is not text" do
    refute Cst.valid?(nil)
    refute Cst.valid?(590)
  end
end
