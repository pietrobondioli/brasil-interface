# frozen_string_literal: true

require "test_helper"
require_relative "support"
require "brasil_interface/apis"

# The BCB PTAX client: the default address, and the checks the replay fixtures do not reach.
class ApisBcbPtaxTest < Minitest::Test
  include ApisSupport

  def test_the_default_base_url_and_the_month_first_date_are_sent
    requests = with_reply(ok('{"value": []}')) do |seen|
      assert_nil BrasilInterface::BcbPtax.get_rate("usd", "2024-03-15")
      seen
    end

    assert_equal ["https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/CotacaoMoedaDia(moeda=@moeda,dataCotacao=@dataCotacao)?@moeda='USD'&@dataCotacao='03-15-2024'&$format=json"], requests
  end

  def test_the_latest_closing_bulletin_wins_whatever_the_order
    reply = ok('{"value": [{"tipoBoletim": "Fechamento PTAX", "dataHoraCotacao": "2024-03-15 13:00:00", "cotacaoCompra": 4.9, "cotacaoVenda": 5}, ' \
      '{"tipoBoletim": "Fechamento PTAX", "dataHoraCotacao": "2024-03-15 12:00:00", "cotacaoCompra": 4.1, "cotacaoVenda": 5}]}')

    rate = with_reply(reply) { BrasilInterface::BcbPtax.get_rate("USD", "2024-03-15") }

    assert_equal ["4.9", "5"], [rate.buy, rate.sell]
  end

  def test_a_currency_over_256_code_points_or_with_a_lone_surrogate_is_invalid_input_before_any_request
    ["A" * 257, "U\xED\xA0\x80SD"].each do |currency|
      requests = with_reply(ok("{}")) do |seen|
        error = assert_raises(BrasilInterface::ApiError) { BrasilInterface::BcbPtax.get_rate(currency, "2024-03-15") }
        assert_equal [:invalid_input, "bcbPtax.getRate", "bcbPtax.R1", "currency"], [error.kind, error.function, error.rule, error.field]
        seen
      end

      assert_empty requests
    end
  end
end
