# frozen_string_literal: true

require "test_helper"

class NfseKeyTest < Minitest::Test
  KEY = BrasilInterface::NfseKey
  CNPJ = "35503082299999999000191000000000012326100000045674"
  CPF = "355030821000529982247250000000000001260700001A1B22"

  def with_char(value, index, char)
    value.dup.tap { |s| s[index] = char }
  end

  def test_valid_for_a_cnpj_and_a_cpf_issuer
    assert KEY.valid?(CNPJ)
    assert KEY.valid?(CPF)
    assert KEY.valid?("3550308 2299999999000 191000000000012326100000045674")
  end

  def test_a_wrong_check_digit_is_false
    refute KEY.valid?(with_char(CNPJ, 49, "5"))
  end

  def test_a_federal_identifier_that_is_not_1_or_2_is_false
    refute KEY.valid?(with_char(CNPJ, 8, "3"))
    assert_error(:invalid_input, "nfseKey.parse", "nfseKey.R5") { KEY.parse(with_char(CNPJ, 8, "3")) }
  end

  def test_a_cpf_with_something_other_than_000_at_10_to_12_is_r5
    refute KEY.valid?(with_char(CPF, 9, "1"))
    assert_error(:invalid_input, "nfseKey.getInfo", "nfseKey.R5") { KEY.get_info(with_char(CPF, 9, "1")) }
  end

  def test_a_cpf_with_a_letter_in_its_digits_is_r5
    refute KEY.valid?(with_char(CPF, 12, "A"))
    assert_error(:invalid_input, "nfseKey.parse", "nfseKey.R5") { KEY.parse(with_char(CPF, 12, "A")) }
  end

  def test_a_wrong_shape_is_false
    refute KEY.valid?("NFS35503082299999999000191000000000012326100000045674")
    refute KEY.valid?("3550308229999999900019100000000001232610000004567")
    refute KEY.valid?("")
  end

  def test_a_value_that_is_not_text_or_too_long_is_false
    refute KEY.valid?(nil)
    refute KEY.valid?("1" * 257)
  end

  def test_parse_returns_the_upper_case_canonical_form
    assert_equal CNPJ, KEY.parse("3550308 2299999999000 191000000000012326100000045674")
    assert_equal CPF.upcase, KEY.parse(CPF.downcase)
  end

  def test_get_info_reads_the_fields
    assert_equal({municipality_code: "3550308", environment: "2", federal_id_kind: "2", federal_id: "99999999000191",
                  number: "0000000000123", year_month: "2026-10", series: "00000", random_code: "4567", check_digit: "4"},
      KEY.get_info(CNPJ).to_h)
  end

  def test_get_info_rejects_a_wrong_check_digit_with_r8
    assert_error(:invalid_check_digit, "nfseKey.getInfo", "nfseKey.R8") { KEY.get_info(with_char(CNPJ, 49, "5")) }
  end

  def test_a_wrong_length_is_r1
    assert_error(:invalid_input, "nfseKey.parse", "nfseKey.R1") { KEY.parse(CNPJ[0, 49]) }
    assert_error(:invalid_input, "nfseKey.parse", "nfseKey.R1") { KEY.parse(nil) }
  end

  def test_a_symbol_is_r2
    assert_error(:invalid_input, "nfseKey.parse", "nfseKey.R2") { KEY.parse("@#{CNPJ[1..]}") }
  end

  def test_a_letter_that_is_not_ascii_or_a_letter_in_a_digit_position_is_r4
    assert_error(:invalid_input, "nfseKey.parse", "nfseKey.R4") { KEY.parse("é#{CNPJ[1..]}") }
    assert_error(:invalid_input, "nfseKey.parse", "nfseKey.R4") { KEY.parse("A#{CNPJ[1..]}") }
  end
end
