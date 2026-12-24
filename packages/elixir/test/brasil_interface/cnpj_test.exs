defmodule BrasilInterface.CnpjTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Cnpj
  alias BrasilInterface.Error

  test "valid? accepts numeric and alphanumeric numbers, in any case" do
    assert Cnpj.valid?("12.ABC.345/01DE-35")
    assert Cnpj.valid?("12abc34501de35")
    assert Cnpj.valid?("82.694.276/0001-81")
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

  test "get_info splits the root, branch and check digits" do
    assert {:ok, %Cnpj.Info{root: "82694276", branch: "0001", check_digits: "81"}} =
             Cnpj.get_info("82.694.276/0001-81")

    assert %Cnpj.Info{root: "12ABC345", branch: "01DE", check_digits: "35"} =
             Cnpj.get_info!("12abc34501de35")
  end

  test "get_info names R5 for a wrong first check digit and R6 for a wrong second" do
    assert {:error, %Error{kind: :invalid_check_digit, function: "cnpj.getInfo", rule: "cnpj.R5"}} =
             Cnpj.get_info("82694276000191")

    assert {:error, %Error{kind: :invalid_check_digit, rule: "cnpj.R6"}} =
             Cnpj.get_info("82694276000182")

    assert_raise Error, fn -> Cnpj.get_info!("82694276000182") end
  end

  test "get_info checks the shape first, with rule R1" do
    assert {:error, %Error{kind: :invalid_input, rule: "cnpj.R1"}} =
             Cnpj.get_info("8269427600018")
  end
end
