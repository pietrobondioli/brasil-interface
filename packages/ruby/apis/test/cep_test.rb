# frozen_string_literal: true

require "test_helper"
require_relative "support"
require "brasil_interface/apis"

# The CEP client: the provider's address, the searches, and the reply shapes the replay fixtures do not give.
class ApisCepTest < Minitest::Test
  include ApisSupport

  Cep = BrasilInterface::Cep
  ApiError = BrasilInterface::ApiError

  def test_viacep_is_the_default_provider_and_its_base_url_is_sent
    requests = with_reply(ok('{"cep": "01001-000", "uf": "SP", "localidade": "São Paulo", "bairro": "Sé", "logradouro": "Praça da Sé"}')) do |seen|
      Cep.get_address_info("01001000")
      seen
    end

    assert_equal ["https://viacep.com.br/ws/01001000/json/"], requests
  end

  def test_a_city_over_256_code_points_is_invalid_input_before_any_request
    requests = with_reply(ok("[]")) do |seen|
      error = assert_raises(ApiError) { Cep.get_info_by_address("SP", "x" * 257, "Paulista") }
      assert_equal [:invalid_input, "C-NORM-8", "city"], [error.kind, error.rule, error.field]
      seen
    end

    assert_empty requests
  end

  def test_an_unknown_provider_is_invalid_argument_before_any_request
    error = with_reply(ok("{}")) { assert_raises(ApiError) { Cep.get_address_info("01001000", provider: :cepAberto) } }

    assert_equal [:invalid_argument, "provider", "cep.R23"], [error.kind, error.field, error.rule]
  end

  def test_a_provider_given_as_a_string_is_invalid_argument_even_when_it_is_a_provider
    error = with_reply(ok("{}")) { assert_raises(ApiError) { Cep.get_address_info("01001000", provider: "brasilApi") } }

    assert_equal [:invalid_argument, "provider", "cep.R23"], [error.kind, error.field, error.rule]
  end

  def test_a_city_or_street_that_is_not_valid_text_is_invalid_input_before_any_request
    [["S\xED\xA0\x80ao", "Paulista", "city"], ["Sao", "Paulista\x80", "street"]].each do |city, street, field|
      requests, error = with_reply(ok("[]")) do |seen|
        [seen, assert_raises(ApiError) { Cep.get_info_by_address("SP", city, street) }]
      end

      assert_empty requests
      assert_equal [:invalid_input, field, "C-NORM-1"], [error.kind, error.field, error.rule]
    end
  end

  def test_a_viacep_cep_that_is_not_eight_digits_is_upstream
    error = with_reply(ok('{"cep": "0100", "uf": "SP", "localidade": "x", "bairro": "", "logradouro": ""}')) do
      assert_raises(ApiError) { Cep.get_address_info("01001000") }
    end

    assert_equal :upstream, error.kind
  end

  def test_a_brasilapi_cep_that_is_not_eight_digits_is_upstream
    error = with_reply(ok('{"cep": "1", "state": "SP", "city": "x", "neighborhood": "", "street": ""}')) do
      assert_raises(ApiError) { Cep.get_address_info("01001000", provider: :brasilApi) }
    end

    assert_equal :upstream, error.kind
  end

  def test_a_search_term_shorter_than_three_characters_is_invalid_input
    error = with_reply(ok("[]")) { assert_raises(ApiError) { Cep.get_info_by_address("SP", "Sa", "Paulista") } }

    assert_equal [:invalid_input, "city", "cep.R13"], [error.kind, error.field, error.rule]
  end

  def test_a_search_term_is_percent_encoded_as_encode_uri_component_does
    requests = with_reply(ok("[]")) do |seen|
      Cep.get_info_by_address("sp", "São Paulo", "Rua (A) & B!")
      seen
    end

    assert_equal ["https://viacep.com.br/ws/SP/S%C3%A3o%20Paulo/Rua%20(A)%20%26%20B!/json/"], requests
  end
end
