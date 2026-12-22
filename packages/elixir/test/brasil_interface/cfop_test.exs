defmodule BrasilInterface.CfopTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Cfop
  alias BrasilInterface.Error

  test "valid? accepts the codes of the table, with the dot, without it, and with spaces at the ends" do
    assert Cfop.valid?("5.102")
    assert Cfop.valid?("5102")
    assert Cfop.valid?(" 5 102 ")
    assert Cfop.valid?("1.255")
    assert Cfop.valid?("5.949")
  end

  test "valid? rejects the group rows, the groups 4 and 9, a wrong length and a stray character" do
    refute Cfop.valid?("1.100")
    refute Cfop.valid?("5.900")
    refute Cfop.valid?("4.102")
    refute Cfop.valid?("9.102")
    refute Cfop.valid?("5.99")
    refute Cfop.valid?("5.9999")
    refute Cfop.valid?("5,102")
    refute Cfop.valid?("５.１０２")
    refute Cfop.valid?("")
  end

  test "valid? gives false, not a raise, for a value that is not text or is over 256 code points" do
    long = String.duplicate("5", 257)
    refute Cfop.valid?(nil)
    refute Cfop.valid?(5102)
    refute Cfop.valid?(long)
  end

  test "get returns the record of a code: the X.XXX form, the wording in force, the direction and the destination" do
    assert Cfop.get("1.101") == %Cfop.Info{
             code: "1.101",
             description: "Compra para industrialização ou produção rural.",
             direction: "inbound",
             destination: "state"
           }

    assert %Cfop.Info{code: "5.102", direction: "outbound", destination: "state"} =
             Cfop.get("5102")

    assert %Cfop.Info{direction: "inbound", destination: "otherStates"} = Cfop.get("2.101")
    assert %Cfop.Info{direction: "inbound", destination: "abroad"} = Cfop.get("3.101")
    assert %Cfop.Info{direction: "outbound", destination: "otherStates"} = Cfop.get("6.101")
  end

  test "get gives the wording in force of 7.667 (Ajuste SINIEF 39/25)" do
    assert Cfop.get("7.667") == %Cfop.Info{
             code: "7.667",
             description: "Saída de combustíveis ou lubrificantes a consumidor ou usuário final.",
             direction: "outbound",
             destination: "abroad"
           }
  end

  test "get gives nil for a group row, an unknown code, a malformed key and a value that is not text" do
    assert Cfop.get("1.100") == nil
    assert Cfop.get("4.102") == nil
    assert Cfop.get("5.9999") == nil
    assert Cfop.get("") == nil
    assert Cfop.get(nil) == nil
  end

  test "format gives X.XXX, and names R1 for a wrong length or a letter and R2 for another symbol" do
    assert Cfop.format("5102") == {:ok, "5.102"}
    assert Cfop.format(" 5 102 ") == {:ok, "5.102"}
    assert Cfop.format("9102") == {:ok, "9.102"}

    assert {:error, %Error{kind: :invalid_input, function: "cfop.format", rule: "cfop.R1"}} =
             Cfop.format("510")

    assert {:error, %Error{kind: :invalid_input, rule: "cfop.R1"}} = Cfop.format("5x02")
    assert {:error, %Error{kind: :invalid_input, rule: "cfop.R2"}} = Cfop.format("5,102")
    assert {:error, %Error{kind: :invalid_input, rule: "cfop.R1"}} = Cfop.format(nil)
    assert Cfop.format!("5102") == "5.102"
    assert_raise Error, fn -> Cfop.format!("510") end
  end

  test "parse gives the 4-digit canonical form and does not check the table" do
    assert Cfop.parse("5.102") == {:ok, "5102"}
    assert Cfop.parse("9.102") == {:ok, "9102"}
    assert Cfop.parse!("5.102") == "5102"

    assert {:error, %Error{kind: :invalid_input, function: "cfop.parse", rule: "cfop.R1"}} =
             Cfop.parse("5.9999")

    assert_raise Error, fn -> Cfop.parse!("5.9999") end
  end
end
