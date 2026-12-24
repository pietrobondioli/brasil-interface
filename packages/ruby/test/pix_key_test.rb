# frozen_string_literal: true

require "test_helper"

class PixKeyTest < Minitest::Test
  PIX = BrasilInterface::PixKey

  def test_phone_needs_a_known_ddd
    assert PIX.valid?("+5511987654321")
    assert_rule "pixKey.R2", "+5501987654321"
    assert_rule "pixKey.R2", "+5511887654321"
  end

  def test_email_needs_exactly_one_at_with_parts_on_both_sides
    assert_rule "pixKey.R9", "a@b@c"
    assert_rule "pixKey.R9", "@example.com"
    assert_rule "pixKey.R9", "pix@"
  end

  def test_email_is_valid_with_a_single_at
    assert PIX.valid?("pix@example.com")
    assert PIX.valid?("pix@#{"a" * 67}.com")
  end

  def test_email_is_printable_ascii_of_at_most_77_characters
    assert_rule "pixKey.R3", "pi x@example.com"
    assert_rule "pixKey.R3", "pix@#{"a" * 70}.com"
    assert_rule "pixKey.R3", "pí@example.com"
  end

  def test_cpf_needs_both_check_digits
    assert PIX.valid?("72424561770")
    assert_rule "pixKey.R4", "72424561771"
    assert_rule "pixKey.R4", "72424561735"
  end

  def test_cpf_of_one_digit_repeated_is_not_valid
    assert_rule "pixKey.R4", "11111111111"
  end

  def test_cnpj_needs_both_check_digits
    assert PIX.valid?("18256702000104")
    assert_rule "pixKey.R5", "18256702000105"
    assert_rule "pixKey.R5", "18256702000114"
  end

  def test_random_key_is_a_lower_case_uuid
    assert PIX.valid?("123e4567-e89b-12d3-a456-426614174000")
    upper = "123E4567-E89B-12D3-A456-426614174000"
    short = "123e4567-e89b-12d3-a456-42661417400z"

    assert_rule "pixKey.R6", upper
    assert_rule "pixKey.R6", short
  end

  def test_other_lengths_and_missing_values_have_rule_one
    assert_rule "pixKey.R1", "abc"
    assert_rule "pixKey.R1", nil
    assert_rule "pixKey.R1", 12
  end

  def test_values_over_256_characters_have_rule_one
    assert_rule "pixKey.R1", "a" * 257
  end

  def test_get_info_returns_the_phone_and_email_types
    assert_equal "phone", PIX.get_info("+5511987654321").type
    assert_equal "email", PIX.get_info("pix@example.com").type
  end

  def test_get_info_returns_the_document_and_random_types
    assert_equal "cpf", PIX.get_info("72424561770").type
    assert_equal "cnpj", PIX.get_info("18256702000104").type
    assert_equal "random", PIX.get_info("123e4567-e89b-12d3-a456-426614174000").type
  end

  def test_get_info_raises_invalid_input_with_the_rule
    error = assert_raises(BrasilInterface::Error) { PIX.get_info("abc") }
    assert_equal :invalid_input, error.kind
    assert_equal "pixKey.R1", error.rule
  end

  def test_get_info_error_names_the_function
    error = assert_raises(BrasilInterface::Error) { PIX.get_info("abc") }
    assert_equal "pixKey.getInfo", error.function
  end

  private

  def assert_rule(rule, value)
    error = assert_raises(BrasilInterface::Error) { PIX.get_info(value) }
    assert_equal rule, error.rule
    refute PIX.valid?(value)
  end
end
