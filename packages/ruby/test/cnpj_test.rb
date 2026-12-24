# frozen_string_literal: true

require "test_helper"

class CnpjTest < Minitest::Test
  def test_numeric_and_alphanumeric
    assert BrasilInterface::Cnpj.valid?("18.256.702/0001-04")
    assert BrasilInterface::Cnpj.valid?("12abc34501de35")
    assert_equal "12.ABC.345/01DE-35", BrasilInterface::Cnpj.format("12abc34501de35")
  end

  def test_generate_is_valid
    3.times { assert BrasilInterface::Cnpj.valid?(BrasilInterface::Cnpj.generate) }
  end

  def test_get_info_splits_root_branch_and_check_digits
    info = BrasilInterface::Cnpj.get_info("12.ABC.345/01DE-35")

    assert_equal BrasilInterface::Cnpj::CnpjInfo.new(root: "12ABC345", branch: "01DE", check_digits: "35"), info
    assert_equal "0001", BrasilInterface::Cnpj.get_info("18256702000104").branch
  end

  def test_get_info_names_r6_for_a_wrong_second_check_digit
    assert_error(:invalid_check_digit, "cnpj.getInfo", "cnpj.R6") { BrasilInterface::Cnpj.get_info("12ABC34501DE36") }
  end

  def test_get_info_names_r5_for_a_wrong_first_check_digit
    assert_error(:invalid_check_digit, "cnpj.getInfo", "cnpj.R5") { BrasilInterface::Cnpj.get_info("18256702000114") }
  end

  def test_get_info_checks_the_shape_before_the_check_digits
    assert_error(:invalid_input, "cnpj.getInfo", "cnpj.R1") { BrasilInterface::Cnpj.get_info("12ABC34501DE3") }
  end
end
