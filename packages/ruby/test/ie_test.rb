# frozen_string_literal: true

require "test_helper"

class IeTest < Minitest::Test
  Ie = BrasilInterface::Ie

  UFS_ON_HOLD = %w[AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SE TO].freeze

  def test_generate_is_valid_for_every_draw
    2000.times do
      plain = Ie.generate("SP")

      assert_match(/\A[0-9]{12}\z/, plain)
      assert Ie.valid?(plain, "SP")
    end
  end

  def test_generate_formatted_is_valid_for_every_draw
    2000.times do
      masked = Ie.generate("SP", formatted: true)

      assert_match(/\A[0-9]{3}\.[0-9]{3}\.[0-9]{3}\.[0-9]{3}\z/, masked)
      assert Ie.valid?(masked, "SP")
    end
  end

  # Head 12345678 gives DV1 5 (sum 247, mod 11 = 5); then 00 and DV2 4 (sum 257, mod 11 = 4).
  def test_generate_takes_the_two_check_digits_from_the_weights
    with_draws(1, 2, 3, 4, 5, 6, 7, 8, 0, 0) do
      assert_equal "123456785004", Ie.generate("SP")
    end
    with_draws(1, 2, 3, 4, 5, 6, 7, 8, 0, 0) do
      assert_equal "123.456.785.004", Ie.generate("SP", formatted: true)
    end
  end

  # Weighted sum 10 (mod 11) gives DV1 0: remainder 10 gives 0, not 10 (ie.R5).
  def test_generate_gives_zero_for_remainder_ten
    with_draws(0, 0, 0, 0, 0, 0, 0, 1, 0, 0) do
      assert_equal "000000010005", Ie.generate("SP")
    end
    assert Ie.valid?("000000010005", "SP")
  end

  def test_generate_raises_unsupported_for_every_uf_on_hold
    UFS_ON_HOLD.each do |uf|
      assert_error(:unsupported, "ie.generate", "ie.R1") { Ie.generate(uf) }
    end
  end

  def test_generate_raises_invalid_argument_naming_uf_for_a_code_outside_the_27
    assert_error(:invalid_argument, "ie.generate", "C-NORM-9", field: "uf") { Ie.generate("XX") }
  end

  def test_generate_checks_the_option_before_the_uf
    assert_error(:invalid_argument, "ie.generate", "C-OPT-2", field: "formatted") { Ie.generate("MG", formatted: "yes") }
  end

  def test_generate_trims_and_folds_the_uf
    assert_match(/\A[0-9]{12}\z/, Ie.generate(" sp "))
  end
end
