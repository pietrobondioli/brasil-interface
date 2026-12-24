# frozen_string_literal: true

module BrasilInterface
  # BrasilAPI: CNPJ, banks, DDD, holidays, FIPE brands, ISBN, NCM, Pix participants, .br availability, reference rates
  # and CPTEC forecasts (brasilApi.R1 to R20).
  module BrasilApi
    # A bank or payment institution. `code` is the COMPE code, or nil.
    Bank = Data.define(:ispb, :name, :code, :full_name)
    DddInfo = Data.define(:state, :cities)
    Holiday = Data.define(:date, :name, :category)
    FipeBrand = Data.define(:code, :name)
    CnpjInfo = Data.define(:cnpj, :legal_name, :trade_name, :status, :opened_on, :city, :uf, :zip_code)
    IsbnBook = Data.define(:isbn, :title, :subtitle, :authors, :publisher, :year)
    NcmCode = Data.define(:code, :description, :start_date, :end_date)
    PixParticipant = Data.define(:ispb, :name, :short_name, :modality, :participation_type, :started_on)
    DomainAvailability = Data.define(:domain, :available)
    Rate = Data.define(:name, :value)
    CptecDay = Data.define(:date, :condition, :min, :max)
    CptecForecast = Data.define(:city, :state, :updated_on, :days)

    BASE_URL = "https://brasilapi.com.br"
    DIGITS_14 = /\A[0-9]{14}\z/
    DIGITS_8 = /\A[0-9]{8}\z/
    DIGITS_2 = /\A[0-9]{2}\z/
    ISBN = /\A(?:[0-9]{9}[0-9Xx]|[0-9]{13})\z/
    DOMAIN = /\A(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+br\z/
    DOMAIN_LONGEST = 253
    YEAR_FIRST = 1900
    YEAR_LAST = 2199
    AVAILABILITY = %w[AVAILABLE REGISTERED UNAVAILABLE].freeze

    module_function

    # The CNPJ of one company, with the 14 digits the route takes (R3, R4).
    def cnpj(value, base_url: BASE_URL, timeout: Apis::Http::DEFAULT_TIMEOUT, user_agent: Apis::Http::USER_AGENT)
      fn = "brasilApi.cnpj"
      client = Apis::Http.client(fn, BASE_URL, base_url:, timeout:, user_agent:)
      key = Apis::Text.key_of(fn, "cnpj", "brasilApi.R3", value, DIGITS_14, %r{[./ -]})
      refusal = Apis::Http::Refusal.new(field: "cnpj", rule: "brasilApi.R3")
      cnpj_of(Apis::Item.new(fn, Apis::Http.get_json(client, "/api/cnpj/v1/#{key}", refusal:)))
    end

    # Every bank and payment institution, by ISPB (R5).
    def banks(base_url: BASE_URL, timeout: Apis::Http::DEFAULT_TIMEOUT, user_agent: Apis::Http::USER_AGENT)
      fn = "brasilApi.banks"
      body = Apis::Http.get_json(Apis::Http.client(fn, BASE_URL, base_url:, timeout:, user_agent:), "/api/banks/v1")
      Apis::Item.list(fn, body).map { |raw| bank_of(raw) }.sort_by(&:ispb)
    end

    # The state and the cities of an area code, or nil when there is no such DDD (R6, R7).
    def ddd(value, base_url: BASE_URL, timeout: Apis::Http::DEFAULT_TIMEOUT, user_agent: Apis::Http::USER_AGENT)
      fn = "brasilApi.ddd"
      client = Apis::Http.client(fn, BASE_URL, base_url:, timeout:, user_agent:)
      key = Apis::Text.key_of(fn, "ddd", "brasilApi.R6", value, DIGITS_2)
      refusal = Apis::Http::Refusal.new(field: "ddd", rule: "brasilApi.R6")
      Apis::Http.record_or_404(client, "/api/ddd/v1/#{key}", refusal:) { |raw| ddd_of(raw) }
    end

    # The national holidays of one year, from 1900 to 2199, by date and name (R8, R9).
    def holidays(year, base_url: BASE_URL, timeout: Apis::Http::DEFAULT_TIMEOUT, user_agent: Apis::Http::USER_AGENT)
      fn = "brasilApi.holidays"
      client = Apis::Http.client(fn, BASE_URL, base_url:, timeout:, user_agent:)
      body = Apis::Http.get_json(client, "/api/feriados/v1/#{int_in(fn, "year", "brasilApi.R8", year, YEAR_FIRST, YEAR_LAST)}")
      Apis::Item.list(fn, body).map { |raw| holiday_of(raw) }.sort_by { |holiday| [holiday.date, holiday.name] }
    end

    # The car brands of the FIPE table, by code. The price lookup is not specified (R10, DEC-161).
    def fipe(base_url: BASE_URL, timeout: Apis::Http::DEFAULT_TIMEOUT, user_agent: Apis::Http::USER_AGENT)
      fn = "brasilApi.fipe"
      body = Apis::Http.get_json(Apis::Http.client(fn, BASE_URL, base_url:, timeout:, user_agent:), "/api/fipe/marcas/v1")
      Apis::Item.list(fn, body).map { |raw| brand_of(raw) }.sort_by(&:code)
    end

    # One book by its ISBN, with the spaces and hyphens removed. The X of an ISBN-10 is upper case (R11, R12).
    def isbn(value, base_url: BASE_URL, timeout: Apis::Http::DEFAULT_TIMEOUT, user_agent: Apis::Http::USER_AGENT)
      fn = "brasilApi.isbn"
      client = Apis::Http.client(fn, BASE_URL, base_url:, timeout:, user_agent:)
      key = Apis::Text.key_of(fn, "isbn", "brasilApi.R11", value, ISBN, %r{[ -]}).upcase
      refusal = Apis::Http::Refusal.new(field: "isbn", rule: "brasilApi.R11")
      isbn_of(Apis::Item.new(fn, Apis::Http.get_json(client, "/api/isbn/v1/#{key}", refusal:)))
    end

    # One NCM code, or nil when the code is not in the nomenclature (R13, R14).
    def ncm(value, base_url: BASE_URL, timeout: Apis::Http::DEFAULT_TIMEOUT, user_agent: Apis::Http::USER_AGENT)
      fn = "brasilApi.ncm"
      client = Apis::Http.client(fn, BASE_URL, base_url:, timeout:, user_agent:)
      key = Apis::Text.key_of(fn, "code", "brasilApi.R13", value, DIGITS_8, %r{\.})
      Apis::Http.record_or_404(client, "/api/ncm/v1/#{key}") { |raw| ncm_of(raw) }
    end

    # The institutions that take part in Pix, by ISPB (R15).
    def pix_participants(base_url: BASE_URL, timeout: Apis::Http::DEFAULT_TIMEOUT, user_agent: Apis::Http::USER_AGENT)
      fn = "brasilApi.pixParticipants"
      body = Apis::Http.get_json(Apis::Http.client(fn, BASE_URL, base_url:, timeout:, user_agent:), "/api/pix/v1/participants")
      Apis::Item.list(fn, body).map { |raw| participant_of(raw) }.sort_by(&:ispb)
    end

    # Whether a `.br` domain is free to register. An availability lookup, not RDAP (R16, R17, DEC-163).
    def registro_br_availability(domain, base_url: BASE_URL, timeout: Apis::Http::DEFAULT_TIMEOUT, user_agent: Apis::Http::USER_AGENT)
      fn = "brasilApi.registroBrAvailability"
      client = Apis::Http.client(fn, BASE_URL, base_url:, timeout:, user_agent:)
      key = domain_of(fn, domain)
      availability_of(fn, Apis::Item.new(fn, Apis::Http.get_json(client, "/api/registrobr/v1/#{key}")))
    end

    # The reference rates and indexes, by name (R18).
    def rates(base_url: BASE_URL, timeout: Apis::Http::DEFAULT_TIMEOUT, user_agent: Apis::Http::USER_AGENT)
      fn = "brasilApi.rates"
      client = Apis::Http.client(fn, BASE_URL, base_url:, timeout:, user_agent:)
      body = Apis::Http.get_json(client, "/api/taxas/v1", keep_numbers: true)
      Apis::Item.list(fn, body, client.number_key).map { |raw| rate_of(raw) }.sort_by(&:name)
    end

    # The forecast of a CPTEC city by its city code, or nil when there is no such city (R19, R20, DEC-164).
    def cptec(city_id, base_url: BASE_URL, timeout: Apis::Http::DEFAULT_TIMEOUT, user_agent: Apis::Http::USER_AGENT)
      fn = "brasilApi.cptec"
      client = Apis::Http.client(fn, BASE_URL, base_url:, timeout:, user_agent:)
      id = int_in(fn, "cityId", "brasilApi.R19", city_id, 1, Apis::Item::MAX_SAFE)
      Apis::Http.record_or_404(client, "/api/cptec/v1/clima/previsao/#{id}") { |raw| cptec_of(raw) }
    end

    # A whole number inside the range, or invalid_argument naming the field (R8, R19).
    def int_in(fn, field, rule, value, low, high)
      return value if value.is_a?(Integer) && value.between?(low, high)

      raise ApiError.bad_argument(fn, field, rule, "#{field} is outside #{low} to #{high}")
    end

    # The domain in lower case ASCII, or invalid_argument (R16).
    def domain_of(fn, value)
      raise ApiError.bad_argument(fn, "domain", "brasilApi.R16", "domain is over 256 code points") unless Apis::Text.within_cap?(value)
      raise ApiError.new(:invalid_input, fn, "C-NORM-1", "#{fn}: domain is not valid text", field: "domain") if Apis::Http.text(value).nil?

      key = Apis::Text.trimmed(value).downcase(:ascii)
      return key if key.length <= DOMAIN_LONGEST && DOMAIN.match?(key)

      raise ApiError.bad_argument(fn, "domain", "brasilApi.R16", "domain is not a .br name")
    end

    def cnpj_of(raw)
      CnpjInfo.new(cnpj: raw.text("cnpj"), legal_name: raw.text("razao_social"), trade_name: raw.text("nome_fantasia"),
        status: raw.text("descricao_situacao_cadastral"), opened_on: raw.opt_text("data_inicio_atividade"),
        city: raw.text("municipio"), uf: raw.text("uf"), zip_code: raw.digits("cep", 8))
    end

    def bank_of(raw)
      Bank.new(ispb: raw.text("ispb"), name: raw.text("name"), code: raw.opt_int("code"), full_name: raw.text("fullName"))
    end

    def ddd_of(raw)
      DddInfo.new(state: raw.text("state"), cities: raw.texts("cities"))
    end

    def holiday_of(raw)
      Holiday.new(date: raw.text("date"), name: raw.text("name"), category: raw.text("type"))
    end

    def brand_of(raw)
      FipeBrand.new(code: raw.text("valor"), name: raw.text("nome"))
    end

    def isbn_of(raw)
      IsbnBook.new(isbn: raw.digits("isbn", 13), title: raw.text("title"), subtitle: raw.opt_text("subtitle"),
        authors: raw.texts("authors"), publisher: raw.opt_text("publisher"), year: raw.opt_int("year"))
    end

    def ncm_of(raw)
      NcmCode.new(code: raw.digits("codigo", 8, drop: "."), description: raw.text("descricao"),
        start_date: raw.text("data_inicio"), end_date: raw.text("data_fim"))
    end

    def participant_of(raw)
      PixParticipant.new(ispb: raw.text("ispb"), name: raw.text("nome"), short_name: raw.text("nome_reduzido"),
        modality: raw.text("modalidade_participacao"), participation_type: raw.text("tipo_participacao"),
        started_on: raw.opt_text("inicio_operacao"))
    end

    # The status is one of the three the service gives. Another one is a change of shape (R17, DEC-163).
    def availability_of(fn, raw)
      status = raw.text("status")
      raise Apis::Http.mismatch(fn) unless AVAILABILITY.include?(status)

      DomainAvailability.new(domain: raw.text("fqdn"), available: status == "AVAILABLE")
    end

    def rate_of(raw)
      Rate.new(name: raw.text("nome"), value: raw.decimal("valor"))
    end

    def cptec_of(raw)
      CptecForecast.new(city: raw.text("cidade"), state: raw.text("estado"), updated_on: raw.text("atualizado_em"),
        days: raw.list("clima").map { |day| cptec_day_of(day) })
    end

    def cptec_day_of(raw)
      CptecDay.new(date: raw.text("data"), condition: raw.text("condicao_desc"), min: raw.opt_int("min"), max: raw.opt_int("max"))
    end

    private_class_method :int_in, :domain_of, :cnpj_of, :bank_of, :ddd_of, :holiday_of, :brand_of, :isbn_of, :ncm_of,
      :participant_of, :availability_of, :rate_of, :cptec_of, :cptec_day_of
    private_constant :BASE_URL, :DIGITS_14, :DIGITS_8, :DIGITS_2, :ISBN, :DOMAIN, :DOMAIN_LONGEST, :YEAR_FIRST, :YEAR_LAST,
      :AVAILABILITY
  end
end
