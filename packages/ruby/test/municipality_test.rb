# frozen_string_literal: true

require "test_helper"

class MunicipalityTest < Minitest::Test
  MUNICIPALITY = BrasilInterface::Municipality
  INFO = MUNICIPALITY::MunicipalityInfo

  def test_list_gives_every_municipality_in_code_order
    everyone = MUNICIPALITY.list

    assert_equal 5571, everyone.length
    assert_equal INFO.new(code: "1100015", name: "Alta Floresta D'Oeste", uf: "RO"), everyone.first
    assert_equal INFO.new(code: "5300108", name: "Brasília", uf: "DF"), everyone.last
  end

  def test_list_is_reached_through_the_registry
    lambda_for_list = BrasilInterface::REGISTRY.fetch("municipality.list").first

    assert_equal 5571, lambda_for_list.call([], {}).length
  end

  def test_list_by_area_code_gives_the_municipalities_of_the_ddd_in_code_order
    rows = MUNICIPALITY.list_by_area_code(" 69 ")

    assert_equal 52, rows.length
    assert_equal "1100015", rows.first.code
    assert_equal rows.map(&:code).sort, rows.map(&:code)
  end

  def test_list_by_area_code_names_the_rule_a_bad_shape_or_an_unknown_ddd_breaks
    assert_error(:invalid_input, "municipality.listByAreaCode", "municipality.R11") { MUNICIPALITY.list_by_area_code("6") }
    assert_error(:invalid_input, "municipality.listByAreaCode", "municipality.R11") { MUNICIPALITY.list_by_area_code("10") }
  end
end
