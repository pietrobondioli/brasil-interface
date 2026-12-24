defmodule BrasilInterface.CpfTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Cpf
  alias BrasilInterface.Error

  test "valid? checks both digits and rejects all-same digits" do
    assert Cpf.valid?("886.771.867-35")
    assert Cpf.valid?(" 186 515 909 38 ")
    refute Cpf.valid?("172.868.097-26")
    refute Cpf.valid?("11111111111")
    refute Cpf.valid?(61_200_000_030)
  end

  test "format masks the value and obfuscates on request" do
    assert Cpf.format("17286809725") == {:ok, "172.868.097-25"}
    assert Cpf.format("17286809725", obfuscate: true) == {:ok, "***.868.097-**"}
    assert Cpf.format!("17286809725") == "172.868.097-25"
    assert_raise Error, fn -> Cpf.format!("1") end
  end

  test "format and parse check shape only" do
    assert Cpf.parse("172.868.097-26") == {:ok, "17286809726"}
    assert Cpf.parse!("172.868.097-26") == "17286809726"
    assert {:error, %Error{kind: :invalid_input, function: "cpf.parse"}} = Cpf.parse("1728680972")
    assert_raise Error, fn -> Cpf.parse!("1728680972") end
  end

  test "a bad option is invalid_argument" do
    assert {:error, %Error{kind: :invalid_argument, function: "cpf.format"}} =
             Cpf.format("17286809725", obfuscate: "yes")

    assert {:error, %Error{kind: :invalid_argument}} = Cpf.format("17286809725", mode: :strict)

    assert {:error, %Error{kind: :invalid_argument}} =
             Cpf.format("17286809725", %{obfuscate: true})

    assert_raise Error, fn -> Cpf.generate(formatted: 1) end
  end

  test "get_info returns the fiscal region and needs a valid value" do
    assert {:ok, %Cpf.Info{fiscal_region: "1", states: ["DF", "GO", "MS", "MT", "TO"]}} =
             Cpf.get_info("00000000191")

    assert %Cpf.Info{fiscal_region: "1"} = Cpf.get_info!("00000000191")

    assert {:error, %Error{kind: :invalid_check_digit, rule: "cpf.R4"}} =
             Cpf.get_info("17286809726")

    assert {:error, %Error{kind: :invalid_check_digit, rule: "cpf.R3"}} =
             Cpf.get_info("91642478735")

    assert {:error, %Error{kind: :invalid_input}} = Cpf.get_info("11111111111")
    assert_raise Error, fn -> Cpf.get_info!("17286809726") end
  end

  test "generate returns valid values, masked with formatted: true" do
    for _draw <- 1..50 do
      assert Cpf.valid?(Cpf.generate())
      assert Cpf.generate(formatted: true) =~ ~r/\A\d{3}\.\d{3}\.\d{3}-\d{2}\z/
    end
  end
end
