# frozen_string_literal: true

require "test_helper"

class VoterIdTest < Minitest::Test
  def test_mode_changes_sp_remainder_zero_case
    assert BrasilInterface::VoterId.valid?("102345670388")
    assert BrasilInterface::VoterId.valid?("102345670388", mode: :strict)
  end

  def test_mode_must_be_a_symbol
    error = assert_raises(BrasilInterface::Error) { BrasilInterface::VoterId.valid?("102345670388", mode: "strict") }
    assert_equal :invalid_argument, error.kind
  end

  def test_get_info_maps_uf_code_28_to_exterior
    assert_equal "RJ", BrasilInterface::VoterId.get_info("102345670388").uf
    assert_equal "Exterior", BrasilInterface::VoterId.get_info("102345672887").uf
  end

  def test_generate_is_valid_in_strict_mode
    3.times { assert BrasilInterface::VoterId.valid?(BrasilInterface::VoterId.generate, mode: :strict) }
  end
end
