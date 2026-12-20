# frozen_string_literal: true

require "test_helper"

class CnhTest < Minitest::Test
  def test_custom_check_digits
    assert BrasilInterface::Cnh.valid?("02650306461")
    refute BrasilInterface::Cnh.valid?("02650306462")
    refute BrasilInterface::Cnh.valid?("00000000000")
  end

  def test_generate_is_valid
    3.times { assert BrasilInterface::Cnh.valid?(BrasilInterface::Cnh.generate) }
  end
end
