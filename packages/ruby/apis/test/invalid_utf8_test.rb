# frozen_string_literal: true

require "test_helper"
require_relative "support"
require "brasil_interface/apis"

# Bytes that are not valid UTF-8 are not a value (C-NORM-1): each argument and option names itself before any request.
class ApisInvalidUtf8Test < Minitest::Test
  BAD = ["2024-01-01\xFF", "\xED\xA0\x80", "2024-01-01".encode(Encoding::UTF_16LE)].freeze
  LOCAL = {base_url: "http://127.0.0.1:9"}.freeze

  CALLS = {
    "start_date" => [:invalid_input, nil, ->(v) { BrasilInterface::BcbSgs.get_series(433, v, "2024-01-01", **LOCAL) }],
    "end_date" => [:invalid_input, nil, ->(v) { BrasilInterface::BcbSgs.get_series(433, "2024-01-01", v, **LOCAL) }],
    "code" => [:invalid_argument, "code", ->(v) { BrasilInterface::Ibge.get_municipality(v, **LOCAL) }],
    "cnae" => [:invalid_argument, "code", ->(v) { BrasilInterface::Ibge.get_cnae(v, **LOCAL) }],
    "uf" => [:invalid_argument, "uf", ->(v) { BrasilInterface::Ibge.list_municipalities(v, **LOCAL) }],
    "base_url" => [:invalid_argument, "baseUrl", ->(v) { BrasilInterface::Ibge.list_states(base_url: v) }],
    "user_agent" => [:invalid_argument, "userAgent", ->(v) { BrasilInterface::Ibge.list_states(user_agent: v, **LOCAL) }]
  }.freeze

  CALLS.each do |name, (kind, field, call)|
    define_method("test_#{name}") do
      BAD.each do |v|
        error = assert_raises(BrasilInterface::ApiError) { call.call(v) }

        assert_equal [kind, field], [error.kind, error.field]
      end
    end
  end

  def test_a_brasil_api_key_or_cep_that_is_not_valid_utf8_is_invalid_input_before_any_request
    {
      "cnpj" => ->(v) { BrasilInterface::BrasilApi.cnpj(v, **LOCAL) },
      "ddd" => ->(v) { BrasilInterface::BrasilApi.ddd(v, **LOCAL) },
      "domain" => ->(v) { BrasilInterface::BrasilApi.registro_br_availability(v, **LOCAL) },
      "cep" => ->(v) { BrasilInterface::Cep.get_address_info(v, **LOCAL) }
    }.each do |field, call|
      error = assert_raises(BrasilInterface::ApiError) { call.call("\xFF") }

      assert_equal [:invalid_input, "C-NORM-1", field], [error.kind, error.rule, error.field]
    end
  end

  def test_a_reply_body_is_not_json
    assert_nil BrasilInterface::Apis::Http.json_of("[\"\xFF\"]".b)
    assert_equal ["é"], BrasilInterface::Apis::Http.json_of("[\"é\"]".b)
  end
end
