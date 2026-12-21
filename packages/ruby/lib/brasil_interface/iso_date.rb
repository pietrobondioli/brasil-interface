# frozen_string_literal: true

require "date"

module BrasilInterface
  # Calendar days as Julian day numbers, Gregorian, with no time or time zone (C-SIG-10).
  module IsoDate
    ISO = /\A[0-9]{4}-[0-9]{2}-[0-9]{2}\z/
    FIRST = Date.new(1, 1, 1, Date::GREGORIAN).jd
    LAST = Date.new(9999, 12, 31, Date::GREGORIAN).jd

    module_function

    # The day of an ISO date that names a real day in years 0001 to 9999, or nil.
    def parse_day(value)
      text = Normalise.text(value)
      return nil unless text && ISO.match?(text)

      jd = Date.iso8601(text, Date::GREGORIAN).jd
      jd if in_range?(jd)
    rescue Date::Error
      nil
    end

    def in_range?(day)
      day.between?(FIRST, LAST)
    end

    def iso_date(day)
      Date.jd(day, Date::GREGORIAN).strftime("%Y-%m-%d")
    end

    # 0 for Sunday to 6 for Saturday.
    def weekday(day)
      Date.jd(day, Date::GREGORIAN).wday
    end
  end
end
