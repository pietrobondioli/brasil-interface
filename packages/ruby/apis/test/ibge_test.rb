# frozen_string_literal: true

require "test_helper"
require_relative "support"

# The IBGE client's reading of a reply and of its arguments, for what the replay fixtures do not give.
class ApisIbgeTest < Minitest::Test
  include ApisSupport

  Ibge = BrasilInterface::Ibge
  Item = BrasilInterface::Apis::Item
  Text = BrasilInterface::Apis::Text

  def test_a_safe_integer_id_is_written_as_text
    assert_equal "12", Item.new("f", {"id" => 12}).id
    assert_equal "9007199254740991", Item.new("f", {"id" => 9_007_199_254_740_991}).id
  end

  def test_a_code_over_256_code_points_is_invalid_argument_before_the_trim_and_any_request
    requests = with_reply(ok("{}")) do |seen|
      error = assert_raises(BrasilInterface::ApiError) { Ibge.get_municipality(" " * 250 + "3550308") }
      assert_equal [:invalid_argument, "C-NORM-8", "code"], [error.kind, error.rule, error.field]
      seen
    end

    assert_empty requests
  end

  def test_a_text_id_is_kept
    assert_equal "x1", Item.new("f", {"id" => "x1"}).id
  end

  def test_an_id_that_is_neither_is_upstream
    assert_raises(BrasilInterface::ApiError) { Item.new("f", {"id" => 2**60}).id }
    assert_raises(BrasilInterface::ApiError) { Item.new("f", {"id" => nil}).id }
  end

  def test_an_item_is_an_object
    assert_raises(BrasilInterface::ApiError) { Item.new("f", []) }
  end

  def test_a_field_is_read_with_the_type_its_reader_expects
    item = Item.new("f", {"nome" => "x", "tags" => ["a"]})

    assert_equal "x", item.text("nome")
    assert_equal ["a"], item.texts("tags")
  end

  def test_a_field_of_another_type_or_a_missing_object_is_upstream
    item = Item.new("f", {"nome" => "x", "tags" => ["a"]})
    assert_raises(BrasilInterface::ApiError) { item.text("tags") }
    assert_raises(BrasilInterface::ApiError) { item.texts("nome") }
    assert_raises(BrasilInterface::ApiError) { item.item("nada") }
  end

  def test_an_argument_is_trimmed_and_checked
    assert_equal "RR", Text.uf_of("f", " rr ")
    assert_equal "1400100", Ibge.send(:code_of, "f", " 1400100 ")
  end

  def test_a_uf_that_is_not_one_of_the_27_is_invalid_argument
    assert_equal :invalid_argument, invalid_argument { Text.uf_of("f", "\xFF\xFE".b) }
    assert_equal :invalid_argument, invalid_argument { Text.uf_of("f", "XX") }
  end

  def test_a_code_that_is_not_seven_digits_is_invalid_argument
    assert_equal :invalid_argument, invalid_argument { Ibge.send(:code_of, "f", "123") }
  end

  def test_a_code_that_is_not_utf8_text_is_invalid_input # DEC-342
    assert_equal :invalid_input, assert_raises(BrasilInterface::ApiError) { Ibge.send(:code_of, "f", "\xFF".b) }.kind
  end

  def test_a_code_that_is_not_a_string_is_invalid_input # DEC-342
    assert_equal :invalid_input, assert_raises(BrasilInterface::ApiError) { Ibge.send(:code_of, "f", 1400100) }.kind
  end

  def test_a_reply_that_is_not_a_list_is_upstream
    assert_equal :upstream, upstream { Item.list("f", {}) }
    assert_equal :upstream, upstream { Ibge.send(:one_of, "f", 5) { raise "not reached" } }
  end

  def invalid_argument(&block)
    assert_raises(BrasilInterface::ApiError, &block).kind
  end

  def upstream(&block)
    assert_raises(BrasilInterface::ApiError, &block).kind
  end
end
