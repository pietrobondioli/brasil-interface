# frozen_string_literal: true

require "test_helper"

class NcmTest < Minitest::Test
  NCM = BrasilInterface::Ncm

  def test_accepts_an_item_with_dots_without_them_or_with_spaces_anywhere
    assert NCM.valid?("0101.21.00")
    assert NCM.valid?("01012100")
    assert NCM.valid?("0101 21 00")
  end

  def test_accepts_an_item_with_other_separators_and_spaces
    assert NCM.valid?("0101 .21.00")
    assert NCM.valid?(" 9706.90.00 ")
  end

  def test_rejects_a_dot_outside_the_printed_places_on_a_complete_code
    refute NCM.valid?("0101.2100")
    refute NCM.valid?("101.21000")
  end

  def test_format_and_parse_raise_invalid_input_with_rule_r3_for_a_dot_out_of_place
    assert_error(:invalid_input, "ncm.format", "ncm.R3") { NCM.format("0101.2100") }
    assert_error(:invalid_input, "ncm.parse", "ncm.R3") { NCM.parse("101.21000") }
  end

  def test_rejects_a_heading_a_subheading_a_subdivision_an_unknown_item_and_a_letter
    ["0101.2", "0101.21", "0102.29.1", "0101.21.01", "0101.21.00 Ex 01", "0101.21.0A", ""].each do |v|
      refute NCM.valid?(v)
    end
  end

  def test_a_value_that_is_not_a_string_or_is_over_256_characters_is_false
    refute NCM.valid?(nil)
    refute NCM.valid?("0" * 257)
  end

  def test_format_gives_nnnn_nn_nn
    assert_equal "0101.21.00", NCM.format("01012100")
    assert_equal "0101.21.01", NCM.format("0101.21.01")
    assert_equal "0101.21.00", NCM.format(" 0101 21 00 ")
  end

  def test_parse_gives_the_eight_digits
    assert_equal "01012100", NCM.parse("0101.21.00")
    assert_equal "01012100", NCM.parse(" 0101 21 00 ")
    assert_equal "01012101", NCM.parse("0101.21.01")
  end

  def test_format_and_parse_raise_invalid_input_with_rule_r1_for_the_wrong_shape
    ["0101.21", "0101-21.00", "", "0" * 257, nil].each do |v|
      assert_error(:invalid_input, "ncm.format", "ncm.R1") { NCM.format(v) }
      assert_error(:invalid_input, "ncm.parse", "ncm.R1") { NCM.parse(v) }
    end
  end
end
