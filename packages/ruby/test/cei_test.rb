# frozen_string_literal: true

require "test_helper"

class CeiTest < Minitest::Test
  CEI = BrasilInterface::Cei

  def test_valid_after_normalisation
    assert CEI.valid?("212345678916")
    assert CEI.valid?(" 21 234 567 891 6 ")
    assert CEI.valid?("21.234.56789/16")
  end

  def test_other_check_digits_are_valid
    assert CEI.valid?("110000000014")
    assert CEI.valid?("512345678907")
    assert CEI.valid?("100000000030")
  end

  def test_a_wrong_check_digit_is_false
    refute CEI.valid?("212345678917")
  end

  def test_a_wrong_shape_is_false
    refute CEI.valid?("21234567891")
    refute CEI.valid?("")
  end

  def test_a_value_that_is_not_text_is_false
    refute CEI.valid?(212_345_678_916)
    refute CEI.valid?(nil)
  end

  def test_format_masks_the_digits
    assert_equal "21.234.56789/16", CEI.format("212345678916")
    assert_equal "21.234.56789/16", CEI.format("21 234 567 891 6")
  end

  def test_format_checks_the_shape_not_the_check_digit
    assert_equal "21.234.56789/17", CEI.format("212345678917")
  end

  def test_parse_returns_the_canonical_digits
    assert_equal "212345678916", CEI.parse("21.234.56789/16")
    assert_equal "212345678917", CEI.parse("212345678917")
  end

  def test_format_names_the_rule_each_break_breaks
    assert_error(:invalid_input, "cei.format", "cei.R1") { CEI.format("21234567891") }
    assert_error(:invalid_input, "cei.format", "cei.R2") { CEI.format("2123456789A6") }
  end

  def test_parse_names_the_rule_each_break_breaks
    assert_error(:invalid_input, "cei.parse", "cei.R1") { CEI.parse("2123456789160") }
    assert_error(:invalid_input, "cei.parse", "cei.R2") { CEI.parse("2123456789A6") }
  end

  def test_a_long_value_is_r1
    assert_error(:invalid_input, "cei.parse", "cei.R1") { CEI.parse("1" * 257) }
  end

  def test_format_raises_for_a_value_that_is_not_text
    assert_error(:invalid_input, "cei.format", "cei.R1") { CEI.format(nil) }
  end
end
