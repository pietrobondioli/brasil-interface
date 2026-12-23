# frozen_string_literal: true

require "test_helper"

class CertidaoTest < Minitest::Test
  CERTIDAO = BrasilInterface::Certidao
  CNM = "1234562000000188"
  MASKED = "123456.2.0000001-88"

  def test_format_builds_the_mask
    assert_equal MASKED, CERTIDAO.format(CNM)
    assert_equal MASKED, CERTIDAO.format(MASKED)
  end

  def test_parse_returns_the_digits
    assert_equal CNM, CERTIDAO.parse(MASKED)
    assert_equal CNM, CERTIDAO.parse(" #{CNM}\n")
  end

  def test_get_info_gives_the_four_fields_from_either_form
    info = BrasilInterface::Certidao::CertidaoInfo.new(cns: "123456", book: "2", number: "0000001", check_digits: "88")

    assert_equal info, CERTIDAO.get_info(MASKED)

    assert_equal info, CERTIDAO.get_info(CNM)
  end

  def test_get_info_rejects_a_dd_that_r4_does_not_give
    assert_error(:invalid_check_digit, "certidao.getInfo", "certidao.R4") { CERTIDAO.get_info("123456.2.0000001-87") }
  end

  def test_get_info_gives_98_not_01_when_the_remainder_is_zero
    assert_error(:invalid_check_digit, "certidao.getInfo", "certidao.R4") { CERTIDAO.get_info("970000.2.0000042-01") }
    assert_equal "98", CERTIDAO.get_info("970000.2.0000042-98").check_digits
  end

  def test_format_and_parse_do_not_check_the_check_digits
    assert_equal "123456.2.0000001-87", CERTIDAO.format("123456.2.0000001-87")
    assert_equal "1234562000000187", CERTIDAO.parse("123456.2.0000001-87")
  end

  def test_a_separator_in_another_place_or_a_slash_or_a_space_is_r2
    assert_error(:invalid_input, "certidao.format", "certidao.R2") { CERTIDAO.format("1234.56.2000000188") }
    assert_error(:invalid_input, "certidao.format", "certidao.R2") { CERTIDAO.format("123456/2/0000001-88") }
    assert_error(:invalid_input, "certidao.format", "certidao.R2") { CERTIDAO.format("123456.2.0000001 88") }
  end

  def test_a_short_number_with_the_mask_is_r2
    assert_error(:invalid_input, "certidao.format", "certidao.R2") { CERTIDAO.format("123456.2.000001-88") }
  end

  def test_a_book_other_than_2_or_3_is_r3
    assert_error(:invalid_input, "certidao.parse", "certidao.R3") { CERTIDAO.parse("123456.4.0000001-88") }
  end

  def test_letters_or_an_empty_value_is_r1
    assert_error(:invalid_input, "certidao.parse", "certidao.R1") { CERTIDAO.parse("12345620000001AB") }
    assert_error(:invalid_input, "certidao.parse", "certidao.R1") { CERTIDAO.parse("") }
  end

  def test_a_value_that_is_not_text_or_is_too_long_is_r1
    assert_error(:invalid_input, "certidao.parse", "certidao.R1") { CERTIDAO.parse(nil) }
    assert_error(:invalid_input, "certidao.parse", "certidao.R1") { CERTIDAO.parse("1" * 300) }
  end

  def test_a_wrong_book_is_invalid_input_even_with_a_wrong_dd
    assert_error(:invalid_input, "certidao.getInfo", "certidao.R3") { CERTIDAO.get_info("123456.4.0000001-87") }
  end
end
