defmodule BrasilInterface.CnpjTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Cnpj
  alias BrasilInterface.Error

  test "valid? accepts numeric and alphanumeric numbers, in any case" do
    assert Cnpj.valid?("12.ABC.345/01DE-35")
    assert Cnpj.valid?("12abc34501de35")
    assert Cnpj.valid?("11.222.333/0001-81")
    refute Cnpj.valid?("12ABC34501DE3")
    refute Cnpj.valid?("12ABC34501DEA5")
  end

  test "format and parse" do
    assert Cnpj.format("12abc34501de35") == {:ok, "12.ABC.345/01DE-35"}
    assert Cnpj.format!("12abc34501de35") == "12.ABC.345/01DE-35"
    assert Cnpj.parse("12.ABC.345/01DE-35") == {:ok, "12ABC34501DE35"}
    assert Cnpj.parse!("12.ABC.345/01DE-35") == "12ABC34501DE35"
    assert {:error, %Error{kind: :invalid_input}} = Cnpj.format("1234")
    assert_raise Error, fn -> Cnpj.format!("1234") end
    assert_raise Error, fn -> Cnpj.parse!("1234") end
  end

  test "generate returns valid values, masked with formatted: true" do
    for _draw <- 1..50 do
      value = Cnpj.generate()
      masked = Cnpj.generate(formatted: true)
      assert Cnpj.valid?(value)
      assert Cnpj.valid?(masked)
    end
  end
end
