# frozen_string_literal: true

require "test_helper"
require_relative "support"
require "brasil_interface/apis"

# The BrasilAPI client: the shapes and statuses that the replay fixtures do not give.
class ApisBrasilApiTest < Minitest::Test
  include ApisSupport

  BrasilApi = BrasilInterface::BrasilApi
  ApiError = BrasilInterface::ApiError

  def test_a_status_the_service_does_not_list_is_upstream
    error = with_reply(ok('{"fqdn": "a.com.br", "status": "PENDING"}')) do
      assert_raises(ApiError) { BrasilApi.registro_br_availability("a.com.br") }
    end

    assert_equal :upstream, error.kind
  end

  def test_an_isbn_reply_of_the_wrong_digit_count_is_upstream
    isbn = ok('{"isbn": "8535902775", "title": "T", "subtitle": null, "authors": ["A"], "publisher": null, "year": null}')
    error = with_reply(isbn) { assert_raises(ApiError) { BrasilApi.isbn("9788535902778") } }

    assert_equal :upstream, error.kind
  end

  def test_an_ncm_reply_of_the_wrong_digit_count_is_upstream
    ncm = ok('{"codigo": "8471301", "descricao": "D", "data_inicio": "2000-01-01", "data_fim": "9999-12-31"}')
    error = with_reply(ncm) { assert_raises(ApiError) { BrasilApi.ncm("84713012") } }

    assert_equal :upstream, error.kind
  end

  def test_a_cnpj_reply_of_the_wrong_zip_code_length_is_upstream
    cnpj = ok('{"cnpj": "00000000000191", "razao_social": "x", "nome_fantasia": "", ' \
      '"descricao_situacao_cadastral": "ATIVA", "data_inicio_atividade": null, "municipio": "B", "uf": "DF", "cep": "1234567"}')
    error = with_reply(cnpj) { assert_raises(ApiError) { BrasilApi.cnpj("00000000000191") } }

    assert_equal :upstream, error.kind
  end

  def test_a_400_that_names_no_field_is_upstream
    reply = BrasilInterface::Apis::Http::Reply.new(status: 400, retry_after: nil, text: "")
    error = with_reply(reply) { assert_raises(ApiError) { BrasilApi.ncm("84713012") } }

    assert_equal [:upstream, nil], [error.kind, error.field]
  end

  def test_a_400_that_names_its_field_is_invalid_input
    reply = BrasilInterface::Apis::Http::Reply.new(status: 400, retry_after: nil, text: "")
    error = with_reply(reply) { assert_raises(ApiError) { BrasilApi.cnpj("00000000000191") } }

    assert_equal [:invalid_input, "cnpj", "brasilApi.R3"], [error.kind, error.field, error.rule]
  end

  def test_the_default_base_url_and_the_paths_are_sent
    requests = with_reply(ok("[]")) do |seen|
      BrasilApi.banks
      BrasilApi.pix_participants
      BrasilApi.rates
      BrasilApi.fipe
      seen
    end

    assert_equal ["https://brasilapi.com.br/api/banks/v1", "https://brasilapi.com.br/api/pix/v1/participants",
      "https://brasilapi.com.br/api/taxas/v1", "https://brasilapi.com.br/api/fipe/marcas/v1"], requests
  end

  def test_a_holiday_year_is_sent_without_leading_zeros
    requests = with_reply(ok("[]")) do |seen|
      assert_empty BrasilApi.holidays(2026)
      seen
    end

    assert_equal ["https://brasilapi.com.br/api/feriados/v1/2026"], requests
  end
end
