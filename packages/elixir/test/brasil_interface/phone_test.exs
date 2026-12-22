defmodule BrasilInterface.PhoneTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Error
  alias BrasilInterface.Phone

  test "valid? is false for a value that is not text, and never raises for it" do
    refute Phone.valid?(12)
    refute Phone.valid?(nil)
    refute Phone.valid?(<<0xFF, 0xFE>>)
    assert Phone.valid?("11 99999-9999")
  end

  test "format names the failing rule: R2 for a plus sign, R1 for a length, R4 or R5 for the subscriber" do
    assert {:error, %Error{kind: :invalid_input, rule: "phone.R2", function: "phone.format"}} =
             Phone.format("+55 11 99999-9999")

    assert {:error, %Error{kind: :invalid_input, rule: "phone.R1"}} = Phone.format("1133333")

    assert {:error, %Error{kind: :invalid_input, rule: "phone.R4"}} =
             Phone.format("11 66666-6666")

    assert {:error, %Error{kind: :invalid_input, rule: "phone.R5"}} = Phone.format("1199999999")
  end

  test "format masks a fixed and a mobile number, and its raising twin raises the error" do
    assert Phone.format("1133333333") == {:ok, "11 3333-3333"}
    assert Phone.format!("(11) 99999-9999") == "11 99999-9999"
    assert_raise Error, fn -> Phone.format!("1133333") end
  end

  test "format of a value that is not text is invalid_input with R1" do
    assert {:error, %Error{kind: :invalid_input, rule: "phone.R1", field: nil}} = Phone.format(12)
    assert {:error, %Error{kind: :invalid_input}} = Phone.format(<<0xFF, 0xFE>>)
  end

  test "remove_international_dialing_code removes +55 and keeps other values, trimmed" do
    assert Phone.remove_international_dialing_code("+55 (11) 99999-9999") ==
             {:ok, "(11) 99999-9999"}

    assert Phone.remove_international_dialing_code("  +55 11 99999-9999  ") ==
             {:ok, "11 99999-9999"}

    assert Phone.remove_international_dialing_code("+1 (2)99999-9999") ==
             {:ok, "+1 (2)99999-9999"}

    assert Phone.remove_international_dialing_code!("+55 11 99999-9999") == "11 99999-9999"
  end

  test "remove_international_dialing_code gives R9 for an empty value, a non-text value, or nothing after +55" do
    for value <- ["", "   ", "+55", "+55  ", 12, nil, <<0xFF, 0xFE>>] do
      assert {:error, %Error{kind: :invalid_input, rule: "phone.R9", function: fun}} =
               Phone.remove_international_dialing_code(value)

      assert fun == "phone.removeInternationalDialingCode"
    end

    assert_raise Error, fn -> Phone.remove_international_dialing_code!("+55") end
    assert_raise Error, fn -> Phone.remove_international_dialing_code!("") end
  end

  test "generate returns valid mobile numbers, canonical or masked with formatted: true" do
    for _draw <- 1..100 do
      canonical = Phone.generate()
      assert Phone.valid?(canonical)
      assert canonical =~ ~r/\A[0-9]{2}9[0-9]{8}\z/

      masked = Phone.generate(formatted: true)
      assert Phone.valid?(masked)
      assert masked =~ ~r/\A[0-9]{2} 9[0-9]{4}-[0-9]{4}\z/
    end

    assert Phone.generate([]) =~ ~r/\A[0-9]{11}\z/
  end

  test "generate raises invalid_argument for an option that is not known or not a boolean" do
    assert_raise Error, fn -> Phone.generate(formatted: "yes") end
    assert_raise Error, fn -> Phone.generate(mode: :strict) end
  end
end
