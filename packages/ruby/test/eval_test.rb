# frozen_string_literal: true

require "test_helper"
require "stringio"

class EvalTest < Minitest::Test
  def run_line(line)
    out = StringIO.new
    BrasilInterface::Eval.run(StringIO.new("#{line}\n"), out)
    JSON.parse(out.string)
  end

  def test_records_are_lower_camel
    assert_equal({"returns" => {"fiscalRegion" => "1", "states" => %w[DF GO MS MT TO]}},
      run_line('{"fn":"cpf.getInfo","args":["00000000191"]}'))
  end

  def test_string_options_become_symbols_and_bad_values_are_errors
    response = run_line('{"fn":"voterId.isValid","args":["102345670388"],"options":{"mode":"loose"}}')

    assert_equal({"error" => {"kind" => "invalid_argument", "function" => "voterId.isValid",
                              "message" => "voterId.isValid: mode must be one of permissive, strict", "rule" => "C-OPT-2",
                              "field" => "mode"}}, response)
  end

  def test_unknown_option_key_is_invalid_argument_naming_the_key
    response = run_line('{"fn":"cpf.format","args":["17286809725"],"options":{"mask":true}}')

    assert_equal "invalid_argument", response.dig("error", "kind")
    assert_equal "mask", response.dig("error", "field")
  end

  def test_options_that_are_not_an_object_are_invalid_argument_naming_options
    %w[[] "x"].each do |options|
      response = run_line(%({"fn":"cpf.format","args":["17286809725"],"options":#{options}}))

      assert_equal "options", response.dig("error", "field"), options
    end
  end

  def test_a_null_options_object_or_value_is_not_given
    assert_equal({"returns" => "172.868.097-25"}, run_line('{"fn":"cpf.format","args":["17286809725"],"options":null}'))
    assert_equal({"returns" => "172.868.097-25"}, run_line('{"fn":"cpf.format","args":["17286809725"],"options":{"obfuscate":null}}'))
  end

  def test_a_whole_number_argument_written_as_a_float_is_read_as_an_integer
    assert_equal "invalid_input", run_line('{"fn":"cpf.format","args":[2.0]}').dig("error", "kind")
    assert_equal "invalid_input", run_line('{"fn":"cpf.format","args":[1e20]}').dig("error", "kind")
    assert_equal "invalid_input", run_line('{"fn":"cpf.format","args":[1.5]}').dig("error", "kind")
  end

  def test_a_pix_record_with_an_unknown_field_names_it
    response = run_line('{"fn":"pixCode.build","args":[{"pixKey":"a@b.co","merchantName":"Loja","merchantCity":"Recife","ammount":"1.00"}]}')

    assert_equal "ammount", response.dig("error", "field")
  end

  def test_a_pix_record_that_is_not_an_object_names_the_argument
    assert_equal "fields", run_line('{"fn":"pixCode.build","args":["x"]}').dig("error", "field")
  end

  def test_a_bad_pix_field_is_named_in_lower_camel
    response = run_line('{"fn":"pixCode.build","args":[{"merchantName":"Loja","merchantCity":"Recife"}]}')

    assert_equal "pixKey", response.dig("error", "field")
  end

  def test_blank_lines_are_skipped
    out = StringIO.new
    BrasilInterface::Eval.run(StringIO.new("\n  \n"), out)

    assert_empty out.string
  end

  def test_a_line_that_is_not_json_is_a_crash
    assert_equal ["crash"], run_line("not json").keys
  end

  def test_unknown_function_and_non_string_are_not_crashes_for_predicates
    assert_equal({"crash" => "unknown function: cpf.nope"}, run_line('{"fn":"cpf.nope","args":[]}'))
    assert_equal({"returns" => false}, run_line('{"fn":"cpf.isValid","args":[17286809725]}'))
  end

  def test_more_arguments_than_the_function_takes_are_refused
    assert_equal({"refused" => "cpf.isValid takes 1 arguments, got 2"},
      run_line('{"fn":"cpf.isValid","args":["17286809725","x"]}'))
  end
end
