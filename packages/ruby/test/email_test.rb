# frozen_string_literal: true

require "test_helper"

class EmailTest < Minitest::Test
  EMAIL = BrasilInterface::Email

  def test_common_addresses_are_valid
    assert EMAIL.valid?("pietro@example.com")
    assert EMAIL.valid?("USER@EXAMPLE.COM")
    assert EMAIL.valid?("user@xn--exemplo-9ta.com.br")
  end

  def test_ip_and_single_label_domains_are_valid
    assert EMAIL.valid?("user@192.168.0.1")
    assert EMAIL.valid?("user@localhost")
  end

  def test_dots_are_allowed_in_the_local_part
    assert EMAIL.valid?(".a@example.com")
    assert EMAIL.valid?("a..b@example.com")
  end

  def test_domain_labels_are_limited_to_63_characters
    assert EMAIL.valid?("user@#{"a" * 63}.com")
    refute EMAIL.valid?("user@#{"a" * 64}.com")
  end

  def test_hyphens_only_inside_a_label
    refute EMAIL.valid?("user@-example.com")
    refute EMAIL.valid?("user@example-.com")
    refute EMAIL.valid?("user@example..com")
  end

  def test_missing_parts_are_false
    refute EMAIL.valid?("userexample.com")
    refute EMAIL.valid?("@example.com")
    refute EMAIL.valid?("user@")
  end

  def test_trailing_dot_and_a_second_at_are_false
    refute EMAIL.valid?("user@example.com.")
    refute EMAIL.valid?("user@@example.com")
    refute EMAIL.valid?("a@b@c")
  end

  def test_quoted_local_parts_brackets_and_spaces_are_false
    refute EMAIL.valid?("\"a b\"@example.com")
    refute EMAIL.valid?("user@[192.168.0.1]")
    refute EMAIL.valid?("user name@example.com")
  end

  def test_only_ascii_is_accepted
    refute EMAIL.valid?("usuário@exemplo.com.br")
    refute EMAIL.valid?("user@exa_mple.com")
  end

  def test_a_newline_inside_the_value_is_not_a_line_end
    refute EMAIL.valid?("a@b.com\nx@y.com")
  end

  def test_surrounding_spaces_are_trimmed_before_the_check
    assert EMAIL.valid?("\tuser@example.com ")
    refute EMAIL.valid?("   ")
    refute EMAIL.valid?("")
  end

  def test_more_than_256_code_points_is_false_before_the_trim
    assert EMAIL.valid?("#{"a" * 244}@example.com")
    refute EMAIL.valid?("#{"a" * 245}@example.com")
    refute EMAIL.valid?(" #{"a" * 244}@example.com")
  end

  def test_a_value_that_is_not_text_is_false
    refute EMAIL.valid?(nil)
    refute EMAIL.valid?(42)
  end
end
