# frozen_string_literal: true

require "test_helper"

class ServiceItemTest < Minitest::Test
  SERVICE_ITEM = BrasilInterface::ServiceItem

  def test_accepts_the_subitems_with_a_wording_with_a_space_inside_and_at_the_ends
    ["1.01", "40.01", "1.03", " 1.02 ", "1. 02"].each { |v| assert SERVICE_ITEM.valid?(v) }
  end

  def test_rejects_a_vetoed_subitem_a_leading_zero_an_item_out_of_range_and_a_wrong_shape
    ["3.01", "01.01", "41.01", "1.1", "1.0100", "1-01", "1.0a", "\uFF11.\uFF10\uFF11", "1.01."].each { |v| refute SERVICE_ITEM.valid?(v) }
  end

  def test_a_value_that_is_not_a_string_or_is_over_256_characters_is_false
    refute SERVICE_ITEM.valid?(nil)
    refute SERVICE_ITEM.valid?("1.01" + (" " * 253))
  end

  def test_get_returns_the_subitem_with_the_wording_in_force
    assert_equal({code: "1.01", description: "Análise e desenvolvimento de sistemas."}, SERVICE_ITEM.get("1.01").to_h)
    assert_equal "Programação.", SERVICE_ITEM.get(" 1.02 ").description
    assert_match(/\AProcessamento, armazenamento ou hospedagem/, SERVICE_ITEM.get("1.03").description)
  end

  def test_get_gives_nil_for_a_vetoed_subitem_a_wrong_shape_and_a_value_that_is_not_a_string
    ["3.01", "01.01", "41.01", nil].each { |v| assert_nil SERVICE_ITEM.get(v) }
  end
end
