defmodule BrasilInterface.StateTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Error
  alias BrasilInterface.State
  alias BrasilInterface.State.Info
  alias BrasilInterface.State.Region

  test "get_by_ibge_code gives the UF for a 2-digit code, and none for any other key" do
    assert %Info{ibge_code: "35", uf: "SP", name: "São Paulo", region: "SE"} =
             State.get_by_ibge_code("35")

    assert %Info{uf: "RO"} = State.get_by_ibge_code(" 11 ")
    assert State.get_by_ibge_code("99") == nil
    assert State.get_by_ibge_code("003") == nil
    assert State.get_by_ibge_code("SP") == nil
    assert State.get_by_ibge_code(nil) == nil
  end

  test "get_name_by_code gives the name, and none for an unknown code" do
    assert State.get_name_by_code("53") == "Distrito Federal"
    assert State.get_name_by_code("3") == nil
    assert State.get_name_by_code("99") == nil
  end

  test "get_code_by_name folds accents, case and spaces, and never matches a part of a name" do
    assert State.get_code_by_name("  SAO   paulo ") == "35"
    assert State.get_code_by_name("Maranhao") == "21"
    assert State.get_code_by_name("Par") == nil
    assert State.get_code_by_name("") == nil
    assert State.get_code_by_name(nil) == nil
    long = String.duplicate("a", 257)
    assert State.get_code_by_name(long) == nil
  end

  test "get_timezone gives the offset of a UF in any case, and raises for AM and an unknown UF" do
    assert State.get_timezone("sp") == {:ok, "-03:00"}
    assert State.get_timezone(" ms ") == {:ok, "-04:00"}
    assert State.get_timezone!("AC") == "-05:00"

    assert {:error, %Error{kind: :unsupported, function: "state.getTimezone", rule: "state.R11"}} =
             State.get_timezone("AM")

    assert {:error, %Error{kind: :invalid_argument, field: "uf"}} = State.get_timezone("XX")
    assert_raise Error, fn -> State.get_timezone!("AM") end
    assert_raise Error, fn -> State.get_timezone!(nil) end
  end

  test "get_capital gives the capital of a UF, AM included, and invalid_argument for an unknown UF" do
    assert State.get_capital("SP") == {:ok, "São Paulo"}
    assert State.get_capital(" df ") == {:ok, "Brasília"}
    assert State.get_capital("AC") == {:ok, "Rio Branco"}
    assert State.get_capital("AM") == {:ok, "Manaus"}
    assert State.get_capital!("am") == "Manaus"

    assert {:error,
            %Error{
              kind: :invalid_argument,
              function: "state.getCapital",
              field: "uf",
              rule: "state.R5"
            }} =
             State.get_capital("XX")

    assert_raise Error, fn -> State.get_capital!("XX") end
  end

  test "a uf or region that is not text is invalid_argument, named by its field" do
    for value <- [nil, 5, ["SP"]] do
      assert {:error, %Error{kind: :invalid_argument, field: "uf", rule: "state.R5"}} =
               State.get_timezone(value)

      assert {:error, %Error{kind: :invalid_argument, field: "region", rule: "state.R6"}} =
               State.list_by_region(value)
    end

    assert_raise Error, fn -> State.list_by_region!(nil) end
  end

  test "the 256 code point cap does not apply to a region or uf, and an over-cap key is none" do
    padding = String.duplicate(" ", 300)

    assert {:ok, states} = State.list_by_region("N" <> padding)
    assert length(states) == 7
    assert State.get_timezone("SP" <> padding) == {:ok, "-03:00"}
    assert State.get_by_ibge_code("35" <> padding) == nil
  end

  test "list gives the 27 UFs in IBGE code order" do
    states = State.list()

    assert length(states) == 27
    assert %Info{ibge_code: "11", uf: "RO"} = hd(states)
    assert %Info{ibge_code: "53", uf: "DF"} = List.last(states)
  end

  test "list_by_region gives the UFs of a region, and an unknown region is invalid_argument" do
    assert {:ok, [%Info{uf: "MG"}, %Info{uf: "ES"}, %Info{uf: "RJ"}, %Info{uf: "SP"}]} =
             State.list_by_region(" se ")

    assert {:error, %Error{kind: :invalid_argument, field: "region", rule: "state.R6"}} =
             State.list_by_region("X")

    assert {:error, %Error{kind: :invalid_argument, field: "region"}} =
             State.list_by_region(nil)

    assert length(State.list_by_region!("CO")) == 4
    assert_raise Error, fn -> State.list_by_region!("ÑE") end
  end

  test "get_regions gives the five regions by code" do
    assert [
             %Region{code: "CO", name: "Centro-Oeste"},
             %Region{code: "N", name: "Norte"},
             %Region{code: "NE", name: "Nordeste"},
             %Region{code: "S", name: "Sul"},
             %Region{code: "SE", name: "Sudeste"}
           ] = State.get_regions()
  end
end
