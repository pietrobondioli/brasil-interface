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
    assert Shape.decimal("f", %{"v" => 13}, "v") == "13"
    assert Shape.decimal("f", %{"v" => 13.0}, "v") == "13"
    assert Shape.decimal("f", %{"v" => 13.75}, "v") == "13.75"
    assert_raise Error, fn -> Shape.decimal("f", %{"v" => 1.0e21}, "v") end
    assert_raise Error, fn -> Shape.decimal("f", %{"v" => "13.75"}, "v") end
  end
end
