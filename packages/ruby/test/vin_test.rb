# frozen_string_literal: true

require "test_helper"

class VinTest < Minitest::Test
  VIN = BrasilInterface::Vin

  def test_valid_accepts_a_17_character_vin_in_permissive_mode_by_default
    ["5GZCZ43D13S812715", "SGZCZ43D13S812715", "1M8GDM9A0KP042788", "1m8gdm9axkp042788", "1M8GDM9A XKP042788"].each do |value|
      assert VIN.valid?(value)
    end
  end

  def test_strict_checks_the_position_9_check_digit
    assert VIN.valid?("5GZCZ43D13S812715", mode: :strict)
    assert VIN.valid?("1M8GDM9AXKP042788", mode: :strict)
    ["SGZCZ43D13S812715", "1M8GDM9A0KP042788", "KLATF08Y1VB363636"].each do |value|
      refute VIN.valid?(value, mode: :strict), value
    end
  end

  def test_valid_is_false_for_a_bad_shape_or_a_bad_model_year_code
    ["1M8GDM9AXKP04278", "1M8GDM9AIKP042788", "1M8GDM9AOKP042788", "1M8GDM9AXUP042788", "1M8GDM9AXZP042788",
      "1M8GDM9AX0P042788", "1M8GDM9AXKP04278-", "", "   ", "a" * 257].each do |value|
      refute VIN.valid?(value), value.inspect
    end
  end

  def test_valid_never_raises_on_a_value_that_is_not_text
    [nil, 17, ["1M8GDM9AXKP042788"]].each do |value|
      refute VIN.valid?(value, mode: :strict), value.inspect
    end
  end

  def test_an_unknown_mode_raises_invalid_argument_naming_the_mode
    assert_error(:invalid_argument, "vin.isValid", "C-OPT-2", field: "mode") do
      VIN.valid?("1M8GDM9AXKP042788", mode: :loose)
    end
  end

  def test_the_eval_program_passes_the_mode_option
    assert_equal({returns: false}, BrasilInterface::Eval.respond(
      '{"fn":"vin.isValid","args":["SGZCZ43D13S812715"],"options":{"mode":"strict"}}'
    ))
    assert_equal({returns: true}, BrasilInterface::Eval.respond('{"fn":"vin.isValid","args":["SGZCZ43D13S812715"]}'))
  end
end
