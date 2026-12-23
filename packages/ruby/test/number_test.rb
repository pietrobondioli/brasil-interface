# frozen_string_literal: true

require "test_helper"

class NumberTest < Minitest::Test
  NUMBER = BrasilInterface::Number

  def test_writes_small_numbers_with_the_join_e
    {"0" => "zero", "1" => "um", "19" => "dezenove", "21" => "vinte e um", "100" => "cem",
     "101" => "cento e um", "999" => "novecentos e noventa e nove"}.each do |value, words|
      assert_equal words, NUMBER.convert_to_words(value)
    end
  end

  def test_writes_thousands_millions_and_billions
    {"1205" => "mil duzentos e cinco", "1001" => "mil e um", "1101" => "mil cento e um",
     "1000100" => "um milhão e cem", "2000000" => "dois milhões", "2000000000" => "dois bilhões"}.each do |value, words|
      assert_equal words, NUMBER.convert_to_words(value)
    end
  end

  def test_fourteen_takes_either_spelling
    assert_equal "quatorze", NUMBER.convert_to_words("14")
    assert_equal "catorze", NUMBER.convert_to_words("14", fourteen: :catorze)
    assert_equal "duzentos e catorze", NUMBER.convert_to_words("214", fourteen: :catorze)
  end

  def test_feminine_turns_the_units_and_the_hundreds_feminine_before_mil
    {"1" => "uma", "2" => "duas", "202" => "duzentas e duas", "2000" => "duas mil",
     "2000000" => "dois milhões", "3" => "três"}.each do |value, words|
      assert_equal words, NUMBER.convert_to_words(value, gender: :feminine)
    end
  end

  def test_strips_spaces_and_leading_zeros
    assert_equal "sete", NUMBER.convert_to_words("  007  ")
    assert_equal "zero", NUMBER.convert_to_words("000")
  end

  def test_rejects_a_value_that_is_not_digits
    ["", "   ", "1 2", "1,5", "-1", "1a", 12, nil].each do |value|
      assert_error :invalid_input, "number.convertToWords", "number.R1" do
        NUMBER.convert_to_words(value)
      end
    end
  end

  def test_rejects_a_value_over_the_cap
    assert_error :invalid_input, "number.convertToWords", "number.R2" do
      NUMBER.convert_to_words("1" * 257)
    end
  end

  def test_rejects_ten_to_the_twelfth_and_more
    assert_error :out_of_range, "number.convertToWords", "number.R10" do
      NUMBER.convert_to_words("1000000000000")
    end
  end

  def test_rejects_a_wrong_option_before_the_value
    assert_error :invalid_argument, "number.convertToWords", "C-OPT-2" do
      NUMBER.convert_to_words("x", gender: :neuter)
    end
    assert_error :invalid_argument, "number.convertToWords", "C-OPT-2" do
      NUMBER.convert_to_words("1", fourteen: :treze)
    end
  end
end
