# frozen_string_literal: true

require "test_helper"

class CurrencyTest < Minitest::Test
  CURRENCY = BrasilInterface::Currency

  def test_parses_the_display_form_to_the_canonical_form
    {"R$ 1.234,56" => "1234.56", "1.234,56" => "1234.56", "R$ 1234567,89" => "1234567.89",
     "R$ 0,50" => "0.50", "R$ 00,00" => "0.00", "  R$ 12,00\t" => "12.00"}.each do |value, canonical|
      assert_equal canonical, CURRENCY.parse(value)
    end
  end

  def test_rejects_a_value_that_is_not_text_under_r20
    assert_error :invalid_input, "currency.parse", "currency.R20" do
      CURRENCY.parse(1234.56)
    end
  end

  def test_rejects_another_shape_under_r20
    ["R$1.234,56", "1234.56", "R$ 0,5", "R$ 1,234"].each do |value|
      assert_error :invalid_input, "currency.parse", "currency.R20" do
        CURRENCY.parse(value)
      end
    end
  end

  def test_rejects_misplaced_thousands_dots_under_r21
    ["12.34,56", "R$ 1.2345,67", "1.23.4,56"].each do |value|
      assert_error :invalid_input, "currency.parse", "currency.R21" do
        CURRENCY.parse(value)
      end
    end
  end

  def test_rejects_a_sign_and_a_value_over_the_cap_under_r23
    ["-1,00", "R$ -1,00", "1" * 300].each do |value|
      assert_error :invalid_input, "currency.parse", "currency.R23" do
        CURRENCY.parse(value)
      end
    end
  end
end
