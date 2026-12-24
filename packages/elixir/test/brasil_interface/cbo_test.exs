defmodule BrasilInterface.CboTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Cbo
  alias BrasilInterface.Data.CboCbo
  alias BrasilInterface.Error

  test "accepts six digits or the printed form, with spaces anywhere" do
    assert Cbo.parse("010105") == {:ok, "010105"}
    assert Cbo.parse("0101-05") == {:ok, "010105"}
    assert Cbo.parse(" 0101 - 05 ") == {:ok, "010105"}
    assert Cbo.parse("010 105") == {:ok, "010105"}
    assert Cbo.parse!("010105\n") == "010105"
  end

  test "format gives the printed mask and does not check the list" do
    assert Cbo.format("612510") == {:ok, "6125-10"}
    assert Cbo.format!("010106") == "0101-06"
  end

  test "a dot, a hyphen off its place or another symbol is cbo.R2" do
    for value <- ["0101.05", "010-105", "01010-5", "010105-", "0101\n05"] do
      assert {:error, %Error{kind: :invalid_input, function: "cbo.parse", rule: "cbo.R2"}} =
               Cbo.parse(value)
    end
  end

  test "a wrong length or a letter is cbo.R1; a non-ASCII digit or an accent is cbo.R2" do
    for value <- ["01010", "0101050", "0101-5", "0101O5", "", "   "] do
      assert {:error, %Error{kind: :invalid_input, function: "cbo.format", rule: "cbo.R1"}} =
               Cbo.format(value)
    end

    for value <- ["０１０１０５", "010105é"] do
      assert {:error, %Error{kind: :invalid_input, function: "cbo.format", rule: "cbo.R2"}} =
               Cbo.format(value)
    end
  end

  test "the cap comes before the symbol check and counts code points before the trim" do
    astral = "\u{1F642}"
    assert Cbo.valid?("010105" <> String.duplicate(" ", 250))
    refute Cbo.valid?("010105" <> String.duplicate(" ", 251))
    assert {:error, %Error{rule: "cbo.R1"}} = Cbo.parse("." <> String.duplicate(" ", 256))
    assert {:error, %Error{rule: "cbo.R2"}} = Cbo.parse("." <> String.duplicate(astral, 129))
    assert {:error, %Error{rule: "cbo.R1"}} = Cbo.parse("." <> String.duplicate(astral, 256))
    assert {:error, %Error{rule: "cbo.R2"}} = Cbo.parse("01.A")
  end

  test "valid? is false and get is nil for a value that is not a code" do
    refute Cbo.valid?(nil)
    refute Cbo.valid?(10_105)
    assert Cbo.get(nil) == nil
    assert Cbo.get("0101.05") == nil
  end

  test "get returns the record of a code in the list" do
    assert %Cbo.Info{code: "010105", title: "Oficial general da aeronáutica"} = Cbo.get("0101-05")
    assert Cbo.get("251205").title == "Economista"
    assert Cbo.get("010106") == nil
    refute Cbo.valid?("010106")
  end

  test "the table holds 2,694 codes, each valid with its title" do
    rows = CboCbo.rows()
    assert length(rows) == 2694

    for [code, title] <- rows do
      assert Cbo.valid?(code)
      assert %Cbo.Info{code: ^code, title: ^title} = Cbo.get(code)
    end
  end

  test "the cap counts code points, not graphemes (C-NORM-8)" do
    # One grapheme of 257 code points is over the cap; 256 code points get past it to the symbol check.
    assert {:error, %Error{kind: :invalid_input, function: "cbo.parse", rule: "cbo.R1"}} =
             Cbo.parse("1" <> String.duplicate("\u0301", 256))

    assert {:error, %Error{kind: :invalid_input, function: "cbo.parse", rule: "cbo.R2"}} =
             Cbo.parse("1" <> String.duplicate("\u0301", 255))
  end
end
