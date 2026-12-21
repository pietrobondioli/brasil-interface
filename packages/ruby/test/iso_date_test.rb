# frozen_string_literal: true

require "test_helper"

class IsoDateTest < Minitest::Test
  IsoDate = BrasilInterface::IsoDate

  def test_a_day_outside_years_1_to_9999_is_not_a_date
    assert_nil IsoDate.parse_day("0000-12-31")
    assert_equal IsoDate::FIRST, IsoDate.parse_day("0001-01-01")
  end

  def test_a_real_day_prints_back_as_its_iso_date
    assert_equal "2024-02-29", IsoDate.iso_date(IsoDate.parse_day("2024-02-29"))
  end
end
