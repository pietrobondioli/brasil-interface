# frozen_string_literal: true

module BrasilInterface
  # IBGE: states, regions, municipalities and CNAE subclasses (ibge.R1 to R12).
  module Ibge
    # A state, with its region.
    State = Data.define(:ibge_code, :uf, :name, :region)
    Region = Data.define(:ibge_code, :code, :name)
    Municipality = Data.define(:ibge_code, :name, :uf)
    CnaeSubclass = Data.define(:code, :description, :class_code, :observations)

    BASE_URL = "https://servicodados.ibge.gov.br"
    SEVEN_DIGITS = /\A[0-9]{7}\z/

    module_function

    # The 27 states, by UF (R1).
    def list_states(base_url: BASE_URL, timeout: Apis::Http::DEFAULT_TIMEOUT, user_agent: Apis::Http::USER_AGENT)
      fn = "ibge.listStates"
      body = Apis::Http.get_json(Apis::Http.client(fn, BASE_URL, base_url:, timeout:, user_agent:), "/api/v1/localidades/estados")
      Apis::Item.list(fn, body).map { |raw| state_of(raw) }.sort_by(&:uf)
    end

    # The five regions, by code (R2).
    def list_regions(base_url: BASE_URL, timeout: Apis::Http::DEFAULT_TIMEOUT, user_agent: Apis::Http::USER_AGENT)
      fn = "ibge.listRegions"
      body = Apis::Http.get_json(Apis::Http.client(fn, BASE_URL, base_url:, timeout:, user_agent:), "/api/v1/localidades/regioes")
      Apis::Item.list(fn, body).map { |raw| region_of(raw) }.sort_by(&:code)
    end

    # The municipalities of a UF, by IBGE code (R3, R8).
    def list_municipalities(uf, base_url: BASE_URL, timeout: Apis::Http::DEFAULT_TIMEOUT, user_agent: Apis::Http::USER_AGENT)
      fn = "ibge.listMunicipalities"
      client = Apis::Http.client(fn, BASE_URL, base_url:, timeout:, user_agent:)
      body = Apis::Http.get_json(client, "/api/v1/localidades/estados/#{Apis::Text.uf_of(fn, uf)}/municipios")
      Apis::Item.list(fn, body).map { |raw| municipality_of(raw) }.sort_by(&:ibge_code)
    end

    # The municipality with a 7-digit IBGE code, or nil (R4, R5).
    def get_municipality(code, base_url: BASE_URL, timeout: Apis::Http::DEFAULT_TIMEOUT, user_agent: Apis::Http::USER_AGENT)
      fn = "ibge.getMunicipality"
      client = Apis::Http.client(fn, BASE_URL, base_url:, timeout:, user_agent:)
      one_of(fn, Apis::Http.get_json(client, "/api/v1/localidades/municipios/#{code_of(fn, code)}")) { |raw| municipality_of(raw) }
    end

    # The CNAE subclass with a 7-digit code, or nil (R9, R11).
    def get_cnae(code, base_url: BASE_URL, timeout: Apis::Http::DEFAULT_TIMEOUT, user_agent: Apis::Http::USER_AGENT)
      fn = "ibge.getCnae"
      client = Apis::Http.client(fn, BASE_URL, base_url:, timeout:, user_agent:)
      one_of(fn, Apis::Http.get_json(client, "/api/v2/cnae/subclasses/#{code_of(fn, code)}")) { |raw| cnae_of(raw) }
    end

    # A record, or nil for the empty list the API gives for an unknown code (R11).
    def one_of(fn, body)
      return nil if body.is_a?(Array) && body.empty?

      yield Apis::Item.new(fn, body)
    end

    # A code of seven ASCII digits, or invalid_argument (R2).
    def code_of(fn, value)
      raise ApiError.bad_argument(fn, "code", "ibge.R2", "code is over 256 code points") unless Apis::Text.within_cap?(value)
      raise ApiError.new(:invalid_input, fn, "C-NORM-1", "#{fn}: code is not valid text", field: "code") if Apis::Http.text(value).nil?

      code = Apis::Text.trimmed(value).delete(" ")
      return code if SEVEN_DIGITS.match?(code)

      raise ApiError.bad_argument(fn, "code", "ibge.R2", "code is not 7 digits")
    end

    def state_of(raw)
      State.new(ibge_code: raw.id, uf: raw.text("sigla"), name: raw.text("nome"), region: region_of(raw.item("regiao")))
    end

    def region_of(raw)
      Region.new(ibge_code: raw.id, code: raw.text("sigla"), name: raw.text("nome"))
    end

    # The UF is read under regiao-imediata: microrregiao is null for some municipalities (R8).
    def municipality_of(raw)
      uf = raw.item("regiao-imediata").item("regiao-intermediaria").item("UF")
      Municipality.new(ibge_code: raw.id, name: raw.text("nome"), uf: uf.text("sigla"))
    end

    def cnae_of(raw)
      CnaeSubclass.new(code: raw.id, description: raw.text("descricao"), class_code: raw.item("classe").id,
        observations: raw.texts("observacoes"))
    end

    private_class_method :one_of, :code_of, :state_of, :region_of, :municipality_of, :cnae_of
    private_constant :BASE_URL, :SEVEN_DIGITS
  end
end
