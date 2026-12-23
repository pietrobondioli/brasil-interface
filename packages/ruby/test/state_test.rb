# frozen_string_literal: true

require "test_helper"

class StateTest < Minitest::Test
  STATE = BrasilInterface::State

  def test_get_by_ibge_code_gives_the_uf_with_its_region
    assert_equal STATE::StateInfo.new(ibge_code: "35", uf: "SP", name: "São Paulo", region: "SE"),
      STATE.get_by_ibge_code("35")
    assert_equal "DF", STATE.get_by_ibge_code(" 53 ").uf
  end

  def test_an_absent_or_malformed_code_is_nil
    ["99", "3", "003", "SP", "", "３５", "0" * 257, nil].each do |key|
      assert_nil STATE.get_by_ibge_code(key), key.inspect
    end
  end

  def test_an_ibge_code_over_256_code_points_is_nil
    assert_nil STATE.get_by_ibge_code("35" + " " * 300)
  end

  def test_get_name_by_code_gives_the_name_or_nil
    assert_equal "Rondônia", STATE.get_name_by_code("11")
    assert_nil STATE.get_name_by_code("99")
  end

  def test_get_code_by_name_ignores_accents_case_and_repeated_spaces
    assert_equal "15", STATE.get_code_by_name("Pará")
    assert_equal "35", STATE.get_code_by_name("sao  paulo")
    assert_equal "35", STATE.get_code_by_name("  São   Paulo ")
  end

  def test_get_code_by_name_has_no_partial_match
    ["Par", "", "Fernando de Noronha", nil].each do |name|
      assert_nil STATE.get_code_by_name(name), name.inspect
    end
  end

  def test_get_timezone_gives_the_offset_of_the_uf
    assert_equal "-05:00", STATE.get_timezone("AC")
    assert_equal "-04:00", STATE.get_timezone("MS")
    assert_equal "-03:00", STATE.get_timezone(" sp ")
  end

  def test_get_timezone_trims_a_uf_over_256_code_points
    assert_equal "-03:00", STATE.get_timezone("SP" + " " * 300)
  end

  def test_get_timezone_raises_unsupported_for_am
    assert_error(:unsupported, "state.getTimezone", "state.R11") { STATE.get_timezone("AM") }
  end

  def test_get_timezone_raises_invalid_argument_for_a_uf_that_is_not_one_of_the_27
    ["XX", "", nil].each do |uf|
      assert_error(:invalid_argument, "state.getTimezone", "state.R5", field: "uf") { STATE.get_timezone(uf) }
    end
  end

  def test_get_capital_gives_the_capital_municipality_of_the_uf
    assert_equal "São Paulo", STATE.get_capital("SP")
    assert_equal "Brasília", STATE.get_capital("DF")
    assert_equal "Rio Branco", STATE.get_capital(" ac ")
  end

  def test_get_capital_gives_am_its_capital_though_it_has_no_timezone
    assert_equal "Manaus", STATE.get_capital("AM")
  end

  def test_get_capital_raises_invalid_argument_for_a_uf_that_is_not_one_of_the_27
    ["XX", "", nil].each do |uf|
      assert_error(:invalid_argument, "state.getCapital", "state.R5", field: "uf") { STATE.get_capital(uf) }
    end
  end

  def test_a_uf_that_is_not_text_raises_invalid_argument
    assert_error(:invalid_argument, "state.getTimezone", "state.R5", field: "uf") { STATE.get_timezone(nil) }
    assert_error(:invalid_argument, "state.getTimezone", "state.R5", field: "uf") { STATE.get_timezone(5) }
  end

  def test_a_region_that_is_not_text_raises_invalid_argument
    assert_error(:invalid_argument, "state.listByRegion", "state.R6", field: "region") { STATE.list_by_region(nil) }
    assert_error(:invalid_argument, "state.listByRegion", "state.R6", field: "region") { STATE.list_by_region(5) }
  end

  def test_list_gives_the_27_ufs_in_ibge_order
    everyone = STATE.list

    assert_equal 27, everyone.length
    assert_equal "RO", everyone.first.uf
    assert_equal everyone.map(&:ibge_code).sort, everyone.map(&:ibge_code)
  end

  def test_list_by_region_gives_the_ufs_of_the_region
    assert_equal %w[MG ES RJ SP], STATE.list_by_region("SE").map(&:uf)
    assert_equal %w[MS MT GO DF], STATE.list_by_region(" co ").map(&:uf)
  end

  def test_list_by_region_trims_a_region_over_256_code_points
    assert_equal %w[RO AC AM RR PA AP TO], STATE.list_by_region("N" + " " * 300).map(&:uf)
  end

  def test_list_by_region_raises_for_a_region_that_is_not_one_of_the_five
    ["XX", "", nil, "ſ"].each do |region|
      assert_error(:invalid_argument, "state.listByRegion", "state.R6", field: "region") do
        STATE.list_by_region(region)
      end
    end
  end

  def test_get_regions_gives_the_five_regions_in_code_order
    regions = STATE.get_regions.map { |region| [region.code, region.name] }

    assert_equal [["CO", "Centro-Oeste"], ["N", "Norte"], ["NE", "Nordeste"], ["S", "Sul"], ["SE", "Sudeste"]], regions
  end
end
