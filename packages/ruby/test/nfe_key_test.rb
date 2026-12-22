# frozen_string_literal: true

require "test_helper"

class NfeKeyTest < Minitest::Test
  KEY = BrasilInterface::NfeKey
  VALID = "35260711222333000181550010000000011000000013"

  def test_valid_after_normalisation
    assert KEY.valid?(VALID)
    assert KEY.valid?("3526 0711 2223 3300 0181 5500 1000 0000 0110 0000 0013")
    assert KEY.valid?("35260712abc34501de35550010000000011100000008")
  end

  def test_a_wrong_check_digit_is_false
    refute KEY.valid?("35260711222333000181550010000000011000000014")
  end

  def test_a_wrong_shape_is_false
    refute KEY.valid?("3526071122233300018155001000000001100000001")
    refute KEY.valid?("")
    refute KEY.valid?("3526-0711222333000181550010000000011000000013")
  end

  def test_a_value_that_is_not_text_or_too_long_is_false
    refute KEY.valid?(nil)
    refute KEY.valid?("1" * 257)
  end

  def test_format_groups_the_key_in_fours
    assert_equal "3526 0711 2223 3300 0181 5500 1000 0000 0110 0000 0013", KEY.format(VALID)
  end

  def test_parse_returns_the_upper_case_canonical_form
    assert_equal "35260712ABC34501DE35550010000000011100000008", KEY.parse("35260712abc34501de35550010000000011100000008")
  end

  def test_get_info_reads_the_fields
    assert_equal({uf: "35", year_month: "2026-07", issuer: "11222333000181", model: "55", series: "001", number: "000000001",
                  emission_type: "1", numeric_code: "00000001", check_digit: "3"}, KEY.get_info(VALID).to_h)
  end

  def test_get_info_rejects_a_wrong_check_digit_with_r5
    assert_error(:invalid_check_digit, "nfeKey.getInfo", "nfeKey.R5") { KEY.get_info("35260711222333000181550010000000011000000014") }
  end

  def test_a_wrong_length_is_r1
    assert_error(:invalid_input, "nfeKey.format", "nfeKey.R1") { KEY.format("3526071122233300018155001000000001100000001") }
    assert_error(:invalid_input, "nfeKey.parse", "nfeKey.R1") { KEY.parse("1" * 257) }
    assert_error(:invalid_input, "nfeKey.getInfo", "nfeKey.R1") { KEY.get_info(nil) }
  end

  def test_a_symbol_is_r2
    assert_error(:invalid_input, "nfeKey.parse", "nfeKey.R2") { KEY.parse("@5260711222333000181550010000000011000000013") }
  end

  def test_a_letter_that_is_not_ascii_or_a_letter_in_a_digit_position_is_r4
    assert_error(:invalid_input, "nfeKey.parse", "nfeKey.R4") { KEY.parse("é5260711222333000181550010000000011000000013") }
    assert_error(:invalid_input, "nfeKey.parse", "nfeKey.R4") { KEY.parse("A5260711222333000181550010000000011000000013") }
  end
end
