# frozen_string_literal: true

require "test_helper"

class TextTest < Minitest::Test
  TEXT = BrasilInterface::Text

  def test_capitalize_upper_cases_only_the_first_letter
    {"josé da silva" => "José da silva", "ação" => "Ação", "ü" => "Ü", "" => ""}.each do |value, text|
      assert_equal text, TEXT.capitalize(value)
    end
  end

  def test_capitalize_never_uses_locale_rules
    assert_equal "ısso", TEXT.capitalize("ısso")
    assert_equal "ßa", TEXT.capitalize("ßa")
  end

  def test_capitalize_does_not_trim
    assert_equal "  abc", TEXT.capitalize("  abc")
  end

  def test_capitalize_leaves_an_astral_first_character_alone
    assert_equal "😀abc", TEXT.capitalize("😀abc")
  end

  def test_remove_accents_folds_the_table_letters_only
    {"ação" => "acao", "ÇÉÍÓÚ" => "CEIOU", "ÀÂÃÄÊÔÕÜ" => "AAAAEOOU", "ñ ß ı" => "ñ ß ı"}.each do |value, text|
      assert_equal text, TEXT.remove_accents(value)
    end
  end

  def test_accepts_256_code_points_and_counts_astral_ones_once
    assert_equal 256, TEXT.remove_accents("😀" * 256).length
    assert_error :invalid_input, "text.capitalize", "text.R5" do
      TEXT.capitalize("😀" * 257)
    end
  end

  def test_rejects_bytes_that_are_not_utf8_and_encoded_surrogates
    ["\xFF", "a\xED\xA0\x80"].each do |value|
      assert_error :invalid_input, "text.capitalize", "text.R5" do
        TEXT.capitalize(value)
      end
    end
    assert_equal "\u{1F600}", TEXT.capitalize("\u{1F600}")
  end

  def test_rejects_a_value_that_is_not_a_string
    assert_error :invalid_input, "text.capitalize", "text.R5" do
      TEXT.capitalize(nil)
    end
    assert_error :invalid_input, "text.removeAccents", "text.R5" do
      TEXT.remove_accents(12)
    end
  end
end
