defmodule BrasilInterface.VinTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Error
  alias BrasilInterface.Vin

  test "valid? takes 17 characters, the alphabet and a model year code, in any case" do
    assert Vin.valid?("5GZCZ43D13S812715")
    assert Vin.valid?("1m8gdm9axkp042788")
    assert Vin.valid?("1M8GDM9A XKP042788")
    refute Vin.valid?("1M8GDM9AXKP04278")
    refute Vin.valid?("1M8GDM9AIKP042788")
    refute Vin.valid?("1M8GDM9AXUP042788")
    refute Vin.valid?("1M8GDM9AXKP042788-")
    refute Vin.valid?(nil)
  end

  test "permissive does not check position 9, and strict checks it" do
    assert Vin.valid?("1M8GDM9A0KP042788")
    assert Vin.valid?("1M8GDM9A0KP042788", mode: :permissive)
    refute Vin.valid?("1M8GDM9A0KP042788", mode: :strict)
    assert Vin.valid?("1M8GDM9AXKP042788", mode: :strict)
    assert Vin.valid?("5GZCZ43D13S812715", mode: :strict)
    refute Vin.valid?("SGZCZ43D13S812715", mode: :strict)
    assert Vin.valid?("SGZCZ43D13S812715")
  end

  test "a bad mode raises invalid_argument" do
    assert %Error{kind: :invalid_argument, field: "mode"} =
             assert_raise(Error, fn -> Vin.valid?("1M8GDM9AXKP042788", mode: :loose) end)

    assert_raise Error, fn -> Vin.valid?("1M8GDM9AXKP042788", nope: 1) end
  end
end
