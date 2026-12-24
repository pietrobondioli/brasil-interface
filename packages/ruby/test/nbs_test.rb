# frozen_string_literal: true

require "test_helper"

class NbsTest < Minitest::Test
  NBS = BrasilInterface::Nbs

  def test_accepts_the_codes_of_the_table_with_or_without_the_dots_and_with_spaces
    ["1.0101.11.00", "101011100", " 1 0101.11.00\n", "1.0101..11.00"].each { |v| assert NBS.valid?(v) }
  end

  def test_rejects_a_heading_row_a_code_outside_the_table_a_disputed_code_and_a_wrong_shape
    ["1.0101.2", "1.0101.99.00", "1.0402.11.10", "1.0402.11.11", "2.0101.11.00", "1.0101.11",
      "1-0101-11-00", "\uFF11.0101.11.00", ""].each { |v| refute NBS.valid?(v) }
  end

  def test_a_value_that_is_not_a_string_or_is_over_256_characters_is_false
    refute NBS.valid?(nil)
    refute NBS.valid?("1" * 257)
  end

  def test_get_returns_the_code_and_the_title
    assert_equal({code: "101011100", title: "Serviços de construção de edificações residenciais de um e dois pavimentos"},
      NBS.get("1.0101.11.00").to_h)
    assert_equal "Serviços de instalação de maquinários, equipamentos, instrumentos e aparelhos médico-hospitalares, óticos e de precisão",
      NBS.get("1.2003.24.00").title
  end

  def test_get_gives_nil_for_a_heading_row_a_disputed_code_a_wrong_shape_and_a_value_that_is_not_a_string
    ["1.0101.2", "1.0402.11.90", "2.0101.11.00", "", nil].each { |v| assert_nil NBS.get(v) }
  end

  def test_format_gives_n_nnnn_nn_nn_for_a_valid_shape
    assert_equal "1.0101.11.00", NBS.format("101011100")
    assert_equal "1.0101.11.00", NBS.format(" 1.0101.11.00 ")
    assert_equal "1.0402.11.10", NBS.format("1.0402.11.10")
  end

  def test_format_a_wrong_shape_is_nbs_r1
    ["1.0101.11", "2.0101.11.00", nil].each { |v| assert_error(:invalid_input, "nbs.format", "nbs.R1") { NBS.format(v) } }
  end

  def test_parse_returns_the_nine_digit_canonical_form_without_checking_the_table
    assert_equal "101011100", NBS.parse("1.0101.11.00")
    assert_equal "104021110", NBS.parse("1.0402.11.10")
  end

  def test_parse_a_wrong_shape_is_nbs_r1
    assert_error(:invalid_input, "nbs.parse", "nbs.R1") { NBS.parse("2.0101.11.00") }
    assert_error(:invalid_input, "nbs.parse", "nbs.R1") { NBS.parse(nil) }
  end
end
