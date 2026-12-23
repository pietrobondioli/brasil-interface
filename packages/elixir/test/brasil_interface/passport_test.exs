defmodule BrasilInterface.PassportTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Error
  alias BrasilInterface.Passport

  test "valid? takes two letters and six digits, in any case, with one space allowed" do
    assert Passport.valid?("CS265436")
    assert Passport.valid?("fh 123456")
    refute Passport.valid?("AB-123456")
    refute Passport.valid?("ÉH123456")
    refute Passport.valid?(nil)
    long = String.duplicate("A", 257)
    refute Passport.valid?(long)
  end

  test "a wrong character in the two letter places is passport.R2, and any other wrong shape is passport.R1" do
    assert {:error, %Error{kind: :invalid_input, rule: "passport.R1"}} =
             Passport.parse("AB-123456")

    assert {:error, %Error{kind: :invalid_input, rule: "passport.R2"}} =
             Passport.parse("A-123456")

    assert {:error, %Error{kind: :invalid_input, rule: "passport.R2"}} =
             Passport.parse("F\n123456")
  end

  test "format and parse give the 8-character form, and a bad value is invalid_input" do
    assert Passport.format("fh 123456") == {:ok, "FH123456"}
    assert Passport.format!("AB 123456") == "AB123456"
    assert Passport.parse("ab123456") == {:ok, "AB123456"}
    assert Passport.parse!("AB 123456") == "AB123456"

    assert {:error,
            %Error{kind: :invalid_input, function: "passport.format", rule: "passport.R1"}} =
             Passport.format("FH12345")

    assert {:error, %Error{kind: :invalid_input, function: "passport.parse", rule: "passport.R2"}} =
             Passport.parse("1H123456")

    assert_raise Error, fn -> Passport.format!(nil) end
    assert_raise Error, fn -> Passport.parse!("F1234567") end
  end

  test "generate gives two letters A to Z and six digits, and the result is valid" do
    for _draw <- 1..50 do
      value = Passport.generate()

      assert value =~ ~r/\A[A-Z]{2}[0-9]{6}\z/
      assert Passport.valid?(value)
    end
  end
end
