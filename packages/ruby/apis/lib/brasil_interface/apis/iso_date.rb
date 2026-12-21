# frozen_string_literal: true

require "date"

module BrasilInterface
  module Apis
    # Calendar days as Julian day numbers (C-SIG-10). The core gem has the same helper: the apis package stands alone.
    module IsoDate
      ISO = /\A[0-9]{4}-[0-9]{2}-[0-9]{2}\z/
      FIRST = Date.new(1, 1, 1, Date::GREGORIAN).jd
      LAST = Date.new(9999, 12, 31, Date::GREGORIAN).jd

      module_function

      # The day of an ISO date that names a real day in years 0001 to 9999, or nil.
      def parse_day(value)
        text = Http.text(value)
        return nil unless text && ISO.match?(text)

        jd = Date.iso8601(text, Date::GREGORIAN).jd
        jd if jd.between?(FIRST, LAST)
      rescue Date::Error
        nil
      end

      def iso_date(day)
        Date.jd(day, Date::GREGORIAN).strftime("%Y-%m-%d")
      end

      # The same day ten years later. 29 February gives 1 March, as JavaScript's Date rolls it over.
      def ten_years_later(day)
        date = Date.jd(day, Date::GREGORIAN)
        year = date.year + 10
        if date.month == 2 && date.day == 29
          Date.new(year, 3, 1, Date::GREGORIAN).jd
        else
          Date.new(year, date.month, date.day, Date::GREGORIAN).jd
        end
      end
    end
  end
end
