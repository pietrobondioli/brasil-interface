# frozen_string_literal: true

require "test_helper"

class CestTest < Minitest::Test
  CEST = BrasilInterface::Cest

  def test_formats_7_digits_as_ss_iii_ss_with_or_without_separators
    assert_equal "01.001.00", CEST.format("0100100")
    assert_equal "01.001.00", CEST.format(" 01 001 00 ")
    assert_equal "99.999.99", CEST.format("99.999.99")
  end

  def test_a_wrong_length_or_a_letter_is_r1
    ["01.001.0", "01.001.0A", ""].each { |v| assert_error(:invalid_input, "cest.format", "cest.R1") { CEST.format(v) } }
  end

  def test_another_symbol_is_r3
    assert_error(:invalid_input, "cest.format", "cest.R3") { CEST.format("01/001/00") }
  end

  def test_a_value_that_is_not_a_string_is_r1
    assert_error(:invalid_input, "cest.format", "cest.R1") { CEST.format(nil) }
  end

  def test_parse_returns_the_7_digit_canonical_form
    assert_equal "0100100", CEST.parse("01.001.00")
    assert_equal "0100100", CEST.parse("0100100")
    assert_equal "2700000", CEST.parse("27.000.00")
  end

  def test_parse_a_wrong_length_is_r1
    assert_error(:invalid_input, "cest.parse", "cest.R1") { CEST.parse("01.001.0") }
  end

  def test_valid_is_true_only_for_an_item_in_force
    assert CEST.valid?("03.010.00")
    refute CEST.valid?("01.110.00")
  end

  def test_get_reads_the_record_of_an_item_in_force
    info = CEST.get("01.001.00")

    assert_equal "0100100", info.cest
    assert_equal [["II", "1.0", ["3815.12.10", "3815.12.90"]]], info.items.map { |i| [i.annex, i.item, i.ncm] }
    assert_nil CEST.get("01.110.00")
  end
end
