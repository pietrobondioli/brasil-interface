# frozen_string_literal: true

require "test_helper"
require "brasil_interface/apis"
require "brasil_interface/apis/eval"
require "json"
require "net/http"
require "open3"
require "pathname"
require "uri"

# Every apis case through Apis::Eval.respond, the handler bin/eval runs, against tools/replay/server.py, compared
# the way tools/conformance/run.py compares. The retries wait for real seconds, so the cases run in parallel.
class ApisConformanceTest < Minitest::Test
  parallelize_me!

  ROOT = Pathname.new(__dir__).ascend.find { |dir| dir.join("spec/cases").directory? }
  CASES = ["spec/cases", "tools/replay/cases"]
    .flat_map { |dir| ROOT.join(dir).glob("*.json").sort }
    .map { |file| JSON.parse(file.read) }
    .select { |doc| doc["package"] == "apis" }
    .flat_map { |doc| doc["cases"] }

  # tools/replay/server.py prints LISTENING <port> and stops when its stdin closes.
  REPLAY_IN, replay_out, _wait = Open3.popen2("python3", "-I", ROOT.join("tools/replay/server.py").to_s)
  REPLAY_URL = "http://127.0.0.1:#{replay_out.gets.delete_prefix("LISTENING ").to_i}"
  Minitest.after_run { REPLAY_IN.close }

  def respond(fn, args, options)
    line = JSON.generate({fn:, args:, options:})
    JSON.parse(JSON.generate(BrasilInterface::Apis::Eval.respond(line)))
  end

  def assert_result(c, got)
    expect = c["expect"]
    return assert_equal({"returns" => expect["returns"]}, got) unless expect.key?("error")

    assert_equal ["error"], got.keys
    want = expect["error"]

    assert_equal want["kind"], got.dig("error", "kind")
    assert_equal c["fn"], got.dig("error", "function")
    assert_equal %w[field function kind message rule], got["error"].keys.reject { |k| k == "retryAfter" }.sort
    refute_empty got.dig("error", "message")
    assert got.dig("error", "field"), "invalid_argument names its field" if want["kind"] == "invalid_argument"
    return unless want.key?("retryAfter")

    seen = got.dig("error", "retryAfter")
    if want["retryAfter"].is_a?(Integer) && seen.is_a?(Integer)
      assert_in_delta want["retryAfter"], seen, 2
    elsif want["retryAfter"].nil?
      assert_nil seen
    else
      assert_equal want["retryAfter"], seen
    end
  end

  CASES.each do |c|
    define_method("test_#{c["id"]}") do
      options = c.fetch("options", {}).dup
      key = "#{c["id"]}/#{c["fn"].split(".").first}/#{c["fixture"]}"
      # A sem-requisicao case with its own baseUrl sends no request, so it keeps that baseUrl and skips the replay.
      replayed = c.key?("fixture") && !(c["fixture"] == "sem-requisicao" && options.key?("baseUrl"))
      if replayed
        slash = options["baseUrl"].to_s.end_with?("/") ? "/" : ""
        options["baseUrl"] = "#{REPLAY_URL}/#{key}#{slash}"
      end

      assert_result(c, respond(c["fn"], c["args"], options))
      assert_equal "", Net::HTTP.get(URI("#{REPLAY_URL}/_check/#{key}")) if replayed
    end
  end
end
