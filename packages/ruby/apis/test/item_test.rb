# frozen_string_literal: true

require "test_helper"
require_relative "support"
require "brasil_interface/apis"

# The reader of one reply object: each typed field is read as its rule says, and any other value is upstream.
class ApisItemTest < Minitest::Test
  Item = BrasilInterface::Apis::Item

  def test_an_optional_text_or_integer_is_nil_only_for_null
    item = Item.new("f", {"t" => nil, "n" => nil})

    assert_nil item.opt_text("t")
    assert_nil item.opt_int("n")
  end

  def test_an_optional_field_of_another_type_is_upstream
    item = Item.new("f", {"t" => 1, "n" => "1", "big" => 2**60})

    assert_equal :upstream, upstream { item.opt_text("t") }
    assert_equal :upstream, upstream { item.opt_int("n") }
    assert_equal :upstream, upstream { item.opt_int("big") }
  end

  def test_a_decimal_is_the_short_text_of_the_number
    item = Item.new("f", {"whole" => 13, "short" => 13.75})

    assert_equal "13", item.decimal("whole")
    assert_equal "13.75", item.decimal("short")
  end

  def test_a_decimal_that_is_text_or_has_an_exponent_is_upstream
    item = Item.new("f", {"text" => "13.75", "exponent" => 1.0e-5})

    assert_equal :upstream, upstream { item.decimal("text") }
    assert_equal :upstream, upstream { item.decimal("exponent") }
  end

  def upstream(&block)
    assert_raises(BrasilInterface::ApiError, &block).kind
  end
end
