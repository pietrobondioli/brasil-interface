# frozen_string_literal: true

module BrasilInterface
  # BCB PTAX: the closing rate of one currency on one day (bcbPtax.R1 to R8).
  module BcbPtax
    # One closing rate. `buy` and `sell` are decimal texts, as the BCB writes them.
    PtaxRate = Data.define(:date, :currency, :buy, :sell)

    BASE_URL = "https://olinda.bcb.gov.br"
    CLOSING = "Fechamento PTAX" # bcbPtax.R4: the closing bulletin
    CURRENCY = /\A[A-Z]{3}\z/

    module_function

    # The closing rate of `currency` on `date`, or nil when the BCB has none that day (R1 to R8).
    def get_rate(currency, date, base_url: BASE_URL, timeout: Apis::Http::DEFAULT_TIMEOUT, user_agent: Apis::Http::USER_AGENT)
      fn = "bcbPtax.getRate"
      client = Apis::Http.client(fn, BASE_URL, base_url:, timeout:, user_agent:)
      code = currency_of(fn, currency)
      day = day_of(fn, date)
      year, month, dom = Apis::IsoDate.iso_date(day).split("-")
      reply = Apis::Http.get(client, "/olinda/servico/PTAX/versao/v1/odata/CotacaoMoedaDia(moeda=@moeda,dataCotacao=@dataCotacao)" \
        "?@moeda='#{code}'&@dataCotacao='#{month}-#{dom}-#{year}'&$format=json")
      raise ApiError.new(:not_found, fn, "bcbPtax.R6", "#{fn}: HTTP 404") if reply.status == 404

      closing = closing_of(fn, Apis::Http.json_of(reply.text, number_key: client.number_key), client.number_key)
      return nil if closing.nil?

      PtaxRate.new(date: Apis::IsoDate.iso_date(day), currency: code, buy: closing.decimal("cotacaoCompra"), sell: closing.decimal("cotacaoVenda"))
    end

    # The currency in upper case ASCII, three letters, or the error of R1.
    def currency_of(fn, value)
      raise ApiError.bad_argument(fn, "currency", "bcbPtax.R1", "currency is over 256 code points") unless Apis::Text.within_cap?(value)
      raise ApiError.new(:invalid_input, fn, "bcbPtax.R1", "#{fn}: currency is not valid text", field: "currency") if Apis::Http.text(value).nil?

      code = Apis::Text.trimmed(value).upcase(:ascii)
      return code if CURRENCY.match?(code)

      raise ApiError.bad_argument(fn, "currency", "bcbPtax.R1", "currency must be three letters")
    end

    # The day of an ISO date argument, or invalid_input (R2).
    def day_of(fn, value)
      Apis::IsoDate.parse_day(value) || raise(ApiError.new(:invalid_input, fn, "bcbPtax.R2", "#{fn}: date is not an ISO date", field: "date"))
    end

    # The latest closing bulletin of a reply (R4), or nil when it has none (R5).
    def closing_of(fn, body, number_key)
      best = nil #: Apis::Item?
      best_time = ""
      Apis::Item.new(fn, body, number_key).list("value").each do |row|
        time = row.text("dataHoraCotacao")
        next unless row.text("tipoBoletim") == CLOSING
        next unless best.nil? || time > best_time

        best = row
        best_time = time
      end
      best
    end

    private_class_method :currency_of, :day_of, :closing_of
    private_constant :BASE_URL, :CLOSING, :CURRENCY
  end
end
