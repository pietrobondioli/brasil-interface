# frozen_string_literal: true

require "test_helper"

class CsosnTest < Minitest::Test
  CSOSN = BrasilInterface::Csosn

  def test_accepts_the_10_codes_of_annex_iii_a_with_spaces_at_the_ends
    ["101", "102", "103", "201", "202", "203", "300", "400", "500", "900"].each { |v| assert CSOSN.valid?(v) }
    assert CSOSN.valid?(" 101 ")
  end

  def test_rejects_another_code_a_wrong_length_a_letter_a_space_inside_and_an_empty_string
    ["104", "000", "012", "1001", "10", "A01", "1 01", ""].each { |v| refute CSOSN.valid?(v) }
  end

  def test_a_value_that_is_not_a_string_is_false
    refute CSOSN.valid?(nil)
  end
end
