# frozen_string_literal: true

require "test_helper"
require_relative "support"

# The IBGE client's reading of a reply and of its arguments, for what the replay fixtures do not give.
class ApisIbgeTest < Minitest::Test
  Ibge = BrasilInterface::Ibge

  def test_a_safe_integer_id_is_written_as_text
    assert_equal "12", Ibge::Item.new("f", {"id" => 12}).id
    assert_equal "9007199254740991", Ibge::Item.new("f", {"id" => 9_007_199_254_740_991}).id
  end

  def test_a_text_id_is_kept
    assert_equal "x1", Ibge::Item.new("f", {"id" => "x1"}).id
  end

  def test_an_id_that_is_neither_is_upstream
    assert_raises(BrasilInterface::ApiError) { Ibge::Item.new("f", {"id" => 2**60}).id }
    assert_raises(BrasilInterface::ApiError) { Ibge::Item.new("f", {"id" => nil}).id }
  end

  def test_an_item_is_an_object
    assert_raises(BrasilInterface::ApiError) { Ibge::Item.new("f", []) }
  end

  def test_a_field_is_read_with_the_type_its_reader_expects
    item = Ibge::Item.new("f", {"nome" => "x", "tags" => ["a"]})

    assert_equal "x", item.text("nome")
    assert_equal ["a"], item.texts("tags")
  end

  def test_a_field_of_another_type_or_a_missing_object_is_upstream
    item = Ibge::Item.new("f", {"nome" => "x", "tags" => ["a"]})
    assert_raises(BrasilInterface::ApiError) { item.text("tags") }
    assert_raises(BrasilInterface::ApiError) { item.texts("nome") }
    assert_raises(BrasilInterface::ApiError) { item.item("nada") }
  end

  def test_an_argument_is_trimmed_and_checked
    assert_equal "RR", Ibge.send(:uf_of, "f", " rr ")
    assert_equal "1400100", Ibge.send(:code_of, "f", " 1400100 ")
  end

  def test_a_uf_that_is_not_one_of_the_27_is_invalid_argument
    assert_equal :invalid_argument, invalid_argument { Ibge.send(:uf_of, "f", "\xFF\xFE".b) }
    assert_equal :invalid_argument, invalid_argument { Ibge.send(:uf_of, "f", "XX") }
  end

  def test_a_code_that_is_not_seven_digits_is_invalid_argument
    assert_equal :invalid_argument, invalid_argument { Ibge.send(:code_of, "f", "\xFF".b) }
    assert_equal :invalid_argument, invalid_argument { Ibge.send(:code_of, "f", 1400100) }
  end

  def test_a_reply_that_is_not_a_list_is_upstream
    assert_equal :upstream, upstream { Ibge.send(:list_of, "f", {}) { raise "not reached" } }
    assert_equal :upstream, upstream { Ibge.send(:one_of, "f", 5) { raise "not reached" } }
  end

  def invalid_argument(&block)
    assert_raises(BrasilInterface::ApiError, &block).kind
  end

  def upstream(&block)
    assert_raises(BrasilInterface::ApiError, &block).kind
  end
end
