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

  def test_generate_retries_an_all_same_candidate
    with_zero_draws(9) { assert BrasilInterface::Cnh.valid?(BrasilInterface::Cnh.generate) }
  end
end
