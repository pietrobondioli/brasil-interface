# frozen_string_literal: true

require "simplecov"

SimpleCov.start do
  enable_coverage :branch
  cover "lib/**/*.rb"
  cover "apis/lib/**/*.rb"
  skip "/test/"
  minimum_coverage line: 100, branch: 100
end

require "minitest/autorun"
require "securerandom"
require "brasil_interface"
require "brasil_interface/eval"

# The first SecureRandom draws come back as the given values, then the real source. A generator whose first
# candidate is all one digit must retry, so this reaches its retry branch.
module ZeroDraws
  def with_zero_draws(count, &) = with_draws(*Array.new(count, 0), &)

  def with_draws(*values)
    real = SecureRandom.method(:random_number)
    queue = values.dup
    SecureRandom.define_singleton_method(:random_number) { |n| queue.empty? ? real.call(n) : queue.shift }
    yield
  ensure
    SecureRandom.singleton_class.remove_method(:random_number)
  end
end

# The library error with its kind, function and rule checked (C-ERR-3). The message starts with the spec id.
module ErrorRule
  def assert_error(kind, function, rule, &block)
    error = assert_raises(BrasilInterface::Error, &block)

    assert_equal [kind, function, rule], [error.kind, error.function, error.rule]
    assert error.message.start_with?(function)
  end
end

Minitest::Test.include ZeroDraws

# The error the block raises, checked by kind, function, rule and field (C-ERR-3). Messages are not compared.
module ErrorAssertions
  def assert_error(kind, function, rule, field: nil, &block)
    error = assert_raises(BrasilInterface::Error, &block)
    assert_equal [kind, function, rule, field], [error.kind, error.function, error.rule, error.field]
  end
end

Minitest::Test.include ErrorAssertions
Minitest::Test.include ErrorRule
