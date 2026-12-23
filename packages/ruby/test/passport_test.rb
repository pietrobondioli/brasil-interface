# frozen_string_literal: true

require "test_helper"

class PassportTest < Minitest::Test
  PASSPORT = BrasilInterface::Passport

  def test_valid_accepts_two_letters_then_six_digits
    assert PASSPORT.valid?("FH123456")
    assert PASSPORT.valid?("fh 123456")
  end

  def test_valid_is_false_for_a_bad_shape_or_a_bad_letter
    ["FH12345", "F1234567", "1H123456", "ÉH123456", "AB-123456", "FH12345A", "", "   ", "a" * 257, nil].each do |value|
      refute PASSPORT.valid?(value), value.inspect
    end
  end

  def test_format_and_parse_give_the_upper_case_form_with_no_spaces
    assert_equal "FH123456", PASSPORT.format("fh 123456")
    assert_equal "AB123456", PASSPORT.parse("AB 123456")
  end

  def test_format_raises_invalid_input_with_the_rule_that_breaks
    assert_error(:invalid_input, "passport.format", "passport.R1") { PASSPORT.format("FH12345") }
    assert_error(:invalid_input, "passport.format", "passport.R2") { PASSPORT.format("ÉH123456") }
  end

  def test_parse_raises_invalid_input_with_the_rule_that_breaks
    assert_error(:invalid_input, "passport.parse", "passport.R2") { PASSPORT.parse("1H123456") }
    assert_error(:invalid_input, "passport.parse", "passport.R1") { PASSPORT.parse(nil) }
  end

  def test_parse_names_r1_when_the_number_is_not_8_characters
    assert_error(:invalid_input, "passport.parse", "passport.R1") { PASSPORT.parse("AB-123456") }
  end

  def test_parse_names_r2_when_a_hyphen_takes_a_letter_place
    assert_error(:invalid_input, "passport.parse", "passport.R2") { PASSPORT.parse("A-123456") }
  end

  def test_parse_names_r2_when_a_newline_takes_a_letter_place
    assert_error(:invalid_input, "passport.parse", "passport.R2") { PASSPORT.parse("F\n123456") }
  end

  def test_generate_draws_two_letters_then_six_digits_and_passes_valid
    12.times do
      value = PASSPORT.generate

      assert_match(/\A[A-Z]{2}[0-9]{6}\z/, value)
      assert PASSPORT.valid?(value)
    end
  end

  # The generate case is a property case, which the in-process conformance test skips, so the eval entry runs here.
  def test_the_eval_program_generates_a_valid_number
    value = BrasilInterface::Eval.respond('{"fn":"passport.generate","args":[]}').fetch(:returns)

    assert PASSPORT.valid?(value)
  end
end
