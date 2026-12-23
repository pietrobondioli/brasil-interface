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

  test "valid_landline? and valid_mobile? split a valid number by its length" do
    assert Phone.valid_landline?("1133333333")
    assert Phone.valid_landline?("(11) 3333-3333")
    refute Phone.valid_mobile?("1133333333")
    assert Phone.valid_mobile?("11999999999")
    assert Phone.valid_mobile?("(11) 99999-9999")
    refute Phone.valid_landline?("11999999999")

    for value <- ["1199999999", "11 55555-5555", "00 33333333", "+5511999999999", 12, nil] do
      refute Phone.valid_landline?(value)
      refute Phone.valid_mobile?(value)
    end
  end

  test "valid_service? accepts ten digits in the CNG series, and gives false for anything else" do
    for value <- [
          "3001234567",
          "303 123-4567",
          "(500) 123-4567",
          "8001234567",
          "900 1234567",
          "\n3001234567\n"
        ] do
      assert Phone.valid_service?(value), value
    end

    for value <- [
          "",
          "300123456",
          "30012345678",
          "03001234567",
          "1001234567",
          "3011234567",
          "11 4444-4444",
          "+3001234567",
          "190",
          12,
          nil,
          <<0xFF, 0xFE>>
        ] do
      refute Phone.valid_service?(value), inspect(value)
    end
  end

  test "parse returns the digits without the DDD check, and names the failing rule" do
    assert Phone.parse("11 4444-4444") == {:ok, "1144444444"}
    assert Phone.parse("(11) 98888-8888") == {:ok, "11988888888"}
    assert Phone.parse(" 11-4444-4444 ") == {:ok, "1144444444"}
    assert Phone.parse("10 3333-3333") == {:ok, "1033333333"}

    assert {:error, %Error{kind: :invalid_input, rule: "phone.R2", function: "phone.parse"}} =
             Phone.parse("+55 11 99999-9999")

    assert {:error, %Error{kind: :invalid_input, rule: "phone.R1"}} = Phone.parse("11 9999999")
    assert {:error, %Error{kind: :invalid_input, rule: "phone.R4"}} = Phone.parse("11 55555-5555")
    assert {:error, %Error{kind: :invalid_input, rule: "phone.R5"}} = Phone.parse("1199999999")
    assert {:error, %Error{kind: :invalid_input, rule: "phone.R1"}} = Phone.parse(12)
  end
end
