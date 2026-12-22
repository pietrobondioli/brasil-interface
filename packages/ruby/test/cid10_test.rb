# frozen_string_literal: true

require "test_helper"

class Cid10Test < Minitest::Test
  CID10 = BrasilInterface::Cid10

  def test_valid_accepts_a_subcategory_with_or_without_the_dot
    assert CID10.valid?("A00.0")
    assert CID10.valid?("A000")
  end

  def test_valid_ignores_case_and_outer_spaces
    assert CID10.valid?(" a00.0 ")
    assert CID10.valid?("U80.1")
  end

  def test_valid_accepts_a_category_with_no_subdivision
    assert CID10.valid?("A09")
    assert CID10.valid?("B99")
  end

  def test_valid_is_false_for_a_code_not_in_the_list
    refute CID10.valid?("A00")
    refute CID10.valid?("U80")
  end

  def test_valid_is_false_for_a_wrong_shape
    ["A.00", "A0000", "1A00", "A0O.0", "Ａ00.0", "A!00", "", "A#{"0" * 256}", nil].each do |value|
      refute CID10.valid?(value), value.inspect
    end
  end

  def test_format_gives_aaa_d_for_four_characters
    assert_equal "A00.0", CID10.format("A00.0")
    assert_equal "A00.0", CID10.format("a000")
  end

  def test_format_gives_aaa_for_three_characters
    assert_equal "A09", CID10.format("A.09")
    assert_equal "A00", CID10.format("A00")
  end

  def test_parse_gives_the_canonical_form_with_no_dot
    assert_equal "A000", CID10.parse("A00.0")
    assert_equal "U801", CID10.parse(" U80.1 ")
    assert_equal "A09", CID10.parse("a09")
  end

  def test_a_letter_or_digit_out_of_place_is_r1
    assert_error :invalid_input, "cid10.format", "cid10.R1" do
      CID10.format("A0000")
    end
    assert_error :invalid_input, "cid10.parse", "cid10.R1" do
      CID10.parse("A0O.0")
    end
  end

  def test_a_symbol_is_r2_and_a_number_that_is_not_a_digit_is_r1
    assert_error :invalid_input, "cid10.format", "cid10.R2" do
      CID10.format("A!00")
    end
    assert_error :invalid_input, "cid10.parse", "cid10.R2" do
      CID10.parse("A\u00A700")
    end
    assert_error :invalid_input, "cid10.parse", "cid10.R1" do
      CID10.parse("A\u00B200")
    end
  end

  def test_a_value_over_the_cap_is_r1
    assert_error :invalid_input, "cid10.format", "cid10.R1" do
      CID10.format("A#{"0" * 300}")
    end
  end

  def test_get_returns_the_record_with_empty_flags_as_nil
    assert_equal CID10::Cid10Info.new(code: "A000", description: "Cólera devida a Vibrio cholerae 01, biótipo cholerae",
      classif: nil, restr_sexo: nil, causa_obito: nil), CID10.get("A00.0")
  end

  def test_get_finds_a_code_in_the_list
    refute_nil CID10.get("Z99.9")
  end

  def test_get_gives_the_classif_flag
    assert_equal ["*", nil, nil], flags("D630")
    assert_equal ["+", nil, nil], flags("A065")
  end

  def test_get_gives_the_restr_sexo_and_causa_obito_flags
    assert_equal [nil, "F", nil], flags("A34")
    assert_equal ["+", "M", nil], flags("B260")
    assert_equal [nil, nil, "N"], flags("A311")
  end

  def test_get_is_nil_for_an_absent_or_malformed_key
    ["A00", "", "1A00", nil].each do |value|
      assert_nil CID10.get(value), value.inspect
    end
  end

  private

  def flags(code)
    record = CID10.get(code)
    [record.classif, record.restr_sexo, record.causa_obito]
  end
end
