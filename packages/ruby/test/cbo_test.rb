# frozen_string_literal: true

require "test_helper"

class CboTest < Minitest::Test
  CBO = BrasilInterface::Cbo

  def test_parse_accepts_six_digits
    assert_equal "010105", CBO.parse("010105")
    assert_equal "010105", CBO.parse("010105\n")
  end

  def test_parse_accepts_the_printed_form_with_spaces_anywhere
    assert_equal "010105", CBO.parse("0101-05")
    assert_equal "010105", CBO.parse(" 0101 - 05 ")
    assert_equal "010105", CBO.parse("010 105")
  end

  def test_format_gives_the_printed_mask_and_does_not_check_the_list
    assert_equal "6125-10", CBO.format("612510")
    assert_equal "0101-06", CBO.format("010106")
  end

  def test_a_dot_or_a_hyphen_off_its_place_or_another_symbol_is_r2
    ["0101.05", "010-105", "01010-5", "010105-", "0101\n05"].each do |value|
      assert_error :invalid_input, "cbo.parse", "cbo.R2" do
        CBO.parse(value)
      end
    end
  end

  def test_a_wrong_length_or_an_ascii_letter_is_r1
    ["01010", "0101050", "0101-5", "0101O5", "", "   "].each do |value|
      assert_error :invalid_input, "cbo.format", "cbo.R1" do
        CBO.format(value)
      end
    end
  end

  def test_a_non_ascii_digit_or_an_accent_is_a_symbol_r2
    ["０１０１０５", "010105é"].each do |value|
      assert_error :invalid_input, "cbo.format", "cbo.R2" do
        CBO.format(value)
      end
    end
  end

  def test_the_cap_comes_before_the_symbol_check
    assert_error :invalid_input, "cbo.parse", "cbo.R1" do
      CBO.parse(".#{" " * 256}")
    end
    assert_error :invalid_input, "cbo.parse", "cbo.R2" do
      CBO.parse("01.A")
    end
  end

  def test_the_cap_counts_code_points_before_the_trim
    assert CBO.valid?("010105#{" " * 250}")
    refute CBO.valid?("010105#{" " * 251}")
  end

  def test_the_cap_counts_astral_code_points
    astral = "\u{1F642}"
    assert_error :invalid_input, "cbo.parse", "cbo.R2" do
      CBO.parse(".#{astral * 129}")
    end
    assert_error :invalid_input, "cbo.parse", "cbo.R1" do
      CBO.parse(".#{astral * 256}")
    end
  end

  def test_valid_is_false_for_a_value_that_is_not_text
    refute CBO.valid?(nil)
    refute CBO.valid?(10_105)
  end

  def test_get_is_nil_for_a_value_that_is_not_text_or_is_malformed
    assert_nil CBO.get(nil)
    assert_nil CBO.get("0101.05")
  end

  def test_get_returns_the_record_of_a_code_in_the_list
    assert_equal CBO::CboInfo.new(code: "010105", title: "Oficial general da aeronáutica"), CBO.get("0101-05")
    assert_equal "Economista", CBO.get("251205").title
  end

  def test_a_code_not_in_the_list_is_not_valid
    assert_nil CBO.get("010106")
    refute CBO.valid?("010106")
  end

  def test_the_table_holds_2694_codes_each_valid_with_its_title
    rows = BrasilInterface::Tables::CBO_CBO

    assert_equal 2694, rows.length
    assert_empty rows.reject { |code, _title| CBO.valid?(code) }
    assert_equal rows.map { |code, title| CBO::CboInfo.new(code:, title:) }, rows.map { |code, _title| CBO.get(code) }
  end
end
