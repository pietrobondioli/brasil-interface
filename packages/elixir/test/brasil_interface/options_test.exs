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

  test "the field is the unknown key, or the option with a wrong value, in spec names" do
    schema = [as_of: {:any, nil}, obfuscate: {:boolean, false}]

    assert {:error, %Error{field: "nope"}} = Options.take("f", [nope: 1], schema)
    assert {:error, %Error{field: "obfuscate"}} = Options.take("f", [obfuscate: 1], schema)

    assert {:error, %Error{rule: "C-OPT-1", message: "f: " <> _rest}} =
             Options.take("f", [nope: 1], schema)

    assert {:error, %Error{rule: "C-OPT-2"}} = Options.take("f", [obfuscate: 1], schema)
  end

  test "anything that is not a keyword list is invalid_argument naming options, and does not crash" do
    for opts <- [
          "x",
          1,
          %{},
          %{obfuscate: true},
          [1],
          [{"obfuscate", true}],
          [{:obfuscate, true} | :x]
        ] do
      assert {:error, %Error{kind: :invalid_argument, field: "options"}} =
               Options.take("f", opts, @schema)
    end
  end

  test "nil is not given: the default answers (DEC-334)" do
    schema = [as_of: {:any, nil}, mode: {[:permissive, :strict], :permissive}]

    assert Options.take("f", [as_of: nil], schema) == {:ok, %{as_of: nil, mode: :permissive}}
    assert Options.take("f", [mode: nil], schema) == {:ok, %{as_of: nil, mode: :permissive}}
    assert {:error, %Error{field: "nope"}} = Options.take("f", [nope: nil], @schema)
  end
end
