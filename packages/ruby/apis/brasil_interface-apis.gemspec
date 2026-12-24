# frozen_string_literal: true

Gem::Specification.new do |spec|
  spec.name = "brasil_interface-apis"
  spec.version = "0.1.0"
  spec.summary = "Network clients for Brazilian public data: BCB SGS, IBGE, BrasilAPI and CEP."
  spec.authors = ["Pietro Bondioli"]
  spec.required_ruby_version = ">= 3.2"
  spec.license = "MIT"
  # The eval program of the conformance runner is not part of the library.
  spec.files = (Dir["lib/**/*.rb", "sig/**/*.rbs", base: __dir__] + ["README.md", "LICENSE", "NOTICE"]).grep_v(%r{/(eval|registry(/[^/]+)?)\.rbs?\z})
  spec.homepage = "https://github.com/brasil-interface/brasil-interface"
  # No release before the release job exists (docs/ci-security.md). This is not a URL, so `gem push` stops when it
  # reads it, before any request. A real host here would be contacted.
  spec.metadata = {
    "homepage_uri" => spec.homepage,
    "source_code_uri" => "https://github.com/brasil-interface/brasil-interface/tree/main/packages/ruby/apis",
    "bug_tracker_uri" => "https://github.com/brasil-interface/brasil-interface/issues",
    "rubygems_mfa_required" => "true",
    "allowed_push_host" => "not published"
  }
  spec.require_paths = ["lib"]
end
