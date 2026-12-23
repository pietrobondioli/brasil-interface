# frozen_string_literal: true

require "test_helper"

class AreaCodeTest < Minitest::Test
  AREA = BrasilInterface::AreaCode

  def test_get_by_municipality_code_gives_the_ddd_after_normalisation
    assert_equal "69", AREA.get_by_municipality_code("1100015")
    assert_equal "61", AREA.get_by_municipality_code(" 5300 108 ")
  end

  def test_get_by_municipality_code_is_nil_for_an_absent_or_malformed_code
    assert_nil AREA.get_by_municipality_code("9999999")
    assert_nil AREA.get_by_municipality_code("110001")
    assert_nil AREA.get_by_municipality_code(nil)
  end

  def test_get_info_gives_the_ddd_and_its_sorted_states
    info = AREA.get_info("61")

    assert_equal "61", info.ddd
    assert_equal %w[DF GO], info.states
    assert_equal ["SP"], AREA.get_info("11").states
  end

  def test_get_info_names_the_rule_a_bad_shape_breaks
    assert_error(:invalid_input, "areaCode.getInfo", "areaCode.R4") { AREA.get_info("1") }
  end

  def test_get_info_names_the_rule_a_two_digit_value_outside_the_67_breaks
    assert_error(:invalid_input, "areaCode.getInfo", "areaCode.R1") { AREA.get_info("10") }
  end

  def test_list_by_state_gives_the_sorted_ddds_of_the_uf
    assert_equal %w[61], AREA.list_by_state("df")
    assert_equal %w[11 12 13 14 15 16 17 18 19], AREA.list_by_state("SP").first(9)
  end

  def test_list_by_state_names_the_argument_on_an_unknown_uf
    assert_error(:invalid_argument, "areaCode.listByState", "C-NORM-9", field: "uf") { AREA.list_by_state("XX") }
  end
end
