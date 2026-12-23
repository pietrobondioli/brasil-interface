# frozen_string_literal: true

module BrasilInterface
  # Date: Brazilian holidays by day, national and by UF (date.R1 to R14).
  module BrDate
    # A holiday of a day: the ISO date, its name, and its scope (BR or a UF).
    Holiday = Data.define(:date, :name, :scope)

    module_function

    # Return whether `date` is a holiday of the national scope, or of `uf` (date.isHoliday).
    def holiday?(date, uf: nil)
      rows = rows_for("date.isHoliday", uf)
      day = IsoDate.parse_day(date)
      return false if day.nil?

      year = Date.jd(day, Date::GREGORIAN).year
      rows.any? { |row| date_of(row, year) == IsoDate.iso_date(day) }
    end

    # Return the holidays of `year` for the national scope, plus those of `uf`, in date order (date.getHolidays).
    def get_holidays(year, uf: nil)
      fn = "date.getHolidays"
      rows = rows_for(fn, uf)
      raise Error.bad_argument(fn, "year", "date.R16", "year must be 1 to 9999") unless year.is_a?(Integer) && year.between?(1, 9999)

      holidays = rows.filter_map do |row|
        date = date_of(row, year)
        Holiday.new(date:, name: row[5].to_s, scope: row[0].to_s) if date
      end
      holidays.sort_by { |h| [h.date, h.scope, h.name] }
    end

    # The national rows and the UF's. A UF with a row on hold is unsupported for every day (R7).
    def rows_for(fn, uf)
      scope = uf.nil? ? "BR" : Normalise.uf(fn, uf)
      rows = Tables::DATE_HOLIDAYS.select { |row| row[0] == "BR" || row[0] == scope }
      raise Error.new(:unsupported, fn, "date.R7", "#{fn}: the holidays of #{scope} are on hold") if rows.any? { |row| row[4] == "unsupported" }

      rows.select { |row| row[4] == "holiday" }
    end

    # The ISO date a row gives in `year`, or nil when its law is not in force that day (R5).
    def date_of(row, year)
      _uf, rule, valid_from, valid_until = row
      date = IsoDate.iso_date(day_of_rule(rule.to_s, year))
      from = valid_from || date
      til = valid_until || date
      date if date.between?(from, til)
    end

    # The day (Julian day number) a rule gives in `year`: MM-DD, easter plus or minus n, or the rule of SC (R13).
    def day_of_rule(rule, year)
      if rule.start_with?("easter")
        easter(year) + rule.delete_prefix("easter").to_i
      elsif rule == "date.R13"
        # SC, 25 November: a weekday moves to the next Sunday.
        day = day_in(year, 11, 25)
        w = IsoDate.weekday(day)
        (w.zero? || w == 6) ? day : day + 7 - w
      else
        day_in(year, rule[0, 2].to_i, rule[3..].to_i)
      end
    end

    # Easter Sunday of a year, as a day (date.R11: Meeus, Jones and Butcher).
    def easter(year)
      a = year % 19
      b = year / 100
      c = year % 100
      g = (b - (b + 8) / 25 + 1) / 3
      h = (19 * a + b - b / 4 - g + 15) % 30
      l = (32 + 2 * (b % 4) + 2 * (c / 4) - h - (c % 4)) % 7
      m = (a + 11 * h + 22 * l) / 451
      n = h + l - 7 * m + 114
      day_in(year, n / 31, n % 31 + 1)
    end

    def day_in(year, month, day)
      Date.new(year, month, day, Date::GREGORIAN).jd
    end

    MONTHS = %w[janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro].freeze

    # The date in words, in lower case: 2024-03-02 is "dois de março de dois mil e vinte e quatro" (date.R22).
    # Raises invalid_input for a value that is not an existing ISO date (date.R21).
    def convert_to_words(value)
      fn = "date.convertToWords"
      raise Error.new(:invalid_input, fn, "date.R21", "#{fn}: value is not an ISO date") unless IsoDate.parse_day(value)

      day = (value[8, 2].to_i == 1) ? "primeiro" : Number.convert_to_words(value[8, 2])
      "#{day} de #{MONTHS[value[5, 2].to_i - 1]} de #{Number.convert_to_words(value[0, 4])}"
    end

    private_class_method :rows_for, :date_of, :day_of_rule, :easter, :day_in
  end
end
