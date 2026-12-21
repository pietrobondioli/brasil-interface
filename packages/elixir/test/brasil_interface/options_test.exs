defmodule BrasilInterface.OptionsTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Error
  alias BrasilInterface.Options

  @schema [obfuscate: {:boolean, false}, mode: {[:permissive, :strict], :permissive}]

  test "fills defaults and keeps given values" do
    assert Options.take("f", [], @schema) == {:ok, %{obfuscate: false, mode: :permissive}}

    assert Options.take("f", [mode: :strict], @schema) ==
             {:ok, %{obfuscate: false, mode: :strict}}

    assert Options.take!("f", [], @schema) == %{obfuscate: false, mode: :permissive}
  end

  test "unknown keys, string keys and wrong values are invalid_argument" do
    for opts <- [[nope: 1], %{mode: :strict}, [mode: "strict"], [obfuscate: 1], [:flag]] do
      assert {:error, %Error{kind: :invalid_argument, function: "f"}} =
               Options.take("f", opts, @schema)
    end

    assert_raise Error, fn -> Options.take!("f", [nope: 1], @schema) end
  end
end
