# frozen_string_literal: true

require "test_helper"

class GtinTest < Minitest::Test
  GTIN = BrasilInterface::Gtin

  def test_valid_accepts_gtin_8_12_13_and_14_with_the_check_digit_right
    ["73513537", "036000291452", "6291041500213", "10614141000415", "4006381333931", "04006381333931"].each do |value|
      assert GTIN.valid?(value)
    end
  end

  def test_valid_is_false_for_a_wrong_check_digit
    ["6291041500214", "73513538", "6291041500210"].each do |value|
      refute GTIN.valid?(value), value
    end
  end

  def test_a_zero_weighted_sum_gives_check_digit_0_not_10
    ["50000050", "00000000"].each { |value| assert GTIN.valid?(value) }
    refute GTIN.valid?("50000058")
  end

  def test_the_check_digit_of_a_zero_weighted_sum_is_0
    assert_equal "0", GTIN.get_info("50000050").check_digit
  end

  def test_valid_accepts_only_lengths_8_12_13_and_14
    ["1234567", "123456789", "1234567890", "36000291452", "123456789012345"].each do |value|
      refute GTIN.valid?(value), value
    end
  end

  def test_valid_removes_spaces
    ["4 006 381 333 931", "  4006381333931\t"].each { |value| assert GTIN.valid?(value) }
  end

  def test_valid_rejects_hyphens_dots_and_full_width_digits
    ["4006-381-333931", "4006.381.333931", "４００６３８１３３３９３１"].each do |value|
      refute GTIN.valid?(value), value
    end
  end

  def test_valid_is_false_for_an_empty_value_an_over_long_value_and_a_non_string
    ["", "   ", "0" * 257, 4_006_381_333_931, nil].each do |value|
      refute GTIN.valid?(value), value.inspect
    end
  end

  def test_get_info_gives_the_type_from_the_length_the_value_and_the_check_digit
    {
      "73513537" => GTIN::GtinInfo.new(type: "GTIN-8", value: "73513537", check_digit: "7"),
      "036000291452" => GTIN::GtinInfo.new(type: "GTIN-12", value: "036000291452", check_digit: "2"),
      "6291041500213" => GTIN::GtinInfo.new(type: "GTIN-13", value: "6291041500213", check_digit: "3"),
      "04006381333931" => GTIN::GtinInfo.new(type: "GTIN-14", value: "04006381333931", check_digit: "1"),
      "4 006 381 333 931" => GTIN::GtinInfo.new(type: "GTIN-13", value: "4006381333931", check_digit: "1")
    }.each do |value, info|
      assert_equal info, GTIN.get_info(value), value
    end
  end

  def test_get_info_a_wrong_length_is_gtin_r1
    assert_error :invalid_input, "gtin.getInfo", "gtin.R1" do
      GTIN.get_info("1234567")
    end
    assert_error :invalid_input, "gtin.getInfo", "gtin.R1" do
      GTIN.get_info("")
    end
  end

  def test_get_info_a_wrong_check_digit_is_gtin_r3
    assert_error :invalid_check_digit, "gtin.getInfo", "gtin.R3" do
      GTIN.get_info("6291041500214")
    end
  end
end
