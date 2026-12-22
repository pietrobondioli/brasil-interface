# frozen_string_literal: true

require "test_helper"

class CaepfTest < Minitest::Test
  CAEPF = BrasilInterface::Caepf

  def test_valid_after_normalisation
    assert CAEPF.valid?("123.456.789/001-00")
    assert CAEPF.valid?(" 123 456 789 001 00 ")
    assert CAEPF.valid?("12345678900100")
  end

  def test_a_check_digit_remainder_of_ten_is_zero
    assert CAEPF.valid?("000.000.000/006-16")
    assert CAEPF.valid?("000.000.000/018-42")
  end

  def test_a_wrong_check_digit_is_false
    refute CAEPF.valid?("123.456.789/001-01")
  end

  def test_a_wrong_shape_is_false
    refute CAEPF.valid?("1234567890010")
    refute CAEPF.valid?("123_456_789_001_00")
    refute CAEPF.valid?("")
  end

  def test_a_value_that_is_not_text_is_false
    refute CAEPF.valid?(12_345_678_900_100)
    refute CAEPF.valid?(nil)
  end

  def test_format_masks_the_digits
    assert_equal "123.456.789/001-00", CAEPF.format("12345678900100")
    assert_equal "123.456.789/001-00", CAEPF.format(" 123.456.789/001-00 ")
  end

  def test_format_checks_the_shape_not_the_check_digits
    assert_equal "123.456.789/001-01", CAEPF.format("12345678900101")
  end

  def test_parse_returns_the_canonical_digits
    assert_equal "12345678900100", CAEPF.parse("123.456.789/001-00")
    assert_equal "12345678900101", CAEPF.parse("12345678900101")
  end

  def test_format_names_the_rule_each_break_breaks
    assert_error(:invalid_input, "caepf.format", "caepf.R1") { CAEPF.format("1234567890010") }
    assert_error(:invalid_input, "caepf.format", "caepf.R2") { CAEPF.format("1234567890010A") }
  end

  def test_parse_names_the_rule_each_break_breaks
    assert_error(:invalid_input, "caepf.parse", "caepf.R1") { CAEPF.parse("") }
    assert_error(:invalid_input, "caepf.parse", "caepf.R2") { CAEPF.parse("123_456_789_001_00") }
  end

  def test_a_full_width_digit_is_r2_and_a_long_value_is_r1
    assert_error(:invalid_input, "caepf.parse", "caepf.R2") { CAEPF.parse("１２３４５６７８９００１００") }
    assert_error(:invalid_input, "caepf.parse", "caepf.R1") { CAEPF.parse("1" * 257) }
  end

  def test_format_raises_for_a_value_that_is_not_text
    assert_error(:invalid_input, "caepf.format", "caepf.R1") { CAEPF.format(nil) }
  end
end
