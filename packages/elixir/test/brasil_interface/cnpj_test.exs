defmodule BrasilInterface.CnpjTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.{Cnpj, Error}

  test "valid? accepts numeric and alphanumeric numbers, in any case" do
    assert Cnpj.valid?("12.ABC.345/01DE-35")
    assert Cnpj.valid?("12abc34501de35")
    assert Cnpj.valid?("11.222.333/0001-81")
    refute Cnpj.valid?("12ABC34501DE3")
    refute Cnpj.valid?("12ABC34501DEA5")
  end

  test "format and parse" do
    assert Cnpj.format("12abc34501de35") == {:ok, "12.ABC.345/01DE-35"}
    assert Cnpj.parse("12.ABC.345/01DE-35") == {:ok, "12ABC34501DE35"}
    assert {:error, %Error{kind: :invalid_input}} = Cnpj.format("1234")
  end

  test "generate returns valid values, masked with formatted: true" do
    for _ <- 1..50 do
      assert Cnpj.valid?(Cnpj.generate())
      assert Cnpj.valid?(Cnpj.generate(formatted: true))
    end
  end
end
