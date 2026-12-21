# frozen_string_literal: true

require "test_helper"
require "uri"

# What each gem would ship, and that `gem push` cannot send it (docs/ci-security.md).
class GemspecTest < Minitest::Test
  ROOT = File.expand_path("..", __dir__)
  SPECS = %w[brasil_interface.gemspec apis/brasil_interface-apis.gemspec].map { |path| Gem::Specification.load(File.join(ROOT, path)) }

  def test_the_push_host_is_not_a_url_so_a_push_stops_before_any_request
    SPECS.each do |spec|
      assert_raises(URI::InvalidURIError) { URI.parse(spec.metadata.fetch("allowed_push_host")) }
    end
  end

  def test_the_eval_program_is_not_shipped
    SPECS.each do |spec|
      assert_includes spec.files.join(" "), ".rb"
      assert_empty spec.files.grep(/eval|registry/)
    end
  end
end
