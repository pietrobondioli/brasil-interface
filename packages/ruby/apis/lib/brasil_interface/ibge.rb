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
    MAX_SAFE = (2**53) - 1
    # Unicode White_Space (C-NORM-2), as the core gem spells it.
    INNER = /[^\u0009-\u000D \u0085\u00A0\u1680\u2000-\u200A\u2028\u2029\u202F\u205F\u3000](?:.*[^\u0009-\u000D \u0085\u00A0\u1680\u2000-\u200A\u2028\u2029\u202F\u205F\u3000])?/m
    UFS = %w[AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO].freeze
    TWO_LETTERS = /\A[A-Za-z]{2}\z/
    SEVEN_DIGITS = /\A[0-9]{7}\z/

    # One object of a reply. A field that is missing or of the wrong type is upstream (R12).
    class Item
      def initialize(fn, value)
        raise Apis::Http.mismatch(fn) unless value.is_a?(Hash)

        @fn = fn
        @fields = value
      end

      def item(name)
        Item.new(@fn, @fields[name])
      end

      def text(name)
        text_of(@fields[name])
      end

      def texts(name)
        array_of(@fields[name]).map { |t| text_of(t) }
      end

      # The `id`, as text. The API writes it as a number or as text.
      def id
        value = @fields["id"]
        text_of((value.is_a?(Integer) && value.abs <= MAX_SAFE) ? value.to_s : value)
      end

      private

      def text_of(value)
        raise Apis::Http.mismatch(@fn) unless value.is_a?(String)

        value
      end

      def array_of(value)
        raise Apis::Http.mismatch(@fn) unless value.is_a?(Array)

        value
      end
    end

    module_function

    # The 27 states, by UF (R1).
    def list_states(base_url: BASE_URL, timeout: Apis::Http::DEFAULT_TIMEOUT, user_agent: Apis::Http::USER_AGENT)
      fn = "ibge.listStates"
      body = Apis::Http.get_json(Apis::Http.client(fn, BASE_URL, base_url:, timeout:, user_agent:), "/api/v1/localidades/estados")
      list_of(fn, body) { |raw| state_of(raw) }.sort_by(&:uf)
    end

    # The five regions, by code (R2).
    def list_regions(base_url: BASE_URL, timeout: Apis::Http::DEFAULT_TIMEOUT, user_agent: Apis::Http::USER_AGENT)
      fn = "ibge.listRegions"
      body = Apis::Http.get_json(Apis::Http.client(fn, BASE_URL, base_url:, timeout:, user_agent:), "/api/v1/localidades/regioes")
      list_of(fn, body) { |raw| region_of(raw) }.sort_by(&:code)
    end

    # The municipalities of a UF, by IBGE code (R3, R8).
    def list_municipalities(uf, base_url: BASE_URL, timeout: Apis::Http::DEFAULT_TIMEOUT, user_agent: Apis::Http::USER_AGENT)
      fn = "ibge.listMunicipalities"
      client = Apis::Http.client(fn, BASE_URL, base_url:, timeout:, user_agent:)
      body = Apis::Http.get_json(client, "/api/v1/localidades/estados/#{uf_of(fn, uf)}/municipios")
      list_of(fn, body) { |raw| municipality_of(raw) }.sort_by(&:ibge_code)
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

    def array_of(fn, value)
      raise Apis::Http.mismatch(fn) unless value.is_a?(Array)

      value
    end

    def list_of(fn, body)
      array_of(fn, body).map { |item| yield Item.new(fn, item) }
    end

    # A record, or nil for the empty list the API gives for an unknown code (R11).
    def one_of(fn, body)
      return nil if body.is_a?(Array) && body.empty?

      yield Item.new(fn, body)
    end

    # The UF of a UF argument, trimmed and upper case, or invalid_argument (C-NORM-9).
    def uf_of(fn, value)
      code = trimmed(value)
      return code.upcase if TWO_LETTERS.match?(code) && UFS.include?(code.upcase)

      raise ApiError.bad_argument(fn, "uf", "C-NORM-9", "uf is not one of the 27 codes")
    end

    # A code of seven ASCII digits, or invalid_argument (R2).
    def code_of(fn, value)
      code = trimmed(value)
      return code if SEVEN_DIGITS.match?(code)

      raise ApiError.bad_argument(fn, "code", "ibge.R2", "code is not 7 digits")
    end

    # The text of an argument, trimmed; "" when it is not valid UTF-8 text, so it fails the check after.
    def trimmed(value)
      Apis::Http.text(value).to_s[INNER].to_s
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

    private_class_method :list_of, :array_of, :one_of, :uf_of, :code_of, :trimmed, :state_of, :region_of, :municipality_of, :cnae_of
    private_constant :BASE_URL, :MAX_SAFE, :INNER, :UFS, :TWO_LETTERS, :SEVEN_DIGITS
  end
end
