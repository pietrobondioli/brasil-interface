# frozen_string_literal: true

require "test_helper"

class BankTest < Minitest::Test
  BANK = BrasilInterface::Bank

  def test_get_by_code_finds_the_participant_after_trimming
    assert_equal BANK::BankInfo.new(ispb: "00000000", short_name: "BCO DO BRASIL S.A.", code: "001",
      participates_in_compe: true, main_access: "RSFN", full_name: "Banco do Brasil S.A.", start_date: "2002-04-22"),
      BANK.get_by_code("001")
    assert_equal "60701190", BANK.get_by_code(" 341 ").ispb
    assert_equal "CAIXA ECONOMICA FEDERAL", BANK.get_by_code("104").short_name
  end

  def test_get_by_ispb_finds_the_participant_with_no_code_as_nil
    assert_equal "001", BANK.get_by_ispb("00000000").code
    bacen = BANK.get_by_ispb("00038166")

    assert_equal ["Bacen", nil, false], [bacen.short_name, bacen.code, bacen.participates_in_compe]
    assert_equal "Balcão B3", BANK.get_by_ispb(" 28719664 ").short_name
  end

  def test_an_absent_or_malformed_code_is_nil
    ["000", "0", "01", "n/a", "", "１２３", "0" * 257, nil].each do |key|
      assert_nil BANK.get_by_code(key), key.inspect
    end
  end

  def test_an_absent_or_malformed_ispb_is_nil
    ["99999999", "0000000", "0000000a", "", nil].each do |key|
      assert_nil BANK.get_by_ispb(key), key.inspect
    end
  end

  def test_list_gives_the_474_participants_in_ascending_ispb_order
    everyone = BANK.list

    assert_equal 474, everyone.length
    assert_equal "00000000", everyone.first.ispb
    assert_equal everyone.map(&:ispb).sort, everyone.map(&:ispb)
  end
end
