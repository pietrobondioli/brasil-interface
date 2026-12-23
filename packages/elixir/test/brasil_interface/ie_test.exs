defmodule BrasilInterface.IeTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Error
  alias BrasilInterface.Ie

  @other_ufs ~w(AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SE TO)

  test "generate returns a valid SP commercial registration, masked with formatted: true" do
    for _draw <- 1..2000 do
      value = Ie.generate("SP")
      assert value =~ ~r/\A[0-9]{12}\z/
      assert Ie.valid?(value, "SP")

      masked = Ie.generate("sp", formatted: true)
      assert masked =~ ~r/\A[0-9]{3}\.[0-9]{3}\.[0-9]{3}\.[0-9]{3}\z/
      assert Ie.valid?(masked, "SP")
    end
  end

  test "generate is unsupported for each of the other 26 UFs (ie.R1)" do
    for uf <- @other_ufs do
      error = assert_raise Error, fn -> Ie.generate(uf) end
      assert error.kind == :unsupported
      assert error.rule == "ie.R1"
    end
  end

  test "generate raises invalid_argument for a UF that is not one of the 27, and for a bad option" do
    error = assert_raise Error, fn -> Ie.generate("XX") end
    assert error.kind == :invalid_argument
    assert error.field == "uf"

    assert_raise Error, fn -> Ie.generate("S") end
    assert_raise Error, fn -> Ie.generate("SP", formatted: "yes") end

    # The option is checked before the UF: an unknown key on another UF is invalid_argument, not unsupported.
    bad_option = assert_raise Error, fn -> Ie.generate("RJ", nope: 1) end
    assert bad_option.kind == :invalid_argument
  end
end
