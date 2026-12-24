# frozen_string_literal: true

require "test_helper"

class IbanTest < Minitest::Test
  IBAN = BrasilInterface::Iban
  VALID = "BR1800360305000010009795493C1"
  HOLDER_ZERO = "BR4500360305000010009795493C0"
  TYPE_ONE = "BR450036030500001000979549311"

  def test_valid_accepts_a_valid_iban
    assert IBAN.valid?(VALID)
    assert IBAN.valid?("BR9200000000000010000000001C1")
  end

  def test_valid_accepts_grouped_and_lower_case_forms
    assert IBAN.valid?("BR18 0036 0305 0000 1000 9795 493C 1")
    assert IBAN.valid?("br1800360305000010009795493c1")
  end

  def test_valid_accepts_any_ascii_account_type_and_holder
    assert IBAN.valid?(HOLDER_ZERO)
    assert IBAN.valid?(TYPE_ONE)
  end

  def test_valid_is_false_for_a_wrong_check_pair_or_a_bad_check
    ["BR9800360305000010009795493C1", "BR0000360305000010009795493C1", "BR0100360305000010009795493C1",
      "BR1800360305000020009795493C1"].each do |value|
      refute IBAN.valid?(value), value
    end
  end

  def test_valid_is_false_for_another_country_or_a_wrong_length
    ["PT1800360305000010009795493C1", "BR1800360305000010009795493", "BR1800360305000010009795493C10",
      "", "BR#{"1" * 255}", nil].each do |value|
      refute IBAN.valid?(value), value.inspect
    end
  end

  def test_valid_is_false_for_a_dotted_value
    refute IBAN.valid?("BR18.0036.0305.0000.1000.9795.493C.1")
  end

  def test_format_groups_the_canonical_form_in_fours
    assert_equal "BR18 0036 0305 0000 1000 9795 493C 1", IBAN.format("br1800360305000010009795493c1")
  end

  def test_parse_gives_the_twenty_nine_character_canonical_form
    assert_equal VALID, IBAN.parse("BR18 0036 0305 0000 1000 9795 493C 1")
  end

  def test_format_a_wrong_prefix_is_iban_r2
    assert_error :invalid_input, "iban.format", "iban.R2" do
      IBAN.format("PT1800360305000010009795493C1")
    end
  end

  def test_parse_a_wrong_shape_is_iban_r1
    assert_error :invalid_input, "iban.parse", "iban.R1" do
      IBAN.parse("BR1800360305000010009795493")
    end
  end

  def test_get_info_a_wrong_shape_is_iban_r1
    assert_error :invalid_input, "iban.getInfo", "iban.R1" do
      IBAN.get_info("")
    end
  end

  def test_get_info_gives_the_ispb_branch_and_account
    info = IBAN.get_info("BR9200000000000010000000001C1")

    assert_equal ["00000000", "00001", "0000000001"], [info.ispb, info.branch, info.account]
  end

  def test_get_info_gives_the_account_type_and_holder
    info = IBAN.get_info("br1800360305000010009795493c1")

    assert_equal ["C", "1"], [info.account_type, info.holder]
    assert_equal "0", IBAN.get_info(HOLDER_ZERO).holder
    assert_equal "1", IBAN.get_info(TYPE_ONE).account_type
  end

  def test_get_info_names_r3_when_the_pair_is_out_of_range
    assert_error :invalid_check_digit, "iban.getInfo", "iban.R3" do
      IBAN.get_info("BR0000360305000010009795493C1")
    end
  end

  def test_get_info_names_r4_when_the_mod_97_is_wrong
    assert_error :invalid_check_digit, "iban.getInfo", "iban.R4" do
      IBAN.get_info("BR9800360305000010009795493C1")
    end
  end
end
