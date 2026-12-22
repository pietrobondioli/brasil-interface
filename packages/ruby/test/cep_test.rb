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

  def test_fullwidth_digits_are_r3_and_a_long_value_is_r1
    assert_error(:invalid_input, "cep.format", "cep.R3") { CEP.format("０１３１０１００") }
    assert_error(:invalid_input, "cep.format", "cep.R1") { CEP.format("1" * 257) }
  end

  def test_format_raises_for_a_value_that_is_not_text
    assert_error(:invalid_input, "cep.format", "cep.R1") { CEP.format(nil) }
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
