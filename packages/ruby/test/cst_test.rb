# frozen_string_literal: true

require "test_helper"

class CstTest < Minitest::Test
  CST = BrasilInterface::Cst

  def test_accepts_an_origin_from_0_to_8_with_a_table_b_code_in_force
    ["000", "102", "590", "500", "051", "090", "040", "041", "015", "053", "061", "070"].each { |v| assert CST.valid?(v) }
    assert CST.valid?(" 590 ")
  end

  def test_rejects_the_revoked_codes_a_code_outside_table_b_an_origin_of_9_and_a_wrong_shape
    ["012", "013", "052", "072", "074", "101", "900", "930", "00", "0000", "A00", "0A0", "0 00", ""].each { |v| refute CST.valid?(v) }
  end

  def test_a_value_that_is_not_a_string_is_false
    refute CST.valid?(nil)
  end
end
