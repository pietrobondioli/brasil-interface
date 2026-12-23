# frozen_string_literal: true

require "test_helper"

class RgTest < Minitest::Test
  RG = BrasilInterface::Rg

  def test_sp_check_digits_are_valid
    assert RG.valid?("12.030.001-1", "SP")
    assert RG.valid?("120300011", "SP")
    assert RG.valid?("24.598.973-0", "SP")
  end

  def test_rj_check_digits_are_valid
    assert RG.valid?("2.799.811-1", "RJ")
    assert RG.valid?("1.234.567-4", "RJ")
  end

  def test_mg_check_digits_are_valid_with_or_without_the_m
    assert RG.valid?("M27998111", "MG")
    assert RG.valid?("27998111", "MG")
  end

  def test_an_sp_check_character_of_x_is_valid_in_either_case
    assert RG.valid?("24.598.981-X", "SP")
    assert RG.valid?("24.598.981-x", "SP")
  end

  def test_uf_and_value_are_normalised
    assert RG.valid?(" 12.030.001-1 ", "SP")
    assert RG.valid?("12.030.001-1", " sp ")
    assert RG.valid?("m27998111", "MG")
  end

  def test_wrong_check_digits_are_false
    refute RG.valid?("24.598.981-1", "SP")
    refute RG.valid?("2.799.811-2", "RJ")
  end

  def test_wrong_shape_is_false
    refute RG.valid?("24.598.98X-1", "SP")
    refute RG.valid?("M2799811", "MG")
    refute RG.valid?("2.799.811", "RJ")
  end

  def test_empty_and_other_ufs_with_bad_shape_are_false
    refute RG.valid?("", "SP")
    refute RG.valid?("", "RS", check_digit: false)
  end

  def test_a_value_that_is_not_text_is_false
    refute RG.valid?(12_030_001, "SP")
    refute RG.valid?(nil, "RJ")
  end

  def test_other_ufs_are_checked_by_shape_only_without_check_digit
    assert RG.valid?("1234567890", "RS", check_digit: false)
    assert RG.valid?("12-34", "RS", check_digit: false)
  end

  def test_checked_ufs_without_check_digit_are_checked_by_shape_only
    assert RG.valid?("12.030.001-2", "SP", check_digit: false)
    refute RG.valid?("12/34", "RS", check_digit: false)
  end

  def test_other_ufs_with_a_check_digit_are_unsupported
    error = assert_raises(BrasilInterface::Error) { RG.valid?("1234567890", "RS") }
    assert_equal [:unsupported, "rg.isValid", "rg.R9"], [error.kind, error.function, error.rule]
  end

  def test_an_unknown_uf_is_invalid_argument
    assert_error(:invalid_argument, "rg.isValid", "C-NORM-9", field: "uf") { RG.valid?("12.030.001-1", "XX") }
    assert_error(:invalid_argument, "rg.isValid", "C-NORM-9", field: "uf") { RG.valid?("12.030.001-1", nil) }
    assert_error(:invalid_argument, "rg.isValid", "C-NORM-9", field: "uf") { RG.valid?("12.030.001-1", 5) }
  end

  def test_a_check_digit_option_that_is_not_a_bool_is_invalid_argument
    assert_error(:invalid_argument, "rg.isValid", "C-OPT-2", field: "checkDigit") do
      RG.valid?("12.030.001-1", "SP", check_digit: "yes")
    end
  end

  def test_format_masks_sp_and_rj
    assert_equal "12.030.001-1", RG.format("120300011", "SP")
    assert_equal "24.598.981-X", RG.format("24.598.981-x", "SP")
    assert_equal "2.799.811-1", RG.format("2799811-1", "RJ")
  end

  def test_format_leaves_mg_and_other_ufs_unmasked
    assert_equal "M27998111", RG.format("27998111", "MG")
    assert_equal "1234567890", RG.format("1234567890", "RS")
  end

  def test_format_checks_the_shape_not_the_check_digit
    assert_equal "12.030.001-2", RG.format("12.030.001-2", "SP")
  end

  def test_format_names_the_rule_of_sp_rj_and_mg
    assert_error(:invalid_input, "rg.format", "rg.R2") { RG.format("24.598.98X-1", "SP") }
    assert_error(:invalid_input, "rg.format", "rg.R4") { RG.format("2.799.811", "RJ") }
    assert_error(:invalid_input, "rg.format", "rg.R6") { RG.format("M2799811", "MG") }
  end

  def test_format_names_the_rule_of_other_ufs
    assert_error(:invalid_input, "rg.format", "rg.R8") { RG.format("12-3*", "RS") }
    assert_error(:invalid_input, "rg.format", "rg.R8") { RG.format("", "RS") }
  end

  def test_format_raises_for_a_value_that_is_not_text
    assert_error(:invalid_input, "rg.format", "rg.R2") { RG.format(nil, "SP") }
  end

  def test_format_checks_the_uf_first
    assert_error(:invalid_argument, "rg.format", "C-NORM-9", field: "uf") { RG.format("", "XX") }
  end

  def test_parse_checks_the_uf_first
    assert_error(:invalid_argument, "rg.parse", "C-NORM-9", field: "uf") { RG.parse("", nil) }
  end

  def test_parse_returns_the_canonical_form
    assert_equal "120300011", RG.parse("12.030.001-1", "SP")
    assert_equal "M27998111", RG.parse("27998111", "MG")
    assert_equal "1234", RG.parse("12 34", "RS")
  end

  def test_parse_names_the_rule_of_sp_and_rj
    assert_error(:invalid_input, "rg.parse", "rg.R2") { RG.parse("24.598.98X-1", "SP") }
    assert_error(:invalid_input, "rg.parse", "rg.R4") { RG.parse("2.799.811", "RJ") }
  end

  def test_parse_names_the_rule_of_mg_and_other_ufs
    assert_error(:invalid_input, "rg.parse", "rg.R6") { RG.parse("", "MG") }
    assert_error(:invalid_input, "rg.parse", "rg.R8") { RG.parse("", "RS") }
  end

  def test_generate_without_a_uf_gives_a_valid_sp_rj_or_mg_value
    20.times do
      value = RG.generate

      refute_empty %w[SP RJ MG].select { |uf| RG.valid?(value, uf) }, value
    end
  end

  def test_generate_sp_is_valid
    assert_match(/\A[0-9]{8}[0-9X]\z/, RG.generate(uf: "SP"))
    assert RG.valid?(RG.generate(uf: "SP"), "SP")
  end

  def test_generate_rj_is_valid
    assert_match(/\A[0-9]{8}\z/, RG.generate(uf: "RJ"))
    assert RG.valid?(RG.generate(uf: "RJ"), "RJ")
  end

  def test_generate_mg_is_valid
    assert_match(/\AM[0-9]{8}\z/, RG.generate(uf: "MG"))
    assert RG.valid?(RG.generate(uf: "MG"), "MG")
  end

  def test_generate_formatted_is_masked_for_sp_and_rj
    assert_match(/\A[0-9]{2}\.[0-9]{3}\.[0-9]{3}-[0-9X]\z/, RG.generate(uf: "SP", formatted: true))
    assert_match(/\A[0-9]\.[0-9]{3}\.[0-9]{3}-[0-9]\z/, RG.generate(uf: "RJ", formatted: true))
  end

  def test_generate_mg_is_unmasked_when_formatted
    assert_match(/\AM[0-9]{8}\z/, RG.generate(uf: "MG", formatted: true))
  end

  def test_generate_names_a_uf_outside_sp_rj_and_mg
    assert_error(:unsupported, "rg.generate", "rg.R10") { RG.generate(uf: "RS") }
  end

  def test_generate_names_a_uf_that_is_not_one_of_the_27
    assert_error(:invalid_argument, "rg.generate", "C-NORM-9", field: "uf") { RG.generate(uf: "XX") }
  end

  def test_generate_rejects_a_bad_formatted_option
    assert_error(:invalid_argument, "rg.generate", "C-OPT-2", field: "formatted") { RG.generate(formatted: "yes") }
  end
end
