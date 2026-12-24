defmodule BrasilInterface.CpfTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Cpf
  alias BrasilInterface.Error

  test "valid? checks both digits and rejects all-same digits" do
    assert Cpf.valid?("590.238.147-97")
    assert Cpf.valid?(" 280 012 389 38 ")
    refute Cpf.valid?("724.245.617-71")
    refute Cpf.valid?("11111111111")
    refute Cpf.valid?(52_998_224_725)
  end

  test "format masks the value and obfuscates on request" do
    assert Cpf.format("72424561770") == {:ok, "724.245.617-70"}
    assert Cpf.format("72424561770", obfuscate: true) == {:ok, "***.245.617-**"}
    assert Cpf.format!("72424561770") == "724.245.617-70"
    assert_raise Error, fn -> Cpf.format!("1") end
  end

  test "format and parse check shape only" do
    assert Cpf.parse("724.245.617-71") == {:ok, "72424561771"}
    assert Cpf.parse!("724.245.617-71") == "72424561771"
    assert {:error, %Error{kind: :invalid_input, function: "cpf.parse"}} = Cpf.parse("7242456172")
    assert_raise Error, fn -> Cpf.parse!("7242456172") end
  end

  test "a bad option is invalid_argument" do
    assert {:error, %Error{kind: :invalid_argument, function: "cpf.format"}} =
             Cpf.format("72424561770", obfuscate: "yes")

    assert {:error, %Error{kind: :invalid_argument}} = Cpf.format("72424561770", mode: :strict)

    assert {:error, %Error{kind: :invalid_argument}} =
             Cpf.format("72424561770", %{obfuscate: true})

    assert_raise Error, fn -> Cpf.generate(formatted: 1) end
  end

  test "get_info returns the fiscal region and needs a valid value" do
    assert {:ok, %Cpf.Info{fiscal_region: "1", states: ["DF", "GO", "MS", "MT", "TO"]}} =
             Cpf.get_info("00000000191")

    assert %Cpf.Info{fiscal_region: "1"} = Cpf.get_info!("00000000191")

    assert {:error, %Error{kind: :invalid_check_digit, rule: "cpf.R4"}} =
             Cpf.get_info("72424561771")

    assert {:error, %Error{kind: :invalid_check_digit, rule: "cpf.R3"}} =
             Cpf.get_info("72424561735")

    assert {:error, %Error{kind: :invalid_input}} = Cpf.get_info("11111111111")
    assert_raise Error, fn -> Cpf.get_info!("72424561771") end
  end

  test "generate returns valid values, masked with formatted: true" do
    for _draw <- 1..50 do
      assert Cpf.valid?(Cpf.generate())
      assert Cpf.generate(formatted: true) =~ ~r/\A\d{3}\.\d{3}\.\d{3}-\d{2}\z/
    end
  end
end
