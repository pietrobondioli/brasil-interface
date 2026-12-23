# frozen_string_literal: true

require "test_helper"
require_relative "support"
require "brasil_interface/apis/eval"
require "stringio"

# The eval program of the apis package, one line at a time.
class ApisEvalTest < Minitest::Test
  include ApisSupport

  def run_line(line)
    out = StringIO.new
    BrasilInterface::Apis::Eval.run(StringIO.new("#{line}\n"), out)
    JSON.parse(out.string)
  end

  def test_a_bad_option_key_is_invalid_argument
    response = run_line('{"fn":"ibge.listRegions","args":[],"options":{"mode":"strict"}}')

    assert_equal({"error" => {"kind" => "invalid_argument", "function" => "ibge.listRegions",
                              "message" => "ibge.listRegions: unknown option mode", "rule" => "C-OPT-1", "field" => "mode"}}, response)
  end

  def test_options_that_are_not_an_object_are_invalid_argument_naming_options
    %w[[] "x"].each do |options|
      response = run_line(%({"fn":"ibge.listRegions","args":[],"options":#{options}}))

      assert_equal "options", response.dig("error", "field"), options
    end
  end

  def test_a_null_options_object_is_not_given
    response = with_reply(ok("[]")) { run_line('{"fn":"ibge.listRegions","args":[],"options":null}') }

    assert_equal({"returns" => []}, response)
  end

  def test_a_base_url_that_is_not_absolute_http_is_invalid_argument_before_any_request
    response = with_reply(ok("[]")) { run_line('{"fn":"ibge.listRegions","args":[],"options":{"baseUrl":"https:///host"}}') }

    assert_equal "baseUrl", response.dig("error", "field")
    assert_equal "invalid_argument", response.dig("error", "kind")
  end

  def test_an_unknown_function_or_a_line_that_is_not_json_is_a_crash
    assert_equal({"crash" => "unknown function: ibge.nope"}, run_line('{"fn":"ibge.nope"}'))
    assert_equal ["crash"], run_line("not json").keys
  end

  def test_records_are_lower_camel_and_nested_records_too
    body = '[{"id": 12, "sigla": "RO", "nome": "Rondônia", "regiao": {"id": 1, "sigla": "N", "nome": "Norte"}}]'
    response = with_reply(ok(body)) { run_line('{"fn":"ibge.listStates","args":[]}') }

    assert_equal({"returns" => [{"ibgeCode" => "12", "uf" => "RO", "name" => "Rondônia",
                                 "region" => {"ibgeCode" => "1", "code" => "N", "name" => "Norte"}}]}, response)
  end

  def test_blank_lines_are_skipped
    out = StringIO.new
    BrasilInterface::Apis::Eval.run(StringIO.new("\n  \n"), out)

    assert_empty out.string
  end

  def test_a_rate_limit_reply_carries_its_retry_after
    error = BrasilInterface::ApiError.new(:rate_limited, "ibge.listRegions", "C-ERR-2", "x", retry_after: 30)

    assert_equal({kind: "rate_limited", function: "ibge.listRegions", message: "x", rule: "C-ERR-2", field: nil,
                  retryAfter: 30}, BrasilInterface::Apis::Eval.error_body(error))
  end

  def test_more_arguments_than_the_function_takes_are_refused
    assert_equal({"refused" => "ibge.listStates takes 0 arguments, got 1"},
      run_line('{"fn":"ibge.listStates","args":["x"]}'))
  end

  def test_a_city_that_is_not_text_is_refused_by_the_rule_of_the_city
    assert_equal "cep.R13", run_line('{"fn":"cep.getInfoByAddress","args":["SP",5,"Paulista"]}').dig("error", "rule")
  end
end
