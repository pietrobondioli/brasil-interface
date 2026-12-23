# frozen_string_literal: true

require "test_helper"

class CstIbsCbsTest < Minitest::Test
  CST_IBS_CBS = BrasilInterface::CstIbsCbs

  def test_accepts_three_digits_with_spaces_at_any_place_and_at_the_ends
    assert CST_IBS_CBS.valid?("830")
    assert CST_IBS_CBS.valid?(" 410 ")
    assert CST_IBS_CBS.valid?("4 10")
  end

  def test_rejects_a_code_not_on_the_page_a_wrong_length_and_a_letter_o
    ["001", "00", "0000", "41O", ""].each { |v| refute CST_IBS_CBS.valid?(v) }
  end

  def test_a_value_that_is_not_a_string_or_is_over_256_characters_is_false
    refute CST_IBS_CBS.valid?(nil)
    refute CST_IBS_CBS.valid?("4" * 257)
  end

  def test_get_returns_the_record_of_a_code
    assert_equal({code: "410", description: "Imunidade e não incidência", valid_from: "2025-05-01", valid_until: nil},
      CST_IBS_CBS.get("410").to_h)
    assert_equal "Suspensão", CST_IBS_CBS.get("550").description
  end

  def test_get_returns_nil_for_an_unknown_code
    assert_nil CST_IBS_CBS.get("001")
    assert_nil CST_IBS_CBS.get(nil)
  end
end
