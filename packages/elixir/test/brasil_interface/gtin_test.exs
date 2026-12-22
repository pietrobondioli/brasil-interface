defmodule BrasilInterface.GtinTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Error
  alias BrasilInterface.Gtin

  test "valid? accepts GTIN-8, 12, 13 and 14 with the check digit right" do
    assert Gtin.valid?("73513537")
    assert Gtin.valid?("036000291452")
    assert Gtin.valid?("6291041500213")
    assert Gtin.valid?("10614141000415")
    assert Gtin.valid?("4006381333931")
    assert Gtin.valid?("04006381333931")
  end

  test "valid? is false for a wrong check digit" do
    for value <- ["6291041500214", "73513538", "6291041500210"] do
      refute Gtin.valid?(value), value
    end
  end

  test "a sum that is a multiple of 10 gives check digit 0, not 10" do
    assert Gtin.valid?("50000050")
    assert Gtin.valid?("00000000")
    refute Gtin.valid?("50000058")
    assert {:ok, %Gtin.Info{check_digit: "0"}} = Gtin.get_info("50000050")
  end

  test "valid? accepts only lengths 8, 12, 13 and 14" do
    for value <- ["1234567", "123456789", "1234567890", "36000291452", "123456789012345"] do
      refute Gtin.valid?(value), value
    end
  end

  test "spaces are dropped, and hyphens, dots and full-width digits are not" do
    assert Gtin.valid?("4 006 381 333 931")
    assert Gtin.valid?("  4006381333931\t")
    refute Gtin.valid?("4006-381-333931")
    refute Gtin.valid?("4006.381.333931")
    refute Gtin.valid?("４００６３８１３３３９３１")
  end

  test "valid? is false for an empty value, a value over 256 code points, and a non-string" do
    refute Gtin.valid?("")
    refute Gtin.valid?("   ")
    long = String.duplicate("0", 257)
    refute Gtin.valid?(long)
    refute Gtin.valid?(4_006_381_333_931)
    refute Gtin.valid?(nil)
  end

  test "get_info gives the GTIN type from the length, the canonical value and the check digit" do
    assert Gtin.get_info("73513537") ==
             {:ok, %Gtin.Info{type: "GTIN-8", value: "73513537", check_digit: "7"}}

    assert Gtin.get_info("036000291452") ==
             {:ok, %Gtin.Info{type: "GTIN-12", value: "036000291452", check_digit: "2"}}

    assert Gtin.get_info("6291041500213") ==
             {:ok, %Gtin.Info{type: "GTIN-13", value: "6291041500213", check_digit: "3"}}

    assert Gtin.get_info("04006381333931") ==
             {:ok, %Gtin.Info{type: "GTIN-14", value: "04006381333931", check_digit: "1"}}

    assert Gtin.get_info!("4 006 381 333 931") ==
             %Gtin.Info{type: "GTIN-13", value: "4006381333931", check_digit: "1"}
  end

  test "a wrong length is gtin.R1 (invalid_input), a wrong check digit is gtin.R3" do
    assert {:error, %Error{kind: :invalid_input, function: "gtin.getInfo", rule: "gtin.R1"}} =
             Gtin.get_info("1234567")

    assert {:error, %Error{kind: :invalid_input, rule: "gtin.R1"}} = Gtin.get_info("")

    assert {:error, %Error{kind: :invalid_check_digit, function: "gtin.getInfo", rule: "gtin.R3"}} =
             Gtin.get_info("6291041500214")

    assert_raise Error, fn -> Gtin.get_info!("1234567") end
    assert_raise Error, fn -> Gtin.get_info!("6291041500214") end
  end
end
