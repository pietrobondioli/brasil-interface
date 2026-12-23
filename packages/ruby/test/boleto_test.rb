# frozen_string_literal: true

require "test_helper"

class BoletoTest < Minitest::Test
  BOLETO = BrasilInterface::Boleto

  def test_generate_returns_a_valid_barcode
    20.times { assert BOLETO.valid?(BOLETO.generate) }
  end

  def test_generate_formatted_returns_a_valid_line
    line = BOLETO.generate(formatted: true)

    assert_equal 54, line.length
    assert BOLETO.valid?(line)
  end

  def test_generate_rejects_a_non_boolean_formatted
    assert_raises(BrasilInterface::Error) { BOLETO.generate(formatted: "yes") }
  end

  def test_format_of_an_arrecadacao_barcode_has_four_blocks
    line = BOLETO.format("82600000000" + "1" + "0" * 32)

    assert_equal 4, line.split(" ").length
  end

  def test_format_rejects_an_arrecadacao_identifier_outside_6_to_9
    error = assert_raises(BrasilInterface::Error) { BOLETO.format("8" + "0" * 43) }
    assert_equal "boleto.R8", error.rule
    assert_equal "boleto.format", error.function
  end
end
