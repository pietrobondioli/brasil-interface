defmodule BrasilInterface.CreditCardTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.CreditCard

  test "valid? takes 12 to 19 digits with a Luhn check digit, and a space is the only separator" do
    assert CreditCard.valid?("4242424242424242")
    assert CreditCard.valid?("4242 4242 4242 4242")
    assert CreditCard.valid?("  424242424242  ")
    assert CreditCard.valid?("4242424242424242428")
    assert CreditCard.valid?("0000000000000000")
    refute CreditCard.valid?("4242-4242-4242-4242")
    refute CreditCard.valid?("4242\t4242424242424242")
    refute CreditCard.valid?("4242424242424243")
    refute CreditCard.valid?("42424242424")
    refute CreditCard.valid?("42424242424242424242")
    refute CreditCard.valid?("4242a42424242424")
    refute CreditCard.valid?("４２４２４２４２４２４２４２４２")
    refute CreditCard.valid?("")
  end

  test "a bad value gives false and never raises" do
    refute CreditCard.valid?(nil)
    refute CreditCard.valid?(4_242_424_242_424_242)
    refute CreditCard.valid?(<<0xFF, 0xFE>>)
    long = String.duplicate("4", 257)
    refute CreditCard.valid?(long)
  end
end
