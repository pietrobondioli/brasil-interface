# frozen_string_literal: true

require "test_helper"

# Enum options are symbols (naming.json, C-NAME-4). A string is not one of the choices, so it is refused like any
# other wrong option: invalid_argument with rule C-OPT-2, naming the option. The JSON boundary (eval) is the one place
# that turns a string into a symbol.
class EnumOptionsTest < Minitest::Test
  def test_a_string_is_refused_for_mode
    assert_error(:invalid_argument, "ie.isValid", "C-OPT-2", field: "mode") do
      BrasilInterface::Ie.valid?("110.042.490.114", "SP", mode: "strict")
    end
    assert_error(:invalid_argument, "vin.isValid", "C-OPT-2", field: "mode") do
      BrasilInterface::Vin.valid?("5GZCZ43D13S812715", mode: "strict")
    end
    assert_error(:invalid_argument, "voterId.isValid", "C-OPT-2", field: "mode") do
      BrasilInterface::VoterId.valid?("102345670388", mode: "strict")
    end
  end

  def test_a_string_is_refused_for_gender_and_fourteen
    assert_error(:invalid_argument, "number.convertToWords", "C-OPT-2", field: "gender") do
      BrasilInterface::Number.convert_to_words("1", gender: "feminine")
    end
    assert_error(:invalid_argument, "number.convertToWords", "C-OPT-2", field: "fourteen") do
      BrasilInterface::Number.convert_to_words("14", fourteen: "catorze")
    end
    assert_error(:invalid_argument, "currency.convertToWords", "C-OPT-2", field: "fourteen") do
      BrasilInterface::Currency.convert_to_words("14,00", fourteen: "catorze")
    end
  end

  def test_a_string_is_refused_for_plate_format
    assert_error(:invalid_argument, "licensePlate.generate", "C-OPT-2", field: "plateFormat") do
      BrasilInterface::LicensePlate.generate(plate_format: "legacy")
    end
  end

  def test_the_symbols_are_the_choices
    assert_equal "catorze", BrasilInterface::Number.convert_to_words("14", fourteen: :catorze)
    assert BrasilInterface::VoterId.valid?("102345670388", mode: :strict)
    assert BrasilInterface::Vin.valid?("5GZCZ43D13S812715", mode: :strict)
  end
end
