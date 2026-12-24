# frozen_string_literal: true

module BrasilInterface
  # BCB Focus: the annual market expectations of one indicator (bcbFocus.R1 to R8).
  module BcbFocus
    # One annual row of a survey. Decimals are texts, as the BCB writes them; min, max, detail and respondents are nil when null.
    Expectation = Data.define(:indicator, :detail, :survey_date, :reference_year, :mean, :median, :standard_deviation,
      :min, :max, :respondents, :base_count)

    BASE_URL = "https://olinda.bcb.gov.br"
    PATH = "/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais"
    ORDER = "$orderby=Data%20desc,DataReferencia%20desc&$format=json"
    # Every field a row sends, null or not. An absent field is upstream, a null one is none (bcbFocus.R3).
    FIELDS = %w[Indicador IndicadorDetalhe Data DataReferencia Media Mediana DesvioPadrao Minimo Maximo numeroRespondentes baseCalculo].freeze
    COUNT_MAX = 9_007_199_254_740_991 # 2^53 - 1 (bcbFocus.R3)

    module_function

    # Every annual row of one indicator, newest survey first. One request (R1 to R8).
    def get_expectations(indicator, base_url: BASE_URL, timeout: Apis::Http::DEFAULT_TIMEOUT, user_agent: Apis::Http::USER_AGENT)
      fn = "bcbFocus.getExpectations"
      client = Apis::Http.client(fn, BASE_URL, base_url:, timeout:, user_agent:)
      text = indicator_of(fn, indicator)
      quoted = text.gsub("'", "''").b.gsub(/[^A-Za-z0-9_.~-]/) { |byte| format("%%%02X", byte.ord) }
      reply = Apis::Http.get(client, "#{PATH}?$filter=Indicador%20eq%20%27#{quoted}%27&#{ORDER}")
      raise ApiError.new(:not_found, fn, "bcbFocus.R6", "#{fn}: HTTP 404") if reply.status == 404

      body = Apis::Http.json_of(reply.text, number_key: client.number_key)
      raise Apis::Http.mismatch(fn) unless body.is_a?(Hash)

      Apis::Item.array_of(fn, body["value"]).map { |raw| expectation_of(fn, raw, client.number_key) }
    end

    # The indicator without its C-NORM-2 spaces: text of 256 code points at most, and not empty (R1).
    def indicator_of(fn, value)
      raise ApiError.bad_argument(fn, "indicator", "bcbFocus.R1", "indicator is over 256 code points") unless Apis::Text.within_cap?(value)
      raise ApiError.new(:invalid_input, fn, "bcbFocus.R1", "#{fn}: indicator is not valid text", field: "indicator") if Apis::Http.text(value).nil?

      text = Apis::Text.trimmed(value)
      raise ApiError.bad_argument(fn, "indicator", "bcbFocus.R1", "indicator is empty") if text.empty?

      text
    end

    # One row of the reply (R3), or upstream.
    def expectation_of(fn, raw, number_key)
      raise Apis::Http.mismatch(fn) unless raw.is_a?(Hash) && FIELDS.all? { |name| raw.key?(name) }

      row = Apis::Item.new(fn, raw, number_key)
      raise Apis::Http.mismatch(fn) if Apis::IsoDate.parse_day(row.text("Data")).nil?

      Expectation.new(indicator: row.text("Indicador"), detail: row.opt_text("IndicadorDetalhe"), survey_date: row.text("Data"),
        reference_year: row.text("DataReferencia"), mean: row.decimal("Media"), median: row.decimal("Mediana"),
        standard_deviation: row.decimal("DesvioPadrao"), min: optional_decimal(row, raw, "Minimo"),
        max: optional_decimal(row, raw, "Maximo"), respondents: count_of(fn, row, raw, "numeroRespondentes"),
        base_count: count_of(fn, row, raw, "baseCalculo") || raise(Apis::Http.mismatch(fn)))
    end

    # A decimal field, or nil when the reply sends null.
    def optional_decimal(row, raw, name)
      row.decimal(name) unless raw[name].nil?
    end

    # A count, or nil when the reply sends null: a whole number from 0 to 2^53 - 1 from its decimal text, so 118.0 is 118.
    def count_of(fn, row, raw, name)
      return nil if raw[name].nil?

      text = row.decimal(name)
      raise Apis::Http.mismatch(fn) unless text.match?(/\A[0-9]+\z/) && text.to_i <= COUNT_MAX

      text.to_i
    end

    private_class_method :indicator_of, :expectation_of, :optional_decimal, :count_of
    private_constant :BASE_URL, :PATH, :ORDER, :FIELDS, :COUNT_MAX
  end
end
