# frozen_string_literal: true

require "test_helper"

class LegalNatureTest < Minitest::Test
  LEGAL_NATURE = BrasilInterface::LegalNature

  def test_accepts_a_code_with_or_without_the_hyphen_and_with_spaces_at_the_ends_and_inside
    assert LEGAL_NATURE.valid?("206-2")
    assert LEGAL_NATURE.valid?("2062")
    assert LEGAL_NATURE.valid?(" 2 06-2 ")
    assert LEGAL_NATURE.valid?("\u00A02062\u3000")
  end

  def test_accepts_the_code_at_the_cap_counted_before_the_trim
    assert LEGAL_NATURE.valid?("2062#{" " * 252}")
    refute LEGAL_NATURE.valid?("#{" " * 253}2062")
  end

  def test_rejects_codes_outside_the_table_and_wrong_shapes
    ["1000", "0000", "2062x", "206.2", "206-", "20622", "206", "\uFF12\uFF10\uFF16\uFF12", "2\n062", "", "2_062"].each do |v|
      refute LEGAL_NATURE.valid?(v), v.inspect
    end
  end

  def test_a_value_that_is_not_text_or_is_over_256_characters_is_false
    refute LEGAL_NATURE.valid?(nil)
    refute LEGAL_NATURE.valid?(2062)
    refute LEGAL_NATURE.valid?("2062" * 65)
  end

  def test_get_returns_the_record_and_the_category_of_a_code
    info = LEGAL_NATURE.get("2062")
    assert_equal ["2062", "Sociedade Empresária Limitada", "2"], [info.code, info.description, info.category]
    assert_equal "1015", LEGAL_NATURE.get("101-5").code
  end

  def test_get_and_get_description_give_nil_for_a_value_outside_the_table
    assert_nil LEGAL_NATURE.get("1000")
    assert_nil LEGAL_NATURE.get(nil)
    assert_nil LEGAL_NATURE.get_description("206")
    assert_equal "Sociedade Empresária Limitada", LEGAL_NATURE.get_description("206-2")
  end

  def test_format_prints_the_hyphen_and_checks_only_the_shape
    assert_equal "206-2", LEGAL_NATURE.format("2062")
    assert_equal "100-0", LEGAL_NATURE.format("1000")
    error = assert_raises(BrasilInterface::Error) { LEGAL_NATURE.format("206.2") }
    assert_equal [:invalid_input, "legalNature.format", "legalNature.R8"], [error.kind, error.function, error.rule]
    assert_raises(BrasilInterface::Error) { LEGAL_NATURE.format(nil) }
    assert_raises(BrasilInterface::Error) { LEGAL_NATURE.format("2062" * 65) }
  end

  def test_parse_gives_the_four_digits
    assert_equal "2062", LEGAL_NATURE.parse("206-2")
    error = assert_raises(BrasilInterface::Error) { LEGAL_NATURE.parse("20622") }
    assert_equal [:invalid_input, "legalNature.parse", "legalNature.R8"], [error.kind, error.function, error.rule]
  end

  def test_generate_gives_one_code_of_the_table
    20.times { assert LEGAL_NATURE.valid?(LEGAL_NATURE.generate) }
    assert_match(/\A[0-9]{4}\z/, LEGAL_NATURE.generate)
  end

  def test_list_gives_the_92_records_in_code_order
    codes = LEGAL_NATURE.list.map(&:code)
    assert_equal 92, codes.length
    assert_equal codes.sort, codes
  end

  def test_list_by_category_gives_one_category_and_trims_it
    assert_equal 32, LEGAL_NATURE.list_by_category("1").length
    assert_equal ["5"], LEGAL_NATURE.list_by_category("5").map(&:category).uniq
    assert_equal 6, LEGAL_NATURE.list_by_category(" 4 ").length
    assert_equal 32, LEGAL_NATURE.list_by_category("#{" " * 256}1").length
  end

  def test_list_by_category_rejects_anything_that_is_not_one_to_five
    [nil, "0", "6", "", "15", "1.0", "\u0661"].each do |v|
      error = assert_raises(BrasilInterface::Error) { LEGAL_NATURE.list_by_category(v) }
      assert_equal [:invalid_argument, "legalNature.listByCategory", "legalNature.R10", "category"],
        [error.kind, error.function, error.rule, error.field], v.inspect
    end
  end
end
