# frozen_string_literal: true

require "test_helper"

class RenavamTest < Minitest::Test
  def test_nine_digit_codes_are_padded
    assert BrasilInterface::Renavam.valid?("00000000000")
    assert BrasilInterface::Renavam.valid?(BrasilInterface::Renavam.generate)
  end

  def test_wrong_length_is_invalid
    refute BrasilInterface::Renavam.valid?("1234567890")
  end
end
