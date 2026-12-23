# frozen_string_literal: true

require "test_helper"

class CreditCardTest < Minitest::Test
  CARD = BrasilInterface::CreditCard

  def test_valid_accepts_a_luhn_number_of_12_to_19_digits
    ["4242424242424242", "5555555555554444", "378282246310005", "424242424242", "4242424242424242428"].each do |value|
      assert CARD.valid?(value)
    end
  end

  def test_valid_takes_ascii_spaces_as_separators_and_nothing_else
    assert CARD.valid?(" 4242 4242 4242 4242 ")
    ["4242-4242-4242-4242", "4242.4242.4242.4242", "４２４２４２４２４２４２４２４２"].each do |value|
      refute CARD.valid?(value), value
    end
  end

  def test_valid_is_false_for_a_bad_length_or_a_failed_luhn_sum
    ["42424242424", "42424242424242424242", "4242424242424243", "4242a42424242424", "", "   ", "a" * 257].each do |value|
      refute CARD.valid?(value), value.inspect
    end
  end

  def test_valid_never_raises_on_a_value_that_is_not_text
    [nil, 4242424242424242, :"4242424242424242", ["4242424242424242"], "\xFF".b].each do |value|
      refute CARD.valid?(value), value.inspect
    end
  end

  def test_the_eval_program_answers_for_a_card_number
    assert_equal({returns: true}, BrasilInterface::Eval.respond('{"fn":"creditCard.isValid","args":["4242424242424242"]}'))
    assert_equal({returns: false}, BrasilInterface::Eval.respond('{"fn":"creditCard.isValid","args":[null]}'))
  end
end
