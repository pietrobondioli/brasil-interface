# frozen_string_literal: true

require "test_helper"

class CnaeTest < Minitest::Test
  CNAE = BrasilInterface::Cnae
  CAP_OK = "4929902#{" " * 249}"

  def test_accepts_seven_digits_or_the_printed_form_with_spaces_anywhere
    ["4929902", "4929-9/02", " 4929902 ", "49 29902", "4929 -9/ 02", "9700500", CAP_OK].each { |v| assert CNAE.valid?(v) }
  end

  def test_rejects_codes_outside_the_table_and_malformed_values
    ["0111300", "0000000", "", "   ", "492990", "49299022", "49.29902", "4929-9-02", "4929-9/0", "4929x02",
      "４９２９９０２", "٤٩٢٩٩٠٢", "4929\n902", "4929.9x2", "#{CAP_OK} "].each { |v| refute CNAE.valid?(v), v }
  end

  def test_a_value_that_is_not_a_string_is_not_valid
    refute CNAE.valid?(nil)
    refute CNAE.valid?(4929902)
    refute CNAE.valid?("4" * 257)
  end

  def test_get_returns_the_record_as_the_source_serves_it
    info = CNAE.get("4929-9/02")

    assert_equal "4929902", info.code
    assert_equal "TRANSPORTE RODOVIÁRIO COLETIVO DE PASSAGEIROS, SOB REGIME DE FRETAMENTO, INTERMUNICIPAL, " \
      "INTERESTADUAL E INTERNACIONAL", info.description
    assert_equal "4929902", CNAE.get(CAP_OK).code
  end

  def test_get_keeps_the_trailing_space_of_a_description_as_served
    assert_equal "BARES E OUTROS ESTABELECIMENTOS ESPECIALIZADOS EM SERVIR BEBIDAS, COM ENTRETENIMENTO ",
      CNAE.get("5611205").description
  end

  def test_get_gives_nil_for_a_code_outside_the_table_and_for_a_malformed_value
    ["0111300", "", "49.29902", "4929x02", nil, "4" * 257].each { |v| assert_nil CNAE.get(v), v.inspect }
  end

  def test_format_gives_the_printed_form
    assert_equal "4929-9/02", CNAE.format("4929902")
    assert_equal "4929-9/02", CNAE.format("4929-9/02")
    assert_equal "0000-0/00", CNAE.format("0000000")
  end

  def test_parse_gives_the_seven_digits
    assert_equal "4929902", CNAE.parse("4929-9/02")
    assert_equal "4929902", CNAE.parse("\u00A04929 902\u00A0")
  end

  def test_format_and_parse_read_a_value_of_the_cap
    assert_equal "4929-9/02", CNAE.format(CAP_OK)
    assert_equal "4929902", CNAE.parse(CAP_OK)
  end

  def test_names_the_rule_a_bad_value_breaks
    {
      "49.29902" => "cnae.R3", "49.29-9-02" => "cnae.R3", "4929-9-02" => "cnae.R3", "4929-9/0" => "cnae.R3",
      "4929x02" => "cnae.R1", "4929É02" => "cnae.R1", "４９２９９０２" => "cnae.R1", "4929\n902" => "cnae.R1",
      "492990" => "cnae.R1", "" => "cnae.R1", "#{CAP_OK} " => "cnae.R1", "4929_902" => "cnae.R3"
    }.each do |v, rule|
      assert_error(:invalid_input, "cnae.parse", rule) { CNAE.parse(v) }
      assert_error(:invalid_input, "cnae.format", rule) { CNAE.format(v) }
    end
  end

  def test_a_non_string_is_cnae_r1
    assert_error(:invalid_input, "cnae.parse", "cnae.R1") { CNAE.parse(nil) }
  end
end
