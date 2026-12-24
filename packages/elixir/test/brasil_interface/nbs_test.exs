defmodule BrasilInterface.NbsTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Error
  alias BrasilInterface.Nbs
  alias BrasilInterface.Registry

  test "valid? accepts the codes of the table, with the dots, without them, and with spaces" do
    assert Nbs.valid?("1.0101.11.00")
    assert Nbs.valid?("101011100")
    assert Nbs.valid?(" 1 0101.11.00\n")
    assert Nbs.valid?("1.0101..11.00")
  end

  test "valid? rejects a heading row, a code outside the table, a disputed code and a wrong shape" do
    refute Nbs.valid?("1.0101.2")
    refute Nbs.valid?("1.0101.99.00")
    refute Nbs.valid?("1.0402.11.10")
    refute Nbs.valid?("1.0402.11.11")
    refute Nbs.valid?("2.0101.11.00")
    refute Nbs.valid?("1.0101.11")
    refute Nbs.valid?("1-0101-11-00")
    refute Nbs.valid?("１.0101.11.00")
    refute Nbs.valid?("")
  end

  test "valid? gives false, not a raise, for a value that is not text or is over 256 code points" do
    long = String.duplicate("1", 257)
    refute Nbs.valid?(nil)
    refute Nbs.valid?(101_011_100)
    refute Nbs.valid?(long)
  end

  test "get returns the record of a code: the code and the title printed on its row" do
    assert Nbs.get("1.0101.11.00") == %Nbs.Info{
             code: "101011100",
             title: "Serviços de construção de edificações residenciais de um e dois pavimentos"
           }

    assert %Nbs.Info{
             title:
               "Serviços de instalação de maquinários, equipamentos, instrumentos e aparelhos médico-hospitalares, óticos e de precisão"
           } = Nbs.get("1.2003.24.00")
  end

  test "get gives nil for a heading row, a disputed code, a wrong shape and a value that is not text" do
    assert Nbs.get("1.0101.2") == nil
    assert Nbs.get("1.0402.11.90") == nil
    assert Nbs.get("2.0101.11.00") == nil
    assert Nbs.get("") == nil
    assert Nbs.get(nil) == nil
  end

  test "format gives N.NNNN.NN.NN, and names R1 for a value of the wrong shape" do
    assert Nbs.format("101011100") == {:ok, "1.0101.11.00"}
    assert Nbs.format(" 1.0101.11.00 ") == {:ok, "1.0101.11.00"}
    assert Nbs.format("1.0402.11.10") == {:ok, "1.0402.11.10"}

    assert {:error, %Error{kind: :invalid_input, function: "nbs.format", rule: "nbs.R1"}} =
             Nbs.format("1.0101.11")

    assert {:error, %Error{kind: :invalid_input, rule: "nbs.R1"}} = Nbs.format("2.0101.11.00")
    assert {:error, %Error{kind: :invalid_input, rule: "nbs.R1"}} = Nbs.format(nil)
    assert Nbs.format!("101011100") == "1.0101.11.00"
    assert_raise Error, fn -> Nbs.format!("1.0101.11") end
  end

  test "parse gives the nine-digit canonical form and does not check the table" do
    assert Nbs.parse("1.0101.11.00") == {:ok, "101011100"}
    assert Nbs.parse("1.0402.11.10") == {:ok, "104021110"}
    assert Nbs.parse!("1.0101.11.00") == "101011100"

    assert {:error, %Error{kind: :invalid_input, function: "nbs.parse", rule: "nbs.R1"}} =
             Nbs.parse("2.0101.11.00")

    assert_raise Error, fn -> Nbs.parse!("2.0101.11.00") end
  end

  test "registry: nbs.isValid, nbs.format, nbs.parse and nbs.get call their domain" do
    checks = [
      {"nbs.isValid", ["1.0101.11.00"], Nbs.valid?("1.0101.11.00")},
      {"nbs.format", ["101011100"], Nbs.format("101011100")},
      {"nbs.parse", ["1.0101.11.00"], Nbs.parse("1.0101.11.00")},
      {"nbs.get", ["1.0101.11.00"], Nbs.get("1.0101.11.00")}
    ]

    for {id, args, expected} <- checks do
      assert {:ok, {call, _params, []}} = Registry.fetch(id)
      assert call.(args, []) == expected, id
    end

    assert Registry.fetch("nbs.nope") == :error
  end
end
