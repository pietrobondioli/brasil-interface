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

    assert_equal({"error" => {"kind" => "invalid_argument", "function" => "voterId.isValid"}}, response)
  end

  def test_unknown_option_key_is_invalid_argument
    response = run_line('{"fn":"cpf.format","args":["52998224725"],"options":{"mask":true}}')

    assert_equal "invalid_argument", response.dig("error", "kind")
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
    assert_equal({"returns" => false}, run_line('{"fn":"cpf.isValid","args":[52998224725]}'))
  end
end
