defmodule BrasilInterface.LegalProcessTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Error
  alias BrasilInterface.LegalProcess

  test "valid? checks the check digits, and is false for a value that is not text" do
    assert LegalProcess.valid?("7244320-69.2025.1.00.0000")
    refute LegalProcess.valid?("7244320-00.2025.1.00.0000")
    refute LegalProcess.valid?(12)
    refute LegalProcess.valid?(<<0xFF, 0xFE>>)
  end

  test "valid? accepts the DD values that the literal test passes outside generation (R5)" do
    # Remainders 0, 1 and 96 pass a second DD: 01 (and 98), 00 (and 97), 99 (and 02).
    assert LegalProcess.valid?("0000073-01.2025.8.26.0000")
    assert LegalProcess.valid?("0000086-00.2025.8.26.0000")
    assert LegalProcess.valid?("0000060-99.2025.8.26.0000")
  end

  test "format masks the canonical form, and names R1 or R2 for a bad shape" do
    assert LegalProcess.format("72443206920251000000") == {:ok, "7244320-69.2025.1.00.0000"}
    assert LegalProcess.format!(" 7244320-69.2025.1.00.0000 ") == "7244320-69.2025.1.00.0000"

    assert {:error, %Error{kind: :invalid_input, rule: "legalProcess.R1"}} =
             LegalProcess.format("7244320-69.2025.1.00.000")

    assert {:error, %Error{kind: :invalid_input, rule: "legalProcess.R2"}} =
             LegalProcess.format("7244320/69.2025.1.00.0000")

    assert {:error, %Error{kind: :invalid_input, function: "legalProcess.format"}} =
             LegalProcess.format(12)

    assert_raise Error, fn -> LegalProcess.format!("") end
  end

  test "generate returns numbers that pass valid?, canonical or masked with formatted: true" do
    for _draw <- 1..100 do
      assert LegalProcess.valid?(LegalProcess.generate())
      assert LegalProcess.generate() =~ ~r/\A[0-9]{20}\z/

      masked = LegalProcess.generate(formatted: true)
      assert masked =~ ~r/\A[0-9]{7}-[0-9]{2}\.[0-9]{4}\.[0-9]\.[0-9]{2}\.[0-9]{4}\z/
      assert LegalProcess.valid?(masked)
    end

    assert LegalProcess.generate([]) =~ ~r/\A[0-9]{20}\z/
  end

  test "generate raises invalid_argument for an option that is not known or not a boolean" do
    assert_raise Error, fn -> LegalProcess.generate(formatted: "yes") end
    assert_raise Error, fn -> LegalProcess.generate(mode: :strict) end
  end

  test "parse gives the 20 digits and checks the shape only" do
    assert LegalProcess.parse("7244320-70.2025.1.00.0000") == {:ok, "72443207020251000000"}
    assert LegalProcess.parse!(" 72443206920251000000 ") == "72443206920251000000"

    assert {:error, %Error{kind: :invalid_input, rule: "legalProcess.R1"}} =
             LegalProcess.parse("7244320-69.2025.1.00.000")
  end

  test "get_info splits the parts and keeps leading zeros" do
    assert {:ok,
            %LegalProcess.Info{
              sequence: "7244320",
              check_digits: "69",
              year: "2025",
              branch: "1",
              court: "00",
              unit: "0000"
            }} = LegalProcess.get_info("7244320-69.2025.1.00.0000")
  end

  test "get_info names R4 when the mod 97 check is not 1, and R1 for a bad shape" do
    assert {:error,
            %Error{
              kind: :invalid_check_digit,
              function: "legalProcess.getInfo",
              rule: "legalProcess.R4"
            }} = LegalProcess.get_info("72443206820251000000")

    assert_raise Error, fn -> LegalProcess.get_info!("72443206820251000000") end

    assert {:error, %Error{kind: :invalid_input, rule: "legalProcess.R1"}} =
             LegalProcess.get_info("7244320")
  end
end
