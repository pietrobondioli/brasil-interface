# frozen_string_literal: true

module BrasilInterface
  # Date: Brazilian holidays by day, national and by UF (date.R1 to R14), and business days (R17 to R20).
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

    # Return whether `date` is a business day: Monday to Friday and not a holiday of the scope (R17).
    # A value that is not a real date is false (DEC-260).
    def business_day?(date, uf: nil)
      business = business_days(rows_for("date.isBusinessDay", uf))
      day = IsoDate.parse_day(date)
      !day.nil? && business.call(day)
    end

    # The n-th business day after `date`. With n = 0 it returns `date` (R18).
    def add_business_days(date, n, uf: nil)
      walk("date.addBusinessDays", date, n, uf, 1)
    end

    # The n-th business day before `date`. With n = 0 it returns `date` (R19).
    def sub_business_days(date, n, uf: nil)
      walk("date.subBusinessDays", date, n, uf, -1)
    end

    # The business days d with start_date < d <= end_date. Negative when end_date is before start_date (R20).
    def difference_in_business_days(start_date, end_date, uf: nil)
      fn = "date.differenceInBusinessDays"
      business = business_days(rows_for(fn, uf))
      start = IsoDate.parse_day(start_date)
      finish = IsoDate.parse_day(end_date)
      raise Error.new(:invalid_input, fn, "date.R2", "#{fn}: a date is not a real day") if start.nil? || finish.nil?

      forward = start <= finish
      lo, hi = forward ? [start, finish] : [finish, start]
      count = (lo + 1..hi).count { |day| business.call(day) }
      forward ? count : -count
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

    # The business-day test of one scope's rows (R17). A year's holidays are read once, when a walk first reaches
    # that year (DEC-261).
    def business_days(rows)
      years = {} #: Hash[Integer, Array[String]]
      lambda do |day|
        next false if [0, 6].include?(IsoDate.weekday(day))

        year = Date.jd(day, Date::GREGORIAN).year
        years[year] ||= rows.filter_map { |row| date_of(row, year) }
        !years[year].include?(IsoDate.iso_date(day))
      end
    end

    # Walk n business days from `date`: forward for step 1, back for -1 (R18, R19). Options, then n, then the date
    # (C-SIG-12).
    def walk(fn, date, n, uf, step)
      rule = step.positive? ? "date.R18" : "date.R19"
      business = business_days(rows_for(fn, uf))
      raise Error.bad_argument(fn, "n", rule, "n must be a whole number, 0 or more") unless n.is_a?(Integer) && n >= 0

      day = IsoDate.parse_day(date)
      raise Error.new(:invalid_input, fn, "date.R2", "#{fn}: the date is not a real day") if day.nil?

      # Each business day is at least one day away, so more days than are left can never be reached (DEC-261).
      room = step.positive? ? IsoDate::LAST - day : day - IsoDate::FIRST
      raise out_of_range(fn, rule) if n > room

      cur = day
      found = 0
      while found < n
        cur += step
        raise out_of_range(fn, rule) unless IsoDate.in_range?(cur)

        found += 1 if business.call(cur)
      end
      IsoDate.iso_date(cur)
    end

    def out_of_range(fn, rule)
      Error.new(:out_of_range, fn, rule, "#{fn}: the result is outside 0001-01-01 to 9999-12-31")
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

    private_class_method :rows_for, :date_of, :day_of_rule, :easter, :day_in, :business_days, :walk, :out_of_range
  end
end
