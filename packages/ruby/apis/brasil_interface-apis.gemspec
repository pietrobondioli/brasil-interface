# frozen_string_literal: true

Gem::Specification.new do |spec|
  spec.name = "brasil_interface-apis"
  spec.version = "0.1.0"
  spec.summary = "Network clients for Brazilian public data: BCB SGS and IBGE."
  spec.authors = ["Pietro Bondioli"]
  spec.required_ruby_version = ">= 3.2"
  spec.files = Dir["lib/**/*.rb", "sig/**/*.rbs"]
  spec.require_paths = ["lib"]
end
