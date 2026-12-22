defmodule BrasilInterface.Cid10Test do
  use ExUnit.Case, async: true

  alias BrasilInterface.Cid10
  alias BrasilInterface.Error

  test "valid? accepts a code of the list, with or without the dot, in any case" do
    assert Cid10.valid?("A00.0")
    assert Cid10.valid?("A000")
    assert Cid10.valid?(" a00.0 ")
    assert Cid10.valid?("U80.1")
    assert Cid10.valid?("A09")
    assert Cid10.valid?("B99")
  end

  test "valid? is false for a code not in the list or of the wrong shape" do
    refute Cid10.valid?("A00")
    refute Cid10.valid?("U80")
    refute Cid10.valid?("A.00")
    refute Cid10.valid?("1A00")
    refute Cid10.valid?("A0O.0")
    refute Cid10.valid?("Ａ00.0")
    refute Cid10.valid?("")
    refute Cid10.valid?(nil)
  end

  test "format gives AAA.D for four characters and AAA for three" do
    assert Cid10.format("A00.0") == {:ok, "A00.0"}
    assert Cid10.format("a000") == {:ok, "A00.0"}
    assert Cid10.format("A.09") == {:ok, "A09"}
    assert Cid10.format!("A00") == "A00"
  end

  test "parse gives the canonical form with no dot" do
    assert Cid10.parse("A00.0") == {:ok, "A000"}
    assert Cid10.parse!(" U80.1 ") == "U801"
    assert Cid10.parse("a09") == {:ok, "A09"}
  end

  test "a misplaced letter or digit is cid10.R1, a symbol is cid10.R2" do
    assert {:error, %Error{kind: :invalid_input, function: "cid10.format", rule: "cid10.R1"}} =
             Cid10.format("A0000")

    assert {:error, %Error{rule: "cid10.R1"}} = Cid10.parse("A0O.0")
    assert {:error, %Error{rule: "cid10.R2"}} = Cid10.format("A!00")
    assert {:error, %Error{rule: "cid10.R2"}} = Cid10.parse("A\u00A700")
  end

  test "a superscript two is a number, so cid10.R1" do
    assert {:error, %Error{rule: "cid10.R1"}} = Cid10.parse("A\u00B200")
  end

  test "a value over the cap is cid10.R1" do
    assert {:error, %Error{rule: "cid10.R1"}} = Cid10.format("A" <> String.duplicate("0", 300))
  end

  test "get returns the record, with empty flags as nil" do
    assert %Cid10.Info{
             code: "A000",
             description: "Cólera devida a Vibrio cholerae 01, biótipo cholerae",
             classif: nil,
             restr_sexo: nil,
             causa_obito: nil
           } = Cid10.get("A00.0")

    refute Cid10.get("Z99.9") == nil
  end

  test "get returns the flags the source gives" do
    flags = fn code ->
      r = Cid10.get(code)
      [r.classif, r.restr_sexo, r.causa_obito]
    end

    assert flags.("D630") == ["*", nil, nil]
    assert flags.("A065") == ["+", nil, nil]
    assert flags.("A34") == [nil, "F", nil]
    assert flags.("B260") == ["+", "M", nil]
    assert flags.("A311") == [nil, nil, "N"]
  end

  test "get is nil for an absent or malformed key" do
    for key <- ["A00", "", "1A00", nil] do
      assert Cid10.get(key) == nil
    end
  end
end
