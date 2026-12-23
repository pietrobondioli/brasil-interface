# frozen_string_literal: true

require "test_helper"

class PhoneTest < Minitest::Test
  Phone = BrasilInterface::Phone

  def test_valid_fixed_and_mobile_with_separators
    assert Phone.valid?("11 3333-3333")
    assert Phone.valid?("(11) 99999-9999")
    assert Phone.valid?("55 3333-3333")
  end

  def test_valid_refuses_a_bad_subscriber
    refute Phone.valid?("11 1333-3333")
    refute Phone.valid?("1199999999")
  end

  def test_a_value_that_is_not_text_is_not_valid
    [1_133_333_333, nil, ["11999999999"]].each { |v| refute Phone.valid?(v) }
  end

  def test_format_masks_fixed_and_mobile
    assert_equal "11 3333-3333", Phone.format("1133333333")
    assert_equal "11 99999-9999", Phone.format("(11) 99999-9999")
  end

  def test_format_names_r1_for_a_shape_error
    assert_error(:invalid_input, "phone.format", "phone.R1") { Phone.format("1133333") }
    assert_error(:invalid_input, "phone.format", "phone.R1") { Phone.format("") }
    assert_error(:invalid_input, "phone.format", "phone.R1") { Phone.format(1_133_333_333) }
  end

  def test_format_names_r2_for_a_plus
    assert_error(:invalid_input, "phone.format", "phone.R2") { Phone.format("+55 11 99999-9999") }
  end

  def test_format_names_r4_and_r5_for_a_bad_subscriber
    assert_error(:invalid_input, "phone.format", "phone.R4") { Phone.format("11 66666-6666") }
    assert_error(:invalid_input, "phone.format", "phone.R5") { Phone.format("1199999999") }
  end

  def test_remove_international_dialing_code_drops_the_prefix_and_blanks
    assert_equal "11 99999-9999", Phone.remove_international_dialing_code("  +55   11 99999-9999  ")
    assert_equal "11999999999", Phone.remove_international_dialing_code("+5511999999999")
  end

  def test_remove_international_dialing_code_keeps_other_values
    assert_equal "55 3333-3333", Phone.remove_international_dialing_code(" 55 3333-3333 ")
    assert_equal "+1 (2)99999-9999", Phone.remove_international_dialing_code("+1 (2)99999-9999")
  end

  def test_remove_international_dialing_code_names_r9_when_nothing_is_left
    assert_error(:invalid_input, "phone.removeInternationalDialingCode", "phone.R9") { Phone.remove_international_dialing_code("+55") }
    assert_error(:invalid_input, "phone.removeInternationalDialingCode", "phone.R9") { Phone.remove_international_dialing_code("+55   ") }
  end

  def test_remove_international_dialing_code_names_r9_for_an_empty_or_non_text_value
    assert_error(:invalid_input, "phone.removeInternationalDialingCode", "phone.R9") { Phone.remove_international_dialing_code("") }
    assert_error(:invalid_input, "phone.removeInternationalDialingCode", "phone.R9") { Phone.remove_international_dialing_code(nil) }
  end

  def test_generate_is_a_valid_mobile_number
    3.times do
      s = Phone.generate

      assert_match(/\A[0-9]{2}9[0-9]{8}\z/, s)
      assert Phone.valid?(s)
    end
  end

  def test_generate_formatted_is_the_mobile_mask
    3.times { assert_match(/\A[0-9]{2} 9[0-9]{4}-[0-9]{4}\z/, Phone.generate(formatted: true)) }
  end

  def test_generate_rejects_a_bad_option_value
    assert_error(:invalid_argument, "phone.generate", "C-OPT-2") { Phone.generate(formatted: "yes") }
  end

  def test_landline_and_mobile_split_by_the_length
    {"11 3333-3333" => [true, false], "11 99999-9999" => [false, true], "10 3333-3333" => [false, false]}.each do |value, (landline, mobile)|
      assert_equal landline, Phone.valid_landline?(value)
      assert_equal mobile, Phone.valid_mobile?(value)
    end
  end

  def test_service_numbers_are_the_cng_series
    assert Phone.valid_service?("300 123-4567")
    assert Phone.valid_service?("900 123-4567")
    refute Phone.valid_service?("100 123-4567")
  end

  def test_service_rejects_a_leading_zero
    refute Phone.valid_service?("0800 123 4567")
  end

  def test_service_rejects_a_plus_sign_and_a_utility_code
    refute Phone.valid_service?("+8001234567")
    refute Phone.valid_service?("190")
  end

  def test_the_predicates_are_false_for_a_value_that_is_not_text
    refute Phone.valid_landline?(nil)
    refute Phone.valid_mobile?(nil)
    refute Phone.valid_service?(nil)
  end

  def test_parse_returns_the_canonical_digits_without_checking_the_ddd
    assert_equal "11999999999", Phone.parse("(11) 99999-9999")
    assert_equal "1033333333", Phone.parse("10 3333-3333")
  end

  def test_parse_names_r2_and_r1_for_a_bad_shape
    assert_error(:invalid_input, "phone.parse", "phone.R2") { Phone.parse("+55 11 99999-9999") }
    assert_error(:invalid_input, "phone.parse", "phone.R1") { Phone.parse("1133333") }
    assert_error(:invalid_input, "phone.parse", "phone.R1") { Phone.parse(nil) }
  end

  def test_parse_names_r4_and_r5_for_a_bad_subscriber
    assert_error(:invalid_input, "phone.parse", "phone.R4") { Phone.parse("11 66666-6666") }
    assert_error(:invalid_input, "phone.parse", "phone.R5") { Phone.parse("1199999999") }
  end
end
