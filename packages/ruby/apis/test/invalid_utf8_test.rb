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

  def test_an_ibge_code_that_is_not_utf8_or_not_text_is_invalid_input_before_any_request # DEC-342
    [->(v) { BrasilInterface::Ibge.get_municipality(v, **LOCAL) }, ->(v) { BrasilInterface::Ibge.get_cnae(v, **LOCAL) }].each do |call|
      ["\xFF", "\xED\xA0\x80", "3550308".encode(Encoding::UTF_16LE), nil, 3_550_308].each do |v|
        error = assert_raises(BrasilInterface::ApiError) { call.call(v) }

        assert_equal [:invalid_input, "code"], [error.kind, error.field], v.inspect
      end
    end
  end

  def test_a_brasil_api_identifier_that_is_not_text_is_invalid_input # DEC-342
    {
      "cnpj" => ->(v) { BrasilInterface::BrasilApi.cnpj(v, **LOCAL) },
      "ddd" => ->(v) { BrasilInterface::BrasilApi.ddd(v, **LOCAL) },
      "isbn" => ->(v) { BrasilInterface::BrasilApi.isbn(v, **LOCAL) },
      "code" => ->(v) { BrasilInterface::BrasilApi.ncm(v, **LOCAL) },
      "domain" => ->(v) { BrasilInterface::BrasilApi.registro_br_availability(v, **LOCAL) }
    }.each do |field, call|
      error = assert_raises(BrasilInterface::ApiError) { call.call(nil) }

      assert_equal [:invalid_input, field], [error.kind, error.field], field
    end
  end

  def test_a_256_character_text_with_one_invalid_byte_is_the_length_error # DEC-345
    error = assert_raises(BrasilInterface::ApiError) { BrasilInterface::BrasilApi.cnpj("é" * 256 + "\xFF", **LOCAL) }

    assert_equal [:invalid_argument, "brasilApi.R3"], [error.kind, error.rule]
  end

  def test_a_byte_string_of_200_valid_characters_is_not_over_the_cap # DEC-345
    error = assert_raises(BrasilInterface::ApiError) { BrasilInterface::BrasilApi.cnpj("é".b * 200, **LOCAL) }

    assert_equal "brasilApi.R3", error.rule
  end

  def test_a_focus_indicator_over_the_cap_with_invalid_bytes_names_the_domain_rule # DEC-345
    error = assert_raises(BrasilInterface::ApiError) { BrasilInterface::BcbFocus.get_expectations("a" * 256 + "\xFF", **LOCAL) }

    assert_equal [:invalid_argument, "bcbFocus.R1"], [error.kind, error.rule]
    assert_includes error.message, "256"
  end
end
