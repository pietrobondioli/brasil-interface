# frozen_string_literal: true

module BrasilInterface
  # CEP: the address of one CEP from ViaCEP or BrasilAPI, and the addresses of a UF, city and street on ViaCEP
  # (cep.R9 to R28). Only the fields both providers give (DEC-159).
  module Cep
    CepAddress = Data.define(:cep, :uf, :city, :neighborhood, :street)

    VIA_CEP = "https://viacep.com.br"
    BRASIL_API = "https://brasilapi.com.br"
    PROVIDERS = {viaCep: VIA_CEP, brasilApi: BRASIL_API}.freeze
    SEPARATORS = /[.\- ]/
    EIGHT_DIGITS = /\A[0-9]{8}\z/
    # The shortest city or street a search takes (R13).
    MIN_SEARCH = 3
    # The bytes encodeURIComponent leaves as they are. Every other byte of a search term is percent-encoded (R28).
    ENCODED = /[^A-Za-z0-9\-_.!~*'()]/

    module_function

    # The address of one CEP, or nil when the provider does not have it (R11, R26, R27). `provider` is :viaCep (the
    # default) or :brasilApi, and `base_url` is that provider's address unless given (R23, DEC-158).
    def get_address_info(value, provider: :viaCep, base_url: PROVIDERS[provider], timeout: Apis::Http::DEFAULT_TIMEOUT,
      user_agent: Apis::Http::USER_AGENT)
      fn = "cep.getAddressInfo"
      provider = :viaCep if provider.nil? # a null provider is not given (DEC-334)
      raise ApiError.bad_argument(fn, "provider", "C-OPT-2", "provider is not viaCep or brasilApi") unless PROVIDERS.key?(provider)

      client = Apis::Http.client(fn, PROVIDERS.fetch(provider), base_url:, timeout:, user_agent:)
      key = Apis::Text.key_of(fn, "cep", cep_rule(value), value, EIGHT_DIGITS, SEPARATORS, kind: :invalid_input)
      if provider == :brasilApi
        Apis::Http.record_or_404(client, "/api/cep/v2/#{key}") { |raw| brasil_api_of(fn, raw) }
      else
        body = Apis::Http.get_json(client, "/ws/#{key}/json/")
        not_found?(body) ? nil : via_cep_of(fn, Apis::Item.new(fn, body))
      end
    end

    # The rule a CEP that is not eight digits breaks, in the order of the steps: cep.R1 over the cap or for the length,
    # cep.R2 for a symbol, cep.R3 for a letter (DEC-338, DEC-335).
    def cep_rule(value)
      return "cep.R1" unless Apis::Text.within_cap?(value)

      key = Apis::Text.trimmed(value).gsub(SEPARATORS, "")
      return "cep.R2" if key.match?(/[^A-Za-z0-9]/)

      key.match?(/[A-Za-z]/) ? "cep.R3" : "cep.R1"
    end

    # The addresses of a UF, city and street on ViaCEP, in the order of the reply, at most 50 (R14, R28).
    def get_info_by_address(uf, city, street, base_url: VIA_CEP, timeout: Apis::Http::DEFAULT_TIMEOUT,
      user_agent: Apis::Http::USER_AGENT)
      fn = "cep.getInfoByAddress"
      client = Apis::Http.client(fn, VIA_CEP, base_url:, timeout:, user_agent:)
      state = Apis::Text.uf_of(fn, uf)
      town = term_of(fn, "city", city)
      road = term_of(fn, "street", street)
      body = Apis::Http.get_json(client, "/ws/#{state}/#{encode(town)}/#{encode(road)}/json/")
      Apis::Item.list(fn, body).map { |raw| via_cep_of(fn, raw) }
    end

    # A search term once trimmed, or invalid_input when it is not valid UTF-8 (C-NORM-1), or is not text or is shorter
    # than three characters (R13).
    def term_of(fn, field, value)
      raise ApiError.new(:invalid_input, fn, "cep.R13", "#{fn}: #{field} is over 256 code points", field:) unless Apis::Text.within_cap?(value)
      raise ApiError.new(:invalid_input, fn, "C-NORM-1", "#{fn}: #{field} is not valid text", field:) unless Apis::Http.text(value)

      term = Apis::Text.trimmed(value)
      return term if term.length >= MIN_SEARCH

      raise ApiError.new(:invalid_input, fn, "cep.R13", "#{fn}: #{field} has fewer than 3 characters", field:)
    end

    # The UTF-8 bytes of a term, percent-encoded as encodeURIComponent does (R28).
    def encode(term)
      term.b.gsub(ENCODED) { |byte| "%%%02X" % byte.ord } # not format: Cep.format is a different method
    end

    # ViaCEP answers 200 with `erro` set when it does not have the CEP (R26).
    def not_found?(body)
      body.is_a?(Hash) && ["true", true].include?(body["erro"])
    end

    # Eight digits from a provider reply, or upstream (R25).
    def digits_of(fn, value)
      raise Apis::Http.mismatch(fn) unless EIGHT_DIGITS.match?(value)

      value
    end

    # R25: ViaCEP sends the CEP with a hyphen, which is removed.
    def via_cep_of(fn, raw)
      CepAddress.new(cep: digits_of(fn, raw.text("cep").sub("-", "")), uf: raw.text("uf"), city: raw.text("localidade"),
        neighborhood: raw.text("bairro"), street: raw.text("logradouro"))
    end

    # R25: the BrasilAPI fields.
    def brasil_api_of(fn, raw)
      CepAddress.new(cep: digits_of(fn, raw.text("cep")), uf: raw.text("state"), city: raw.text("city"),
        neighborhood: raw.text("neighborhood"), street: raw.text("street"))
    end

    private_class_method :cep_rule, :term_of, :encode, :not_found?, :digits_of, :via_cep_of, :brasil_api_of
    private_constant :VIA_CEP, :BRASIL_API, :PROVIDERS, :SEPARATORS, :EIGHT_DIGITS, :MIN_SEARCH, :ENCODED
  end
end
