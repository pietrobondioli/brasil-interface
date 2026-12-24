# frozen_string_literal: true

require "test_helper"

class LegalProcessTest < Minitest::Test
  LegalProcess = BrasilInterface::LegalProcess

  def test_valid_checks_the_mod_97_digits
    assert LegalProcess.valid?("8018547-86.2025.1.00.0000")
  end

  def test_valid_refuses_a_wrong_check_digit
    refute LegalProcess.valid?("0000100-15.2008.4.03.0000")
  end

  # DD 01, 99 and 00 pass the literal test for remainders 0, 96 and 1 (legalProcess.R5).
  def test_the_r5_alternative_check_digits_are_valid
    assert LegalProcess.valid?("1418845-30.2025.8.26.0000")
    assert LegalProcess.valid?("1688795-45.2025.8.26.0000")
    assert LegalProcess.valid?("8405798-58.2025.8.26.0000")
  end

  def test_a_value_that_is_not_text_is_not_valid
    [12_345, nil].each { |v| refute LegalProcess.valid?(v) }
  end

  def test_format_masks_the_canonical_form
    assert_equal "8018547-86.2025.1.00.0000", LegalProcess.format("80185478620251000000")
    assert_equal "8018547-86.2025.1.00.0000", LegalProcess.format(" 8018547-86.2025.1.00.0000 ")
  end

  def test_format_names_r1_for_a_length_and_r2_for_a_symbol
    assert_error(:invalid_input, "legalProcess.format", "legalProcess.R1") { LegalProcess.format("8018547-69.2025.1.00.000") }
    assert_error(:invalid_input, "legalProcess.format", "legalProcess.R2") { LegalProcess.format("8018547/86.2025.1.00.0000") }
  end

  def test_format_names_r1_for_a_value_that_is_not_text
    assert_error(:invalid_input, "legalProcess.format", "legalProcess.R1") { LegalProcess.format(nil) }
  end

  def test_generate_has_valid_check_digits
    3.times { assert LegalProcess.valid?(LegalProcess.generate) }
  end

  def test_generate_formatted_is_the_mask
    3.times do
      s = LegalProcess.generate(formatted: true)

      assert_match(/\A[0-9]{7}-[0-9]{2}\.[0-9]{4}\.[0-9]\.[0-9]{2}\.[0-9]{4}\z/, s)
      assert LegalProcess.valid?(s)
    end
  end

  # A base of remainder 96 gives DD 02, which must keep its leading zero.
  def test_generate_pads_a_check_digit_below_ten
    with_draws(*Array.new(16, 0), 3, 2) do
      s = LegalProcess.generate

      assert_equal "00000000200000000032", s
      assert LegalProcess.valid?(s)
    end
  end

  def test_generate_rejects_a_bad_option_value
    assert_error(:invalid_argument, "legalProcess.generate", "C-OPT-2") { LegalProcess.generate(formatted: "yes") }
  end

  def test_parse_returns_the_canonical_digits_without_checking_them
    assert_equal "80185478620251000000", LegalProcess.parse("8018547-86.2025.1.00.0000")
    assert_equal "80185471720251000000", LegalProcess.parse("8018547-17.2025.1.00.0000")
  end

  def test_parse_names_r1_for_a_shape_error
    assert_error(:invalid_input, "legalProcess.parse", "legalProcess.R1") { LegalProcess.parse("8018547-69.2025.1.00.000") }
  end

  def test_get_info_splits_the_number_keeping_leading_zeros
    assert_equal LegalProcess::LegalProcessInfo.new(sequence: "0000100", check_digits: "34", year: "2008", branch: "9",
      court: "21", unit: "0000"), LegalProcess.get_info("4455301-72.2008.9.21.0000")
  end

  def test_get_info_names_r4_when_mod_97_fails
    assert_error(:invalid_check_digit, "legalProcess.getInfo", "legalProcess.R4") { LegalProcess.get_info("8018547-17.2025.1.00.0000") }
  end

  def test_get_info_checks_the_shape_before_the_check_digits
    assert_error(:invalid_input, "legalProcess.getInfo", "legalProcess.R1") { LegalProcess.get_info("8018547-00.2025.1.00.000") }
  end
end
