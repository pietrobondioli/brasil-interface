# frozen_string_literal: true

require "test_helper"

class LicensePlateTest < Minitest::Test
  LP = BrasilInterface::LicensePlate

  def test_both_formats_are_valid_and_separators_fold
    assert LP.valid?("ABC1D23")
    assert LP.valid?("ABC1234")
    assert LP.valid?(" abc-1d23 ")
  end

  def test_other_shapes_are_false
    refute LP.valid?("ABC123")
    refute LP.valid?("ABC1DE3")
    refute LP.valid?("AB1C234")
  end

  def test_non_ascii_letters_digits_and_other_characters_are_false
    refute LP.valid?("ABC1Ç23")
    refute LP.valid?("ABC١D23")
    refute LP.valid?("ABC/1234")
  end

  def test_empty_and_over_256_code_points_are_false
    refute LP.valid?("")
    refute LP.valid?("ABC1D23#{"A" * 250}")
  end

  def test_a_value_that_is_not_text_is_false
    refute LP.valid?(1234)
    refute LP.valid?(nil)
  end

  def test_format_masks_each_format
    assert_equal "ABC1D23", LP.format("abc1d23")
    assert_equal "ABC-1234", LP.format("ABC1234")
    assert_equal "ABC-1234", LP.format("ABC 1234")
  end

  def test_format_names_the_rule_each_break_breaks
    assert_error(:invalid_input, "licensePlate.format", "licensePlate.R2") { LP.format("ABC/1234") }
    assert_error(:invalid_input, "licensePlate.format", "licensePlate.R4") { LP.format("ABC1DE3") }
    assert_error(:invalid_input, "licensePlate.format", "licensePlate.R1") { LP.format("") }
  end

  def test_a_non_ascii_letter_is_r3_and_a_short_value_is_r1
    assert_error(:invalid_input, "licensePlate.format", "licensePlate.R3") { LP.format("ABC1Ç23") }
    assert_error(:invalid_input, "licensePlate.format", "licensePlate.R1") { LP.format("ABC123") }
  end

  def test_get_format_names_the_format
    assert_equal BrasilInterface::LicensePlate::Format.new(format: "mercosul"), LP.get_format("abc1d23")
    assert_equal "legacy", LP.get_format("ABC-1234").format
  end

  def test_get_format_names_the_rule_of_a_bad_plate
    assert_error(:invalid_input, "licensePlate.getFormat", "licensePlate.R1") { LP.get_format("ABC123") }
    assert_error(:invalid_input, "licensePlate.getFormat", "licensePlate.R4") { LP.get_format("ABC1DE3") }
  end

  def test_convert_turns_digit_five_into_a_letter
    assert_equal "ABC1C34", LP.convert_to_mercosul("ABC1234")
    assert_equal "ABC1A34", LP.convert_to_mercosul("ABC1034")
    assert_equal "ABC1J34", LP.convert_to_mercosul("ABC-1934")
  end

  def test_convert_keeps_a_mercosul_plate
    assert_equal "ABC1D23", LP.convert_to_mercosul("abc1d23")
  end

  def test_convert_names_the_rule_of_a_bad_plate
    assert_error(:invalid_input, "licensePlate.convertToMercosul", "licensePlate.R1") { LP.convert_to_mercosul("ABC123") }
    assert_error(:invalid_input, "licensePlate.convertToMercosul", "licensePlate.R2") { LP.convert_to_mercosul("ABC/1234") }
  end

  def test_generate_mercosul_is_valid
    3.times do
      plate = LP.generate

      assert_match(/\A[A-Z]{3}[0-9][A-Z][0-9]{2}\z/, plate)
      assert LP.valid?(plate)
    end
  end

  def test_generate_legacy_is_valid
    plate = LP.generate(plate_format: :legacy)

    assert_match(/\A[A-Z]{3}[0-9]{4}\z/, plate)
    assert LP.valid?(plate)
  end

  def test_generate_formatted_is_masked
    assert_match(/\A[A-Z]{3}[0-9][A-Z][0-9]{2}\z/, LP.generate(formatted: true))
    assert_match(/\A[A-Z]{3}-[0-9]{4}\z/, LP.generate(formatted: true, plate_format: :legacy))
  end

  def test_generate_rejects_a_bad_option_with_its_field
    assert_error(:invalid_argument, "licensePlate.generate", "C-OPT-2", field: "plateFormat") { LP.generate(plate_format: :mercosu) }
    assert_error(:invalid_argument, "licensePlate.generate", "C-OPT-2", field: "formatted") { LP.generate(formatted: "yes") }
  end

  def test_parse_gives_the_canonical_form_with_no_mask
    assert_equal "ABC1D23", LP.parse("abc-1d23")
    assert_equal "ABC1234", LP.parse("ABC-1234")
    assert_equal "ABC1234", LP.parse(" abc 1234 ")
  end

  def test_parse_names_r2_and_r3_for_a_bad_character
    assert_error(:invalid_input, "licensePlate.parse", "licensePlate.R2") { LP.parse("ABC/1234") }
    assert_error(:invalid_input, "licensePlate.parse", "licensePlate.R3") { LP.parse("ABC1\u00c723") }
  end

  def test_parse_names_r1_and_r4_for_a_bad_length_or_shape
    assert_error(:invalid_input, "licensePlate.parse", "licensePlate.R1") { LP.parse("ABC123") }
    assert_error(:invalid_input, "licensePlate.parse", "licensePlate.R4") { LP.parse("ABC1DE3") }
    assert_error(:invalid_input, "licensePlate.parse", "licensePlate.R1") { LP.parse(nil) }
  end

  def test_a_symbol_is_r2_before_a_non_ascii_letter
    assert_error(:invalid_input, "licensePlate.format", "licensePlate.R2") { LP.format("ABÇ!D23") }
    assert_error(:invalid_input, "licensePlate.parse", "licensePlate.R2") { LP.parse("ABÇ!D23") }
  end

  def test_a_non_ascii_letter_is_r3
    assert_error(:invalid_input, "licensePlate.format", "licensePlate.R3") { LP.format("ABÇ1D2") }
    assert_error(:invalid_input, "licensePlate.parse", "licensePlate.R3") { LP.parse("ABÇ1D2") }
  end
end
