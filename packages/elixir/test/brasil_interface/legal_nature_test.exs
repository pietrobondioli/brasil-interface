defmodule BrasilInterface.LegalNatureTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Error
  alias BrasilInterface.LegalNature
  alias BrasilInterface.LegalNature.Info

  test "valid? accepts a code with or without the hyphen, and spaces at the ends and inside" do
    assert LegalNature.valid?("206-2")
    assert LegalNature.valid?("2062")
    assert LegalNature.valid?(" 2 06-2 ")
    assert LegalNature.valid?("\u00A02062\u3000")
  end

  test "valid? counts the 256 code points before the trim" do
    assert LegalNature.valid?("2062" <> String.duplicate(" ", 252))
    refute LegalNature.valid?(String.duplicate(" ", 253) <> "2062")
  end

  test "valid? rejects codes outside the table and wrong shapes" do
    for v <- [
          "1000",
          "0000",
          "2062x",
          "206.2",
          "206-",
          "20622",
          "206",
          "２０６２",
          "2\n062",
          "",
          "2_062"
        ] do
      refute LegalNature.valid?(v), inspect(v)
      assert LegalNature.get(v) == nil, inspect(v)
    end
  end

  test "valid? gives false, not a raise, for a value that is not text or is over the cap" do
    refute LegalNature.valid?(nil)
    refute LegalNature.valid?(2062)
    over = String.duplicate("2062", 65)
    refute LegalNature.valid?(over)
  end

  test "get gives the record and the category of a code" do
    assert %Info{code: "2062", description: "Sociedade Empresária Limitada", category: "2"} =
             LegalNature.get("2062")

    assert %Info{code: "1015"} = LegalNature.get("101-5")
  end

  test "get_description is nil outside the table" do
    assert LegalNature.get_description("206") == nil
    assert LegalNature.get_description(nil) == nil
    assert LegalNature.get_description("206-2") == "Sociedade Empresária Limitada"
  end

  test "format prints the hyphen and checks only the shape" do
    assert LegalNature.format("2062") == {:ok, "206-2"}
    assert LegalNature.format("1000") == {:ok, "100-0"}
    assert LegalNature.format!("2062") == "206-2"

    assert {:error,
            %Error{kind: :invalid_input, function: "legalNature.format", rule: "legalNature.R8"}} =
             LegalNature.format("206.2")

    assert {:error, %Error{rule: "legalNature.R8"}} = LegalNature.format(nil)

    long = String.duplicate("2", 257)
    assert {:error, %Error{rule: "legalNature.R8"}} = LegalNature.format(long)

    assert_raise Error, fn -> LegalNature.format!("206.2") end
  end

  test "parse gives the four digits and names R8 for a wrong shape" do
    assert LegalNature.parse("206-2") == {:ok, "2062"}
    assert LegalNature.parse!("206-2") == "2062"

    assert {:error, %Error{function: "legalNature.parse", rule: "legalNature.R8"}} =
             LegalNature.parse("20622")

    assert_raise Error, fn -> LegalNature.parse!("20622") end
  end

  test "generate gives one code of the table" do
    for _attempt <- 1..20, do: assert(LegalNature.valid?(LegalNature.generate()))
  end

  test "list gives the 92 records in code order" do
    codes = Enum.map(LegalNature.list(), & &1.code)
    assert length(codes) == 92
    assert codes == Enum.sort(codes)
  end

  test "list_by_category gives one category and trims it" do
    assert {:ok, ones} = LegalNature.list_by_category("1")
    assert length(ones) == 32
    assert {:ok, fours} = LegalNature.list_by_category(" 4 ")
    assert length(fours) == 6
    assert {:ok, padded} = LegalNature.list_by_category(String.duplicate(" ", 256) <> "1")
    assert length(padded) == 32
    assert {:ok, fives} = LegalNature.list_by_category("5")
    assert Enum.all?(fives, &(&1.category == "5"))
  end

  test "list_by_category! gives the records, and raises for a category outside 1 to 5" do
    assert length(LegalNature.list_by_category!(" 4 ")) == 6
    assert_raise Error, fn -> LegalNature.list_by_category!("6") end
  end

  test "list_by_category rejects anything that is not 1 to 5 as invalid_argument naming category" do
    for v <- [nil, "0", "6", "", "15", "1.0", "\u0661"] do
      assert {:error,
              %Error{
                kind: :invalid_argument,
                function: "legalNature.listByCategory",
                rule: "legalNature.R10",
                field: "category"
              }} = LegalNature.list_by_category(v),
             inspect(v)
    end
  end
end
