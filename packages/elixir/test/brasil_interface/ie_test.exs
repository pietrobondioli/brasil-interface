defmodule BrasilInterface.IeTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Error
  alias BrasilInterface.Ie

  @other_ufs ~w(AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SE TO)

  test "generate returns a valid SP commercial registration, masked with formatted: true" do
    for _draw <- 1..2000 do
      assert {:ok, value} = Ie.generate(uf: "SP")
      assert value =~ ~r/\A[0-9]{12}\z/
      assert Ie.valid?(value, "SP")

      assert {:ok, masked} = Ie.generate(uf: "sp", formatted: true)
      assert masked =~ ~r/\A[0-9]{3}\.[0-9]{3}\.[0-9]{3}\.[0-9]{3}\z/
      assert Ie.valid?(masked, "SP")
    end
  end

  test "generate without uf draws a supported UF" do
    for _draw <- 1..200 do
      assert {:ok, value} = Ie.generate()
      assert Ie.valid?(value, "SP")
    end
  end

  test "generate! without options draws a supported UF" do
    assert Ie.valid?(Ie.generate!(), "SP")
  end

  test "generate varies: 2000 draws give almost all different values" do
    values = for _draw <- 1..2000, do: Ie.generate!(uf: "SP")
    assert length(Enum.uniq(values)) > 1990
  end

  test "generate is unsupported for each of the other 26 UFs (ie.R1)" do
    for uf <- @other_ufs do
      assert {:error, %Error{} = error} = Ie.generate(uf: uf)
      assert error.kind == :unsupported
      assert error.rule == "ie.R1"
    end
  end

  test "generate! raises the same error" do
    error = assert_raise Error, fn -> Ie.generate!(uf: "MG") end
    assert error.kind == :unsupported
  end

  test "generate returns invalid_argument for a UF that is not one of the 27, and for a bad option" do
    assert {:error, %Error{} = error} = Ie.generate(uf: "XX")
    assert error.kind == :invalid_argument
    assert error.field == "uf"

    assert {:error, %Error{kind: :invalid_argument, field: "uf"}} = Ie.generate(uf: "S")
    assert {:error, %Error{kind: :invalid_argument, field: "uf"}} = Ie.generate(uf: 5)
    assert {:error, %Error{kind: :invalid_argument}} = Ie.generate(uf: "SP", formatted: "yes")

    # The option is checked before the UF: an unknown key on another UF is invalid_argument, not unsupported.
    assert {:error, %Error{kind: :invalid_argument}} = Ie.generate(uf: "RJ", nope: 1)
    assert_raise Error, fn -> Ie.generate!(uf: "XX") end
  end
end
