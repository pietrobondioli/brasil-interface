# frozen_string_literal: true

require "test_helper"

class CnoTest < Minitest::Test
  CNO = BrasilInterface::Cno

  def test_valid_after_normalisation
    assert CNO.valid?("212345678916")
    assert CNO.valid?(" 21 234 567 891 6 ")
    assert CNO.valid?("21.234.56789/16")
  end

  def test_other_check_digits_are_valid
    assert CNO.valid?("110000000014")
    assert CNO.valid?("512345678907")
    assert CNO.valid?("100000000030")
  end

  def test_a_wrong_check_digit_is_false
    refute CNO.valid?("212345678917")
  end

  def test_a_wrong_shape_is_false
    refute CNO.valid?("21234567891")
    refute CNO.valid?("")
  end

  def test_a_value_that_is_not_text_is_false
    refute CNO.valid?(212_345_678_916)
    refute CNO.valid?(nil)
  end

  def test_format_masks_the_digits
    assert_equal "21.234.56789/16", CNO.format("212345678916")
    assert_equal "21.234.56789/16", CNO.format("21 234 567 891 6")
  end

  def test_format_checks_the_shape_not_the_check_digit
    assert_equal "21.234.56789/17", CNO.format("212345678917")
  end

  def test_parse_returns_the_canonical_digits
    assert_equal "212345678916", CNO.parse("21.234.56789/16")
    assert_equal "212345678917", CNO.parse("212345678917")
  end

  def test_format_names_the_rule_each_break_breaks
    assert_error(:invalid_input, "cno.format", "cno.R1") { CNO.format("21234567891") }
    assert_error(:invalid_input, "cno.format", "cno.R2") { CNO.format("2123456789A6") }
  end

  def test_parse_names_the_rule_each_break_breaks
    assert_error(:invalid_input, "cno.parse", "cno.R1") { CNO.parse("2123456789160") }
    assert_error(:invalid_input, "cno.parse", "cno.R2") { CNO.parse("2123456789A6") }
  end

  def test_a_long_value_is_r1
    assert_error(:invalid_input, "cno.parse", "cno.R1") { CNO.parse("1" * 257) }
  end

  def test_format_raises_for_a_value_that_is_not_text
    assert_error(:invalid_input, "cno.format", "cno.R1") { CNO.format(nil) }
  end
end
