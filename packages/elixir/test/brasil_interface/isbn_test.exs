defmodule BrasilInterface.IsbnTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Error
  alias BrasilInterface.Isbn

  test "valid? accepts an ISBN-13 with prefix 978 or 979 and the check digit right" do
    assert Isbn.valid?("978-92-95055-12-4")
    assert Isbn.valid?("9780306406157")
    assert Isbn.valid?("9791032305690")
    assert Isbn.valid?("9780000000040")
  end

  test "valid? is false for a wrong check digit" do
    refute Isbn.valid?("9780306406158")
    refute Isbn.valid?("9780000000041")
  end

  test "valid? is false for any prefix other than 978 or 979" do
    refute Isbn.valid?("9770306406157")
    refute Isbn.valid?("1234567890123")
  end

  test "valid? rejects ISBN-10 and any length other than 13" do
    for value <- ["0306406152", "030640615X", "978030640615", "97803064061577"] do
      refute Isbn.valid?(value), value
    end
  end

  test "hyphens and spaces are dropped, and other characters are not" do
    assert Isbn.valid?("978-0-306-40615-7")
    assert Isbn.valid?("978 0306406157")
    assert Isbn.valid?("9780306406157 ")
    refute Isbn.valid?("978.0306406157")
    refute Isbn.valid?("９７８０３０６４０６１５７")
  end

  test "valid? is false for an empty value, a value over 256 code points, and a non-string" do
    refute Isbn.valid?("")
    refute Isbn.valid?("   ")
    long = String.duplicate("9", 257)
    refute Isbn.valid?(long)
    refute Isbn.valid?(9_780_306_406_157)
    refute Isbn.valid?(nil)
  end

  test "format and parse give the 13 digits, and check the prefix but not the check digit" do
    assert Isbn.format("978-92-95055-12-4") == {:ok, "9789295055124"}
    assert Isbn.format!("978-0-306-40615-7") == "9780306406157"
    assert Isbn.format("9780306406158") == {:ok, "9780306406158"}

    assert Isbn.parse("978 92 95055 12 4") == {:ok, "9789295055124"}
    assert Isbn.parse!("978-92-95055-12-4") == "9789295055124"

    assert {:error, %Error{kind: :invalid_input, function: "isbn.parse", rule: "isbn.R3"}} =
             Isbn.parse("9770306406157")

    assert {:error, %Error{kind: :invalid_input, function: "isbn.format", rule: "isbn.R3"}} =
             Isbn.format("9770306406157")
  end

  test "format and parse give invalid_input for ISBN-10 and for an empty value" do
    assert {:error, %Error{kind: :invalid_input, function: "isbn.format", rule: "isbn.R1"}} =
             Isbn.format("0306406152")

    assert {:error, %Error{kind: :invalid_input, function: "isbn.parse", rule: "isbn.R2"}} =
             Isbn.parse("030640615X")

    assert {:error, %Error{kind: :invalid_input}} = Isbn.format("")
    assert_raise Error, fn -> Isbn.format!("") end
    assert_raise Error, fn -> Isbn.parse!("030640615X") end
  end

  test "get_info gives the canonical form, prefix and check digit" do
    assert Isbn.get_info("9780306406157") ==
             {:ok, %Isbn.Info{canonical: "9780306406157", prefix: "978", check_digit: "7"}}

    assert Isbn.get_info("9791032305690") ==
             {:ok, %Isbn.Info{canonical: "9791032305690", prefix: "979", check_digit: "0"}}

    assert Isbn.get_info!("978-92-95055-12-4") ==
             %Isbn.Info{canonical: "9789295055124", prefix: "978", check_digit: "4"}
  end

  test "a sum that is a multiple of 10 gives check digit 0" do
    assert {:ok, %Isbn.Info{check_digit: "0"}} = Isbn.get_info("9780000000040")
  end

  test "a wrong prefix is isbn.R3 (invalid_input), a wrong check digit is isbn.R4" do
    assert {:error, %Error{kind: :invalid_input, function: "isbn.getInfo", rule: "isbn.R3"}} =
             Isbn.get_info("9770306406157")

    assert {:error, %Error{kind: :invalid_check_digit, function: "isbn.getInfo", rule: "isbn.R4"}} =
             Isbn.get_info("9780306406158")

    assert {:error, %Error{kind: :invalid_input, rule: "isbn.R1"}} = Isbn.get_info("")
    assert_raise Error, fn -> Isbn.get_info!("9770306406157") end
    assert_raise Error, fn -> Isbn.get_info!("9780306406158") end
  end
end
