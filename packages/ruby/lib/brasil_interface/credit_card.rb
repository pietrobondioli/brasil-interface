# frozen_string_literal: true

module BrasilInterface
  # Credit card number (PAN): 12 to 19 digits whose last digit passes the Luhn check (creditCard.R1 to R7).
  # Brand and issuer are not checked (creditCard.R6).
  module CreditCard
    SHAPE = Normalise::Shape.new(rule: "creditCard.R1", separators: " ", pattern: /\A[0-9]{12,19}\z/, upper: false)

    module_function

    # Return whether `value` is a card number that passes Luhn (creditCard.R1 to R4). Never raises: a bad value is false
    # (creditCard.R7).
    def valid?(value)
      digits = Normalise.canonical(value, SHAPE)
      !digits.nil? && luhn?(digits)
    end

    # The Luhn sum is divisible by 10. Every second digit from the right is doubled, minus 9 when above 9 (creditCard.R3, R4).
    def luhn?(digits)
      sum = digits.reverse.each_char.with_index.sum do |c, i|
        d = Digits.char_value(c)
        next d if i.even?

        (d * 2 > 9) ? d * 2 - 9 : d * 2
      end
      (sum % 10).zero?
    end

    private_class_method :luhn?
    private_constant :SHAPE
  end
end
