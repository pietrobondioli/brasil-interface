defmodule BrasilInterface.CnaeTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Cnae
  alias BrasilInterface.Error

  @cap_ok "4929902" <> String.duplicate(" ", 249)

  test "valid? accepts seven digits or the printed form, with spaces anywhere" do
    assert Cnae.valid?("4929902")
    assert Cnae.valid?("4929-9/02")
    assert Cnae.valid?(" 4929902 ")
    assert Cnae.valid?("49 29902")
    assert Cnae.valid?("4929 -9/ 02")
    assert Cnae.valid?("9700500")
    assert Cnae.valid?(@cap_ok)
  end

  test "valid? rejects a code outside the table, a wrong count and a stray character" do
    refute Cnae.valid?("0111300")
    refute Cnae.valid?("0000000")
    refute Cnae.valid?("")
    refute Cnae.valid?("   ")
    refute Cnae.valid?("492990")
    refute Cnae.valid?("49299022")
    refute Cnae.valid?("49.29902")
    refute Cnae.valid?("4929-9-02")
    refute Cnae.valid?("4929-9/0")
    refute Cnae.valid?("4929x02")
    refute Cnae.valid?("４９２９９０２")
    refute Cnae.valid?("4929\n902")
    refute Cnae.valid?("4929.9x2")
    refute Cnae.valid?(@cap_ok <> " ")
  end

  test "valid? gives false, not a raise, for a value that is not text or is over 256 code points" do
    refute Cnae.valid?(nil)
    refute Cnae.valid?(4_929_902)
    long = String.duplicate("4", 257)
    refute Cnae.valid?(long)
  end

  test "get returns the record as the source serves it" do
    assert Cnae.get("4929-9/02") == %Cnae.Info{
             code: "4929902",
             description:
               "TRANSPORTE RODOVIÁRIO COLETIVO DE PASSAGEIROS, SOB REGIME DE FRETAMENTO, " <>
                 "INTERMUNICIPAL, INTERESTADUAL E INTERNACIONAL"
           }

    assert %Cnae.Info{code: "4929902"} = Cnae.get(@cap_ok)
  end

  test "get keeps the trailing space of a description as served" do
    assert %Cnae.Info{
             description:
               "BARES E OUTROS ESTABELECIMENTOS ESPECIALIZADOS EM SERVIR BEBIDAS, COM ENTRETENIMENTO "
           } = Cnae.get("5611205")
  end

  test "get gives nil for a code outside the table and for a malformed value" do
    assert Cnae.get("0111300") == nil
    assert Cnae.get("49.29902") == nil
    assert Cnae.get("4929x02") == nil
    assert Cnae.get("") == nil
    assert Cnae.get(nil) == nil
  end

  test "format gives NNNN-N/NN, and parse gives the seven digits" do
    assert Cnae.format("4929902") == {:ok, "4929-9/02"}
    assert Cnae.format("4929-9/02") == {:ok, "4929-9/02"}
    assert Cnae.format("0000000") == {:ok, "0000-0/00"}
    assert Cnae.format(@cap_ok) == {:ok, "4929-9/02"}
    assert Cnae.parse("4929-9/02") == {:ok, "4929902"}
    assert Cnae.parse("\u00A04929 902\u00A0") == {:ok, "4929902"}
    assert Cnae.format!("4929902") == "4929-9/02"
    assert Cnae.parse!("4929-9/02") == "4929902"
    assert_raise Error, fn -> Cnae.format!("492990") end
    assert_raise Error, fn -> Cnae.parse!("492990") end
  end

  test "names the rule a bad value breaks, in the order of R6" do
    for {value, rule} <- [
          {"49.29902", "cnae.R3"},
          {"49.29-9-02", "cnae.R3"},
          {"4929-9-02", "cnae.R3"},
          {"4929-9/0", "cnae.R3"},
          {"4929_902", "cnae.R3"},
          {"4929x02", "cnae.R1"},
          {"4929É02", "cnae.R1"},
          {"４９２９９０２", "cnae.R1"},
          {"4929\n902", "cnae.R1"},
          {"492990", "cnae.R1"},
          {"", "cnae.R1"},
          {@cap_ok <> " ", "cnae.R1"},
          {nil, "cnae.R1"}
        ] do
      assert {:error, %Error{kind: :invalid_input, function: "cnae.parse", rule: ^rule}} =
               Cnae.parse(value)

      assert {:error, %Error{kind: :invalid_input, function: "cnae.format", rule: ^rule}} =
               Cnae.format(value)
    end
  end
end
