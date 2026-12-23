# frozen_string_literal: true

require "test_helper"

class IsbnTest < Minitest::Test
  ISBN = BrasilInterface::Isbn

  def test_valid_accepts_an_isbn_13_with_prefix_978_or_979_and_the_check_digit_right
    ["978-92-95055-12-4", "9780306406157", "9791032305690", "9780000000040"].each do |value|
      assert ISBN.valid?(value)
    end
  end

  def test_valid_is_false_for_a_wrong_check_digit
    refute ISBN.valid?("9780306406158")
    refute ISBN.valid?("9780000000041")
  end

  def test_valid_accepts_prefix_979_and_rejects_any_other_prefix
    assert ISBN.valid?("9791032305690")
    refute ISBN.valid?("9770306406157")
    refute ISBN.valid?("1234567890123")
  end

  def test_valid_rejects_isbn_10_and_any_length_other_than_13
    ["0306406152", "030640615X", "978030640615", "97803064061577"].each do |value|
      refute ISBN.valid?(value), value
    end
  end

  def test_valid_removes_hyphens_and_spaces_anywhere
    ["978-0-306-40615-7", "978 0306406157", "9780306406157 "].each { |value| assert ISBN.valid?(value) }
  end

  def test_valid_rejects_other_characters
    ["978.0306406157", "９７８０３０６４０６１５７"].each { |value| refute ISBN.valid?(value), value }
  end

  def test_valid_is_false_for_an_empty_value_an_over_long_value_and_a_non_string
    ["", "   ", "9" * 257, 9_780_306_406_157, nil].each do |value|
      refute ISBN.valid?(value), value.inspect
    end
  end

  def test_format_gives_the_13_digits_and_checks_the_prefix_but_not_the_check_digit
    {
      "978-92-95055-12-4" => "9789295055124",
      "978-0-306-40615-7" => "9780306406157",
      "9780306406158" => "9780306406158"
    }.each { |value, digits| assert_equal digits, ISBN.format(value), value }
    assert_error :invalid_input, "isbn.format", "isbn.R3" do
      ISBN.format("9770306406157")
    end
  end

  def test_parse_gives_the_13_digit_canonical_form_and_checks_the_prefix_but_not_the_check_digit
    assert_equal "9789295055124", ISBN.parse("978 92 95055 12 4")
    assert_equal "9789295055124", ISBN.parse("978-92-95055-12-4")
    assert_error :invalid_input, "isbn.parse", "isbn.R3" do
      ISBN.parse("9770306406157")
    end
  end

  def test_format_and_parse_a_wrong_length_are_isbn_r1
    assert_error :invalid_input, "isbn.format", "isbn.R1" do
      ISBN.format("0306406152")
    end
    assert_error :invalid_input, "isbn.format", "isbn.R1" do
      ISBN.format("")
    end
  end

  def test_format_and_parse_a_character_that_is_not_a_digit_are_isbn_r2
    assert_error :invalid_input, "isbn.parse", "isbn.R2" do
      ISBN.parse("030640615X")
    end
    assert_error :invalid_input, "isbn.format", "isbn.R2" do
      ISBN.format("97803064061X7")
    end
  end

  def test_get_info_gives_the_canonical_form_prefix_and_check_digit
    assert_equal ISBN::IsbnInfo.new(canonical: "9780306406157", prefix: "978", check_digit: "7"),
      ISBN.get_info("9780306406157")
    assert_equal ISBN::IsbnInfo.new(canonical: "9791032305690", prefix: "979", check_digit: "0"),
      ISBN.get_info("9791032305690")
    assert_equal ISBN::IsbnInfo.new(canonical: "9789295055124", prefix: "978", check_digit: "4"),
      ISBN.get_info("978-92-95055-12-4")
  end

  def test_get_info_gives_check_digit_0_when_the_weighted_sum_is_a_multiple_of_10
    assert_equal "0", ISBN.get_info("9780000000040").check_digit
  end

  def test_get_info_a_wrong_prefix_is_isbn_r3
    assert_error :invalid_input, "isbn.getInfo", "isbn.R3" do
      ISBN.get_info("9770306406157")
    end
  end

  def test_get_info_a_wrong_check_digit_is_isbn_r4
    assert_error :invalid_check_digit, "isbn.getInfo", "isbn.R4" do
      ISBN.get_info("9780306406158")
    end
  end

  def test_get_info_a_wrong_shape_is_isbn_r1
    assert_error :invalid_input, "isbn.getInfo", "isbn.R1" do
      ISBN.get_info("")
    end
  end
end
