# frozen_string_literal: true

require "test_helper"

class CnpjTest < Minitest::Test
  def test_numeric_and_alphanumeric
    assert BrasilInterface::Cnpj.valid?("11.222.333/0001-81")
    assert BrasilInterface::Cnpj.valid?("12abc34501de35")
    assert_equal "12.ABC.345/01DE-35", BrasilInterface::Cnpj.format("12abc34501de35")
  end

  def test_generate_is_valid
    3.times { assert BrasilInterface::Cnpj.valid?(BrasilInterface::Cnpj.generate) }
  end
end
