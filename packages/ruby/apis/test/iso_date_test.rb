# frozen_string_literal: true

require "test_helper"
require_relative "support"

class ApisIsoDateTest < Minitest::Test
  IsoDate = BrasilInterface::Apis::IsoDate

  def test_a_date_must_be_text_of_a_real_day
    assert_nil IsoDate.parse_day(5)
    assert_nil IsoDate.parse_day("2024-1-01")
    assert_nil IsoDate.parse_day("2023-02-29")
  end

  def test_a_leap_day_is_a_date
    assert_equal "2024-02-29", IsoDate.iso_date(IsoDate.parse_day("2024-02-29"))
  end

  def test_a_day_prints_back_as_its_iso_date
    assert_equal "0001-01-01", IsoDate.iso_date(IsoDate.parse_day("0001-01-01"))
  end

  def test_twenty_nine_february_gives_one_march_ten_years_later
    day = IsoDate.parse_day("2012-02-29")

    assert_equal "2022-03-01", IsoDate.iso_date(IsoDate.ten_years_later(day))
  end
end
