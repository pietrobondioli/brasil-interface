defmodule BrasilInterface.Apis.MixTaskTest do
  # capture_io(:stdio) swaps the shared standard input, so this module runs alone.
  use ExUnit.Case, async: false

  import ExUnit.CaptureIO

  alias Mix.Tasks.BrasilInterface.Eval

  test "answers each non-blank request line on stdin" do
    input = ~s({"fn":"ibge.nope"}\n\n{"fn":"ibge.listStates","options":{"nope":1}}\n)

    output = capture_io(:stdio, input, fn -> Eval.run([]) end)

    assert output =~ ~s({"crash":"unknown function: ibge.nope"}\n)
    assert output =~ ~s("invalid_argument")
  end
end
