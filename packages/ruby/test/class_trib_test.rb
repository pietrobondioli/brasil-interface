# frozen_string_literal: true

require "test_helper"

class ClassTribTest < Minitest::Test
  CLASS_TRIB = BrasilInterface::ClassTrib

  def test_accepts_six_digits_with_spaces_at_any_place_and_at_the_ends
    assert CLASS_TRIB.valid?("000001")
    assert CLASS_TRIB.valid?(" 410999 ")
    assert CLASS_TRIB.valid?("41 0999")
  end

  def test_accepts_another_code_of_the_table
    assert CLASS_TRIB.valid?("000006")
  end

  def test_rejects_a_code_not_on_the_page_a_wrong_length_a_hyphen_a_dot_and_a_letter
    ["000007", "999999", "000-001", "000.001", "00001", "0000\u00E91", ""].each { |v| refute CLASS_TRIB.valid?(v) }
  end

  def test_a_value_that_is_not_a_string_or_is_over_256_characters_is_false
    refute CLASS_TRIB.valid?(nil)
    refute CLASS_TRIB.valid?("0" * 257)
  end

  def test_get_returns_the_record_with_its_cst_and_validity
    assert_equal({code: "550029", description: "Zona de Processamento de Exportação", cst: "550",
      valid_from: "2026-01-01", valid_until: nil}, CLASS_TRIB.get("550029").to_h)
    assert_equal ["410999", "410"], CLASS_TRIB.get("41 0999").to_h.values_at(:code, :cst)
  end

  def test_get_keeps_an_ended_code_with_its_end_date
    assert CLASS_TRIB.valid?("220001")
    assert_equal ["2025-05-05", "2026-01-01"], CLASS_TRIB.get("220001").to_h.values_at(:valid_from, :valid_until)
  end

  def test_get_gives_nil_for_an_unknown_code_a_malformed_key_and_a_value_that_is_not_a_string
    ["000007", "000-001", "", nil].each { |v| assert_nil CLASS_TRIB.get(v) }
  end
end
