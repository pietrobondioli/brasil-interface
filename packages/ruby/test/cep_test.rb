# frozen_string_literal: true

require "test_helper"

class CepTest < Minitest::Test
  CEP = BrasilInterface::Cep

  def test_valid_after_normalisation
    assert CEP.valid?("01311-000")
    assert CEP.valid?(" 01310 100 ")
    assert CEP.valid?("00000000")
  end

  def test_invalid_values_are_false
    refute CEP.valid?("1310100")
    refute CEP.valid?("01310/100")
    refute CEP.valid?("")
  end

  def test_a_value_that_is_not_text_is_false
    refute CEP.valid?(1_310_100)
    refute CEP.valid?(nil)
  end

  def test_format_masks_a_valid_cep
    assert_equal "01310-100", CEP.format("01310100")
    assert_equal "01310-100", CEP.format(" 01310.100 ")
  end

  def test_format_names_the_rule_each_break_breaks
    assert_error(:invalid_input, "cep.format", "cep.R1") { CEP.format("1310100") }
    assert_error(:invalid_input, "cep.format", "cep.R2") { CEP.format("01310/100") }
    assert_error(:invalid_input, "cep.format", "cep.R3") { CEP.format("01310-10a") }
  end

  def test_fullwidth_digits_are_r2_and_a_long_value_is_r1
    assert_error(:invalid_input, "cep.format", "cep.R2") { CEP.format("０１３１０１００") }
    assert_error(:invalid_input, "cep.format", "cep.R1") { CEP.format("1" * 257) }
  end

  def test_format_raises_for_a_value_that_is_not_text
    assert_error(:invalid_input, "cep.format", "cep.R1") { CEP.format(nil) }
  end

  def test_parse_gives_the_canonical_eight_digits
    assert_equal "01310100", CEP.parse("01310-100")
    assert_equal "01310100", CEP.parse(" 01310.100 ")
  end

  def test_parse_names_the_rule_each_break_breaks
    assert_error(:invalid_input, "cep.parse", "cep.R1") { CEP.parse("1310100") }
    assert_error(:invalid_input, "cep.parse", "cep.R2") { CEP.parse("01310/100") }
    assert_error(:invalid_input, "cep.parse", "cep.R3") { CEP.parse("01310-10a") }
  end

  def test_a_symbol_is_r2_even_after_a_letter
    assert_error(:invalid_input, "cep.format", "cep.R2") { CEP.format("0131a/100") }
    assert_error(:invalid_input, "cep.getState", "cep.R2") { CEP.get_state("01310/10a") }
  end

  def test_get_state_gives_the_uf_that_owns_the_range
    assert_equal "SP", CEP.get_state("01311-000").uf
    assert_equal "RO", CEP.get_state("78900000").uf
  end

  def test_get_state_names_the_rule_of_a_bad_shape
    assert_error(:invalid_input, "cep.getState", "cep.R1") { CEP.get_state("1310100") }
    assert_error(:invalid_input, "cep.getState", "cep.R3") { CEP.get_state("01310-10a") }
  end

  def test_get_state_raises_out_of_range_below_01000000
    assert_error(:out_of_range, "cep.getState", "cep.R21") { CEP.get_state("00500-000") }
  end

  def test_get_state_raises_unsupported_for_a_range_with_no_uf
    assert_error(:unsupported, "cep.getState", "cep.R20") { CEP.get_state("69300-000") }
  end

  def test_generate_is_valid_in_canonical_form
    value = CEP.generate

    assert_match(/\A[0-9]{8}\z/, value)
    assert CEP.valid?(value)
  end

  def test_generate_formatted_is_masked
    value = CEP.generate(formatted: true)

    assert_match(/\A[0-9]{5}-[0-9]{3}\z/, value)
    assert CEP.valid?(value)
  end

  def test_generate_rejects_a_bad_formatted_option
    assert_error(:invalid_argument, "cep.generate", "C-OPT-2", field: "formatted") { CEP.generate(formatted: "yes") }
  end
end
