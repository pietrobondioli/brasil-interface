# frozen_string_literal: true

require "test_helper"

class NormaliseTest < Minitest::Test
  SHAPE = BrasilInterface::Normalise::Shape.new(separators: " .-", pattern: /\A[0-9]{11}\z/, upper: false, rule: "test.R1")

  def test_trims_unicode_white_space_but_not_bom
    assert_equal "72424561770", BrasilInterface::Normalise.canonical("　 724.245.617-70 ", SHAPE)
    assert_nil BrasilInterface::Normalise.canonical("﻿72424561770", SHAPE)
  end

  def test_length_is_counted_in_code_points
    assert_nil BrasilInterface::Normalise.canonical("\u{1F600}" * 257, SHAPE)
    assert_nil BrasilInterface::Normalise.canonical("1" * 256, SHAPE)
  end

  def test_non_strings_are_not_values
    assert_nil BrasilInterface::Normalise.canonical(52_998_224_725, SHAPE)
    assert_nil BrasilInterface::Normalise.canonical("\xFF".b, SHAPE)
  end

  def test_a_value_that_is_not_text_has_no_collapse
    assert_nil BrasilInterface::Normalise.collapse(5)
    assert_equal "a b", BrasilInterface::Normalise.collapse(" a \u3000 b ")
  end
end
