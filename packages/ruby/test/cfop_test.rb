# frozen_string_literal: true

require "test_helper"

class CfopTest < Minitest::Test
  CFOP = BrasilInterface::Cfop

  def test_accepts_a_code_with_or_without_the_dot_and_with_spaces_at_the_ends
    assert CFOP.valid?("5.102")
    assert CFOP.valid?("5102")
    assert CFOP.valid?(" 5 102 ")
  end

  def test_accepts_other_codes_of_the_table
    ["1.255", "5.949"].each { |v| assert CFOP.valid?(v) }
  end

  def test_rejects_group_rows_and_groups_4_and_9
    ["1.100", "5.900", "4.102", "9.102"].each { |v| refute CFOP.valid?(v) }
  end

  def test_rejects_a_wrong_length_a_stray_character_and_an_empty_value
    ["5.99", "5.9999", "5,102", "\uFF15.\uFF11\uFF10\uFF12", ""].each { |v| refute CFOP.valid?(v) }
  end

  def test_a_value_that_is_not_a_string_or_is_over_256_characters_is_false
    refute CFOP.valid?(nil)
    refute CFOP.valid?("5" * 257)
  end

  def test_get_returns_the_record_of_a_code
    assert_equal({code: "1.101", description: "Compra para industrialização ou produção rural.", direction: "inbound", destination: "state"},
      CFOP.get("1.101").to_h)
    assert_equal "5.102", CFOP.get("5102").code
    assert_equal ["outbound", "state"], CFOP.get("5102").to_h.values_at(:direction, :destination)
  end

  def test_get_gives_the_destination_from_the_first_digit
    assert_equal ["inbound", "otherStates"], CFOP.get("2.101").to_h.values_at(:direction, :destination)
    assert_equal ["inbound", "abroad"], CFOP.get("3.101").to_h.values_at(:direction, :destination)
    assert_equal ["outbound", "otherStates"], CFOP.get("6.101").to_h.values_at(:direction, :destination)
  end

  def test_get_gives_the_wording_in_force_of_7_667
    assert_equal({code: "7.667", description: "Saída de combustíveis ou lubrificantes a consumidor ou usuário final.",
                  direction: "outbound", destination: "abroad"}, CFOP.get("7.667").to_h)
  end

  def test_get_gives_nil_for_a_group_row_an_unknown_code_a_malformed_key_and_a_value_that_is_not_a_string
    ["1.100", "4.102", "5.9999", "", nil].each { |v| assert_nil CFOP.get(v) }
  end

  def test_format_gives_x_xxx_for_a_valid_shape
    assert_equal "5.102", CFOP.format("5102")
    assert_equal "5.102", CFOP.format(" 5 102 ")
    assert_equal "9.102", CFOP.format("9102")
  end

  def test_format_a_wrong_length_or_a_letter_is_r1
    ["510", "5x02"].each { |v| assert_error(:invalid_input, "cfop.format", "cfop.R1") { CFOP.format(v) } }
  end

  def test_format_another_symbol_is_r2
    assert_error(:invalid_input, "cfop.format", "cfop.R2") { CFOP.format("5,102") }
  end

  def test_format_a_value_that_is_not_a_string_is_r1
    assert_error(:invalid_input, "cfop.format", "cfop.R1") { CFOP.format(nil) }
  end

  def test_parse_returns_the_4_digit_canonical_form
    assert_equal "5102", CFOP.parse("5.102")
    assert_equal "9102", CFOP.parse("9.102")
  end

  def test_parse_does_not_check_the_table
    assert_error(:invalid_input, "cfop.parse", "cfop.R1") { CFOP.parse("5.9999") }
    assert_error(:invalid_input, "cfop.parse", "cfop.R2") { CFOP.parse("5/102") }
  end
end
