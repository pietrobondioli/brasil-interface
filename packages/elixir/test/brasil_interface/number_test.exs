defmodule BrasilInterface.NumberTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Error
  alias BrasilInterface.Number
  alias BrasilInterface.Text

  test "the bang variant returns the words, and raises the error" do
    assert Number.convert_to_words!("1205") == "mil duzentos e cinco"
    assert_raise Error, fn -> Number.convert_to_words!("1a") end
  end

  test "the plain function takes the default options" do
    assert {:ok, "dois"} = Number.convert_to_words("2")
  end

  test "a value that is not valid UTF-8 is number.R1, and over 256 code points is number.R2" do
    assert {:error, %Error{kind: :invalid_input, rule: "number.R1"}} =
             Number.convert_to_words(<<0xFF>>)

    long = String.duplicate("1", 257)

    assert {:error, %Error{kind: :invalid_input, rule: "number.R2"}} =
             Number.convert_to_words(long)
  end

  test "text that is not valid UTF-8 is not text (text.R5)" do
    assert {:error, %Error{kind: :invalid_input, rule: "text.R5"}} = Text.capitalize(<<0xFF>>)
    assert {:error, %Error{kind: :invalid_input, rule: "text.R5"}} = Text.remove_accents(<<0xFF>>)
  end
end
