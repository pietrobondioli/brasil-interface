# frozen_string_literal: true

require "test_helper"

class SuframaTest < Minitest::Test
  SUFRAMA = BrasilInterface::Suframa

  def test_valid_check_digit_worked_examples
    assert SUFRAMA.valid?("200123459")
    assert SUFRAMA.valid?("010234560")
    assert SUFRAMA.valid?("600100235")
  end

  def test_an_eight_digit_value_is_padded_and_the_ends_are_trimmed
    assert SUFRAMA.valid?("10234560")
    assert SUFRAMA.valid?(" 200123459\n")
    refute SUFRAMA.valid?("12345678")
  end

  def test_a_wrong_check_digit_or_a_zero_prefix_is_false
    refute SUFRAMA.valid?("200123450")
    refute SUFRAMA.valid?("001234560")
  end

  def test_a_wrong_length_is_false
    refute SUFRAMA.valid?("1234567890")
    refute SUFRAMA.valid?("")
  end

  def test_a_separator_or_an_inner_space_is_false
    refute SUFRAMA.valid?("20.012.345-9")
    refute SUFRAMA.valid?("200 123 459")
  end

  def test_a_value_that_is_not_text_is_false
    refute SUFRAMA.valid?(200_123_459)
    refute SUFRAMA.valid?(nil)
  end

  def test_a_value_over_the_cap_is_false
    refute SUFRAMA.valid?("200123459#{" " * 250}")
  end

  def test_format_returns_the_nine_digit_form
    assert_equal "012345678", SUFRAMA.format("12345678")
    assert_equal "200123450", SUFRAMA.format("200123450")
    assert_error(:invalid_input, "suframa.format", "suframa.R4") { SUFRAMA.format("001234560") }
  end

  def test_parse_returns_the_nine_digit_form
    assert_equal "012345678", SUFRAMA.parse("12345678")
    assert_error(:invalid_input, "suframa.parse", "suframa.R4") { SUFRAMA.parse("001234560") }
  end

  def test_a_separator_is_r2
    assert_error(:invalid_input, "suframa.format", "suframa.R2") { SUFRAMA.format("20.012.345-9") }
    assert_error(:invalid_input, "suframa.parse", "suframa.R2") { SUFRAMA.parse("200 123 459") }
  end

  def test_a_letter_or_a_wrong_length_is_r1
    assert_error(:invalid_input, "suframa.format", "suframa.R1") { SUFRAMA.format("12345678A") }
    assert_error(:invalid_input, "suframa.parse", "suframa.R1") { SUFRAMA.parse("1234567890") }
    assert_error(:invalid_input, "suframa.format", "suframa.R1") { SUFRAMA.format("") }
  end

  def test_a_value_that_is_not_text_or_is_too_long_is_r1
    assert_error(:invalid_input, "suframa.parse", "suframa.R1") { SUFRAMA.parse(nil) }
    assert_error(:invalid_input, "suframa.format", "suframa.R1") { SUFRAMA.format("1" * 300) }
  end

  def test_generate_is_valid_with_no_zero_prefix
    50.times do
      value = SUFRAMA.generate

      assert_match(/\A[0-9]{9}\z/, value)
      refute value.start_with?("00")
      assert SUFRAMA.valid?(value)
    end
  end

  # The generate case is a property case, which the in-process conformance test skips, so the eval entry runs here.
  def test_the_eval_program_generates_a_valid_number
    value = BrasilInterface::Eval.respond('{"fn":"suframa.generate","args":[]}').fetch(:returns)

    assert SUFRAMA.valid?(value)
  end
end
