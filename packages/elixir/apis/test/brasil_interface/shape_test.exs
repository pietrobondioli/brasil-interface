defmodule BrasilInterface.Apis.ShapeTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Apis.Error
  alias BrasilInterface.Apis.Shape

  test "a nullable number is nil for null, the number for a whole number, and upstream otherwise" do
    assert Shape.optional_int("f", %{"k" => nil}, "k") == nil
    assert Shape.optional_int("f", %{"k" => 7}, "k") == 7
    assert_raise Error, fn -> Shape.optional_int("f", %{"k" => "7"}, "k") end
  end

  test "a nullable text is nil for null, and upstream for a number" do
    assert Shape.optional_text("f", %{"k" => nil}, "k") == nil
    assert Shape.optional_text("f", %{"k" => "a"}, "k") == "a"
    assert_raise Error, fn -> Shape.optional_text("f", %{"k" => 1}, "k") end
  end

  test "a JSON number is short decimal text, with no exponent, and anything else is upstream" do
    number = fn text -> %{"\u0001" => text} end
    assert Shape.decimal("f", %{"v" => number.("13")}, "v") == "13"
    assert Shape.decimal("f", %{"v" => number.("13.0")}, "v") == "13"
    assert Shape.decimal("f", %{"v" => number.("13.50")}, "v") == "13.5"
    assert Shape.decimal("f", %{"v" => number.("0.0000001")}, "v") == "0.0000001"
    assert_raise Error, fn -> Shape.decimal("f", %{"v" => number.("1e-3")}, "v") end
    assert_raise Error, fn -> Shape.decimal("f", %{"v" => "13.75"}, "v") end
    assert_raise Error, fn -> Shape.decimal("f", %{"v" => %{"\u0001" => "1", "x" => 2}}, "v") end
  end

  test "a long run of zeros is trimmed at the end only, in linear time" do
    zeros = String.duplicate("0", 100_000)
    assert Shape.decimal("f", %{"v" => %{"\u0001" => "2." <> zeros}}, "v") == "2"

    assert Shape.decimal("f", %{"v" => %{"\u0001" => "2." <> zeros <> "1"}}, "v") ==
             "2." <> zeros <> "1"
  end
end
