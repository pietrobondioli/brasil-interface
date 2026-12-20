defmodule BrasilInterface.OptionsTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.{Error, Options}

  @schema [obfuscate: {:boolean, false}, mode: {[:permissive, :strict], :permissive}]

  test "fills defaults and keeps given values" do
    assert Options.take("f", [], @schema) == {:ok, %{obfuscate: false, mode: :permissive}}

    assert Options.take("f", [mode: :strict], @schema) ==
             {:ok, %{obfuscate: false, mode: :strict}}
  end

  test "unknown keys, string keys and wrong values are invalid_argument" do
    for opts <- [[nope: 1], %{mode: :strict}, [mode: "strict"], [obfuscate: 1]] do
      assert {:error, %Error{kind: :invalid_argument, function: "f"}} =
               Options.take("f", opts, @schema)
    end
  end
end
