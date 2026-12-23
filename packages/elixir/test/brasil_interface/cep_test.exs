defmodule BrasilInterface.CepTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Cep
  alias BrasilInterface.Error

  test "valid? checks the shape only and gives false for a bad value" do
    assert Cep.valid?("01311-000")
    assert Cep.valid?(" 01310.100 ")
    assert Cep.valid?("00000000")
    refute Cep.valid?("1310100")
    refute Cep.valid?("013101000")
    refute Cep.valid?("01310/100")
    refute Cep.valid?("01310-10a")
    refute Cep.valid?("０１３１０１００")
    refute Cep.valid?(nil)
    refute Cep.valid?(1_310_100)
    long = String.duplicate("0", 257)
    refute Cep.valid?(long)
  end

  test "format masks the canonical form and raises invalid_input for a bad value" do
    assert Cep.format("01310100") == {:ok, "01310-100"}
    assert Cep.format!(" 01310-100 ") == "01310-100"

    assert {:error, %Error{kind: :invalid_input, function: "cep.format", rule: "cep.R1"}} =
             Cep.format("1310100")

    assert {:error, %Error{kind: :invalid_input, rule: "cep.R1"}} = Cep.format(nil)
    assert_raise Error, fn -> Cep.format!("01310/100") end
  end

  test "an error names the rule that failed: length R1, a bad separator R2, a symbol R2, a letter R3" do
    assert {:error, %Error{kind: :invalid_input, rule: "cep.R1"}} = Cep.format("013101000")
    assert {:error, %Error{kind: :invalid_input, rule: "cep.R2"}} = Cep.format("01310/100")
    assert {:error, %Error{kind: :invalid_input, rule: "cep.R3"}} = Cep.format("01310-10a")
    assert {:error, %Error{kind: :invalid_input, rule: "cep.R2"}} = Cep.format("０１３１０１００")
  end

  test "generate returns 8 digits, masked with formatted: true" do
    for _draw <- 1..50 do
      assert Cep.valid?(Cep.generate())
      assert Cep.generate() =~ ~r/\A\d{8}\z/
      assert Cep.generate(formatted: true) =~ ~r/\A\d{5}-\d{3}\z/
    end
  end

  test "generate raises invalid_argument, with the option named, for a bad option" do
    error = assert_raise Error, fn -> Cep.generate(formatted: "yes") end

    assert error.kind == :invalid_argument
    assert error.function == "cep.generate"
    assert error.field == "formatted"
    assert is_binary(error.rule)
  end

  test "parse gives the 8 digits, and invalid_input with the rule for a bad shape" do
    assert Cep.parse(" 01310-100 ") == {:ok, "01310100"}
    assert Cep.parse!("01311.000") == "01311000"

    assert {:error, %Error{kind: :invalid_input, function: "cep.parse", rule: "cep.R1"}} =
             Cep.parse("1310100")

    assert_raise Error, fn -> Cep.parse!("01310/100") end
  end

  test "get_state gives the UF of the range; out of range and a range with no UF are errors" do
    assert Cep.get_state("01310-100") == {:ok, %Cep.State{uf: "SP"}}
    assert Cep.get_state!("01310100") == %Cep.State{uf: "SP"}

    assert {:error, %Error{kind: :invalid_input, function: "cep.getState", rule: "cep.R1"}} =
             Cep.get_state("1310100")

    assert {:error, %Error{kind: :out_of_range, rule: "cep.R21"}} = Cep.get_state("00999999")
    assert {:error, %Error{kind: :unsupported, rule: "cep.R20"}} = Cep.get_state("01000500")
    assert_raise Error, fn -> Cep.get_state!("01000500") end
  end
end
