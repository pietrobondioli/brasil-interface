# frozen_string_literal: true

module BrasilInterface
  # BCB SGS: the points of a time series of the Central Bank of Brazil (bcbSgs.R1 to R7).
  module BcbSgs
    # One point: an ISO date and its value as text, exact.
    SeriesPoint = Data.define(:date, :value)

    BASE_URL = "https://api.bcb.gov.br"
    REPLY_DATE = %r{\A(?<day>[0-9]{2})/(?<month>[0-9]{2})/(?<year>[0-9]{4})\z}
    DECIMAL = /\A-?[0-9]+(?:\.[0-9]+)?\z/
    MAX_SAFE = (2**53) - 1

    module_function

    # Return the points of series `code` from `start_date` to `end_date`, both included, in date order (R1 to R7).
    def get_series(code, start_date, end_date, base_url: BASE_URL, timeout: Apis::Http::DEFAULT_TIMEOUT, user_agent: Apis::Http::USER_AGENT)
      fn = "bcbSgs.getSeries"
      client = Apis::Http.client(fn, BASE_URL, base_url:, timeout:, user_agent:)
      raise ApiError.bad_argument(fn, "code", "bcbSgs.R1", "code must be 1 or more") unless code.is_a?(Integer) && code.between?(1, MAX_SAFE)

      series(client, code, start_date, end_date)
    end

    # The daily Selic rate, % a.d.: series 11 from `start_date` to `end_date` (R11).
    def selic(start_date, end_date, base_url: BASE_URL, timeout: Apis::Http::DEFAULT_TIMEOUT, user_agent: Apis::Http::USER_AGENT)
      client = Apis::Http.client("bcbSgs.selic", BASE_URL, base_url:, timeout:, user_agent:)

      series(client, 11, start_date, end_date)
    end

    # The monthly IPCA change, % in the month: series 433 from `start_date` to `end_date` (R12).
    def ipca(start_date, end_date, base_url: BASE_URL, timeout: Apis::Http::DEFAULT_TIMEOUT, user_agent: Apis::Http::USER_AGENT)
      client = Apis::Http.client("bcbSgs.ipca", BASE_URL, base_url:, timeout:, user_agent:)

      series(client, 433, start_date, end_date)
    end

    # The daily CDI rate, % a.d.: series 12 from `start_date` to `end_date` (R13).
    def cdi(start_date, end_date, base_url: BASE_URL, timeout: Apis::Http::DEFAULT_TIMEOUT, user_agent: Apis::Http::USER_AGENT)
      client = Apis::Http.client("bcbSgs.cdi", BASE_URL, base_url:, timeout:, user_agent:)

      series(client, 12, start_date, end_date)
    end

    # The points of series `code` between two dates, in date order (R2 to R7). The client names the function of the errors.
    def series(client, code, start_date, end_date)
      fn = client.fn
      start = day_of(fn, start_date)
      finish = day_of(fn, end_date)
      raise ApiError.bad_argument(fn, "startDate", "bcbSgs.R2", "startDate is after endDate") if start > finish

      points = windows(start, finish).flat_map do |from, to|
        window_points(client, "/dados/serie/bcdata.sgs.#{code}/dados?formato=json&dataInicial=#{brazilian(from)}&dataFinal=#{brazilian(to)}")
      end
      points.sort_by.with_index { |point, i| [point.date, i] }
    end

    # The day of a date argument, or invalid_input (R2).
    def day_of(fn, value)
      Apis::IsoDate.parse_day(value) || raise(ApiError.new(:invalid_input, fn, "bcbSgs.R2", "#{fn}: not an ISO date"))
    end

    # Consecutive windows of at most ten years, in date order (R3).
    def windows(start, finish)
      last = Apis::IsoDate.ten_years_later(start) - 1
      return [[start, finish]] unless last < finish

      [[start, last], *windows(last + 1, finish)]
    end

    # The `dd/MM/yyyy` form the API reads (R4).
    def brazilian(day)
      Apis::IsoDate.iso_date(day).split("-").reverse.join("/")
    end

    # The points of one window. A 404 with an `erro` object means there are none (R6, R7).
    def window_points(client, path)
      reply = Apis::Http.get(client, path)
      body = Apis::Http.json_of(reply.text)
      if reply.status == 404
        return [] if body.is_a?(Hash) && body["erro"].is_a?(Hash)

        raise ApiError.new(:not_found, client.fn, "bcbSgs.R7", "#{client.fn}: HTTP 404")
      end
      raise Apis::Http.mismatch(client.fn) unless body.is_a?(Array)

      body.map { |item| point_of(client.fn, item) }
    end

    # One object of a reply (R5).
    def point_of(fn, item)
      data, valor = item.is_a?(Hash) ? item.values_at("data", "valor") : []
      match = data.is_a?(String) ? REPLY_DATE.match(data) : nil
      date = match && "#{match[:year]}-#{match[:month]}-#{match[:day]}"
      raise Apis::Http.mismatch(fn) unless date && Apis::IsoDate.parse_day(date) && valor.is_a?(String) && DECIMAL.match?(valor)

      SeriesPoint.new(date:, value: valor)
    end

    private_class_method :series, :day_of, :windows, :brazilian, :window_points, :point_of
    private_constant :BASE_URL, :REPLY_DATE, :DECIMAL, :MAX_SAFE
  end
end
