# frozen_string_literal: true

require "test_helper"

class PisTest < Minitest::Test
  def test_valid_and_all_zeros_rejected
    assert BrasilInterface::Pis.valid?("120.12345.67-2")
    refute BrasilInterface::Pis.valid?("00000000000")
  end

  def test_generate_is_valid
    3.times { assert BrasilInterface::Pis.valid?(BrasilInterface::Pis.generate) }
  end

  def test_generate_retries_an_all_zero_candidate
    with_zero_draws(10) { assert BrasilInterface::Pis.valid?(BrasilInterface::Pis.generate) }
  end
end
