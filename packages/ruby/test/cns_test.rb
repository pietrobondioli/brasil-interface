# frozen_string_literal: true

require "test_helper"

class CnsTest < Minitest::Test
  CNS = BrasilInterface::Cns

  def test_valid_accepts_a_definitive_number_with_remainder_other_than_0_or_1
    assert CNS.valid?("123456789010000")
    assert CNS.valid?("200055910360003")
    assert CNS.valid?("111111111110000")
  end

  def test_valid_accepts_the_remainder_0_case
    assert CNS.valid?("100700000000000")
  end

  def test_valid_accepts_the_remainder_1_case
    assert CNS.valid?("100000000060018")
  end

  def test_valid_accepts_spaces_and_outer_whitespace
    assert CNS.valid?("123 456 789 010 000")
    assert CNS.valid?("  123456789010000\t")
  end

  def test_valid_accepts_provisional_numbers_whose_weighted_sum_is_a_multiple_of_11
    assert CNS.valid?("700000000000005")
    assert CNS.valid?("898001161218361")
    assert CNS.valid?("900012345678906")
  end

  def test_valid_is_false_for_a_wrong_check_digit
    ["123456789010001", "111111111111111", "100700000000001", "100000000060010", "700000000000006"].each do |value|
      refute CNS.valid?(value), value
    end
  end

  def test_valid_is_false_for_a_wrong_prefix
    refute CNS.valid?("100700000001000")
    refute CNS.valid?("100000000060008")
    refute CNS.valid?("123456789011000")
  end

  def test_valid_is_false_for_a_first_digit_with_no_type
    refute CNS.valid?("000000000000000")
    refute CNS.valid?("300000000000000")
  end

  def test_valid_is_false_for_a_bad_shape
    ["123.456.789-010000", "１２３４５６７８９０１００００", "12345678901000", "", "1" * 257, nil].each do |value|
      refute CNS.valid?(value), value.inspect
    end
  end

  def test_format_gives_the_fifteen_digits_with_no_mask
    assert_equal "123456789010000", CNS.format("123 456 789 010 000")
  end

  def test_format_does_not_check_the_check_digits
    assert_equal "123456789010001", CNS.format("123456789010001")
  end

  def test_parse_gives_the_fifteen_digits_with_no_check
    assert_equal "100000000060010", CNS.parse("  100000000060010  ")
    assert_equal "700000000000006", CNS.parse("700000000000006")
  end

  def test_a_wrong_length_is_cns_r1
    assert_error :invalid_input, "cns.format", "cns.R1" do
      CNS.format("12345")
    end
    assert_error :invalid_input, "cns.parse", "cns.R1" do
      CNS.parse("")
    end
  end

  def test_a_non_digit_is_cns_r2
    assert_error :invalid_input, "cns.format", "cns.R2" do
      CNS.format("123.456.789-010000")
    end
    assert_error :invalid_input, "cns.parse", "cns.R2" do
      CNS.parse("１２３４５６７８９０１００００")
    end
  end
end
