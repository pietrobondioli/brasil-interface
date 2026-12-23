defmodule BrasilInterface.BrDateWordsTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.BrDate
  alias BrasilInterface.Error

  test "the bang variant returns the words, and raises the error (date.R21, R22)" do
    assert BrDate.convert_to_words!("2024-03-02") == "dois de março de dois mil e vinte e quatro"
    assert_raise Error, fn -> BrDate.convert_to_words!("2024-04-31") end
  end

  test "a value that is not valid UTF-8 is date.R21" do
    assert {:error, %Error{kind: :invalid_input, rule: "date.R21"}} =
             BrDate.convert_to_words(<<0xFF>>)
  end
end
