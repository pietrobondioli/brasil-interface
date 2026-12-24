# frozen_string_literal: true

require "test_helper"
require_relative "support"
require "brasil_interface/apis"

# The BCB Focus client: the default address, and the checks the replay fixtures do not reach.
class ApisBcbFocusTest < Minitest::Test
  include ApisSupport

  def test_the_default_base_url_and_the_filter_are_sent
    requests = with_reply(ok('{"value": []}')) do |seen|
      assert_empty BrasilInterface::BcbFocus.get_expectations("IPCA 'x")
      seen
    end

    assert_equal ["https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais?$filter=Indicador%20eq%20%27IPCA%20%27%27x%27&$orderby=Data%20desc,DataReferencia%20desc&$format=json"], requests
  end

  def test_an_indicator_over_256_code_points_is_invalid_argument_and_a_lone_surrogate_invalid_input_before_any_request
    [["x" * 257, :invalid_argument, "bcbFocus.R1"], ["I\xED\xA0\x80PCA", :invalid_input, "bcbFocus.R1"]].each do |indicator, kind, rule|
      requests = with_reply(ok("{}")) do |seen|
        error = assert_raises(BrasilInterface::ApiError) { BrasilInterface::BcbFocus.get_expectations(indicator) }
        assert_equal [kind, "bcbFocus.getExpectations", rule, "indicator"], [error.kind, error.function, error.rule, error.field]
        seen
      end

      assert_empty requests
    end
  end

  def test_an_indicator_of_spaces_is_invalid_argument_before_any_request
    requests = with_reply(ok("{}")) do |seen|
      error = assert_raises(BrasilInterface::ApiError) { BrasilInterface::BcbFocus.get_expectations("  \u3000 ") }
      assert_equal [:invalid_argument, "indicator"], [error.kind, error.field]
      seen
    end

    assert_empty requests
  end
end
