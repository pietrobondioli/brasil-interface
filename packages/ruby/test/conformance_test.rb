# frozen_string_literal: true

require "test_helper"
require "json"
require "pathname"

# Every core case of spec/cases through Eval.respond, the handler bin/eval runs, compared the way
# tools/conformance/run.py check() compares. Property cases stay with the shared runner.
class ConformanceTest < Minitest::Test
  CASES_DIR = Pathname.new(__dir__).ascend.map { |dir| dir.join("spec/cases") }.find(&:directory?)
  CASES = CASES_DIR.glob("*.json").sort.map { |file| JSON.parse(file.read) }
    .select { |doc| doc["package"] == "core" }
    .flat_map { |doc| doc["cases"] }
    .reject { |c| c["expect"].key?("property") }

  def respond(c)
    line = JSON.generate({fn: c["fn"], args: c["args"], options: c.fetch("options", {})})
    JSON.parse(JSON.generate(BrasilInterface::Eval.respond(line)))
  end

  def assert_case(c)
    expect = c["expect"]
    got = respond(c)
    if expect.key?("error")
      assert_equal ["error"], got.keys
      error = got["error"]

      assert_equal({"kind" => expect["error"]["kind"], "function" => c["fn"]}, error.slice("kind", "function"))
      assert_equal %w[field function kind message rule], error.keys.sort
      refute_empty error["message"]
      assert error["field"], "invalid_argument names its field" if error["kind"] == "invalid_argument"
    elsif expect.key?("matches")
      assert_kind_of String, got["returns"]
      assert_match(/\A(?:#{expect["matches"]})\z/, got["returns"])
    else
      assert_equal({"returns" => expect["returns"]}, got)
    end
  end

  CASES.each do |c|
    define_method("test_#{c["id"]}") { assert_case(c) }
  end
end
