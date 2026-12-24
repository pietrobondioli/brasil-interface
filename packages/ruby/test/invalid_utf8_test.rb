# frozen_string_literal: true

require "test_helper"

# Bytes that are not valid UTF-8 are not a value (C-NORM-1), and no function raises anything but the library's own
# error for them (C-ERR-6). The eval protocol is JSON, so no case can carry them.
class InvalidUtf8Test < Minitest::Test
  include BrasilInterface

  BAD = ["2026-01-01\xFF", "\xED\xA0\x80", "\xC3", "72424561770".encode(Encoding::UTF_16LE)].freeze
  PIX = {pix_key: "a@b.co", merchant_name: "Loja", merchant_city: "Recife", amount: "1.00", txid: "ABC", description: "x"}.freeze

  PREDICATES = {
    "Boleto" => ->(v) { Boleto.valid?(v) },
    "BrDate" => ->(v) { BrDate.holiday?(v) },
    "Cnh" => ->(v) { Cnh.valid?(v) },
    "Cnpj" => ->(v) { Cnpj.valid?(v) },
    "Cpf" => ->(v) { Cpf.valid?(v) },
    "Ie" => ->(v) { Ie.valid?(v, "SP") },
    "LegalNature" => ->(v) { LegalNature.valid?(v) },
    "LegalProcess" => ->(v) { LegalProcess.valid?(v) },
    "Phone" => ->(v) { Phone.valid?(v) },
    "Pis" => ->(v) { Pis.valid?(v) },
    "PixCode" => ->(v) { PixCode.valid?(v) },
    "Renavam" => ->(v) { Renavam.valid?(v) },
    "VoterId" => ->(v) { VoterId.valid?(v) }
  }.freeze

  ARGUMENTS = {
    "a boleto day" => ->(v) { Boleto.get_info("", as_of: v) },
    "a holiday uf" => ->(v) { BrDate.holiday?("2026-01-01", uf: v) },
    "an ie uf" => ->(v) { Ie.valid?("1", v) },
    "an amount" => ->(v) { Currency.format(v) },
    "a cpf" => ->(v) { Cpf.format(v) },
    "a phone" => ->(v) { Phone.format(v) },
    "a legal nature" => ->(v) { LegalNature.format(v) },
    "a legal process" => ->(v) { LegalProcess.format(v) }
  }.freeze

  PREDICATES.each do |name, call|
    define_method("test_#{name}_valid_is_false") { BAD.each { |v| refute call.call(v) } }
  end

  ARGUMENTS.each do |name, call|
    define_method("test_#{name}_raises_the_library_error") do
      BAD.each { |v| assert_raises(BrasilInterface::Error) { call.call(v) } }
    end
  end

  PIX.each_key do |field|
    define_method("test_pix_#{field}_is_invalid_argument_naming_it") do
      BAD.each do |v|
        error = assert_raises(BrasilInterface::Error) { PixCode.build(PixCode::PixCodeInput.new(**PIX, field => v)) }

        assert_equal [:invalid_argument, Wire.camel(field)], [error.kind, error.field]
      end
    end
  end

  def test_a_municipality_name_or_code_finds_nothing
    BAD.each do |v|
      assert_nil Municipality.get_by_code(v)
      assert_nil Municipality.get_code_by_name(v, "SP")
    end
  end
end
