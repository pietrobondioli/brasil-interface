defmodule BrasilInterface.MunicipalityTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Error
  alias BrasilInterface.Municipality
  alias BrasilInterface.Municipality.Info

  test "list has every municipality, in code order" do
    all = Municipality.list()

    assert length(all) == 5571
    assert hd(all) == %Info{code: "1100015", name: "Alta Floresta D'Oeste", uf: "RO"}
    assert List.last(all) == %Info{code: "5300108", name: "Brasília", uf: "DF"}
  end

  test "list_by_area_code gives the municipalities of the DDD, sorted by code" do
    assert {:ok, rows} = Municipality.list_by_area_code(" 61 ")
    assert rows != []
    assert Enum.all?(rows, &(&1.uf in ["DF", "GO"]))
    assert Municipality.list_by_area_code!("61") == rows
  end

  test "list_by_area_code is invalid_input for a bad shape or an unknown DDD" do
    for value <- ["1", "6 1", "10"] do
      assert {:error, %Error{kind: :invalid_input, rule: "municipality.R11"}} =
               Municipality.list_by_area_code(value)
    end

    assert_raise Error, fn -> Municipality.list_by_area_code!("10") end
  end

  test "the registry runs municipality.list, which no shared case calls" do
    assert {:ok, {call, _params, []}} = BrasilInterface.Registry.fetch("municipality.list")
    assert length(call.([], [])) == 5571
  end
end
