# frozen_string_literal: true

require "test_helper"

class CpfTest < Minitest::Test
  def test_valid_and_invalid
    assert BrasilInterface::Cpf.valid?("529.982.247-25")
    refute BrasilInterface::Cpf.valid?("529.982.247-26")
    refute BrasilInterface::Cpf.valid?("11111111111")
    refute BrasilInterface::Cpf.valid?(52_998_224_725)
  end

  def test_format_and_obfuscate
    assert_equal "529.982.247-25", BrasilInterface::Cpf.format("52998224725")
    assert_equal "***.982.247-**", BrasilInterface::Cpf.format("52998224725", obfuscate: true)
  end

  def test_format_rejects_non_boolean_option
    assert_raises(BrasilInterface::Error) { BrasilInterface::Cpf.format("52998224725", obfuscate: "yes") }
  end

  def test_get_info_and_errors
    info = BrasilInterface::Cpf.get_info("00000000191")
    assert_equal "1", info.fiscal_region
    assert_equal %w[DF GO MS MT TO], info.states
    error = assert_raises(BrasilInterface::Error) { BrasilInterface::Cpf.get_info("52998224726") }
    assert_equal :invalid_check_digit, error.kind
    assert_equal "cpf.getInfo", error.function
  end

  def test_generate_is_valid
    3.times { assert BrasilInterface::Cpf.valid?(BrasilInterface::Cpf.generate) }
    assert_match(/\A\d{3}\.\d{3}\.\d{3}-\d{2}\z/, BrasilInterface::Cpf.generate(formatted: true))
  end
end
