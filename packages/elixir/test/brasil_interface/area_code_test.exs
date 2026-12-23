defmodule BrasilInterface.AreaCodeTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.AreaCode
  alias BrasilInterface.AreaCode.Info
  alias BrasilInterface.Error

  test "get_by_municipality_code trims and removes spaces, and gives nil for anything else" do
    assert AreaCode.get_by_municipality_code("1100015") == "69"
    assert AreaCode.get_by_municipality_code(" 1100 015 ") == "69"
    assert AreaCode.get_by_municipality_code("5300108") == "61"
    assert AreaCode.get_by_municipality_code("0000000") == nil
    assert AreaCode.get_by_municipality_code("abc") == nil
    assert AreaCode.get_by_municipality_code(nil) == nil
  end

  test "get_info lists the UFs sorted, and raises invalid_input for a bad shape or an unknown DDD" do
    assert AreaCode.get_info(" 6 1 ") == {:ok, %Info{ddd: "61", states: ["DF", "GO"]}}
    assert AreaCode.get_info!("11") == %Info{ddd: "11", states: ["SP"]}

    assert {:error, %Error{kind: :invalid_input, rule: "areaCode.R4"}} = AreaCode.get_info("1")

    assert {:error,
            %Error{kind: :invalid_input, function: "areaCode.getInfo", rule: "areaCode.R1"}} =
             AreaCode.get_info("10")

    assert_raise Error, fn -> AreaCode.get_info!("10") end
  end

  test "list_by_state gives the DDDs of the UF, sorted; an unknown UF is invalid_argument" do
    assert AreaCode.list_by_state(" pr ") ==
             {:ok, ["41", "42", "43", "44", "45", "46", "47", "49"]}

    assert {:error, %Error{kind: :invalid_argument, field: "uf", rule: "C-NORM-9"}} =
             AreaCode.list_by_state("XX")

    assert_raise Error, fn -> AreaCode.list_by_state!("XX") end
  end
end
