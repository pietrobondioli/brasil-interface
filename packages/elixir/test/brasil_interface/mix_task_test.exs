defmodule BrasilInterface.MixTaskTest do
  # capture_io(:stdio) swaps the shared standard input, so this module runs alone.
  use ExUnit.Case, async: false

  import ExUnit.CaptureIO

  alias Mix.Tasks.BrasilInterface.Eval

  test "answers each non-blank request line on stdin" do
    input = ~s({"fn":"cpf.isValid","args":["52998224725"]}\n\n{"fn":"cpf.nope"}\n)

    output =
      capture_io(:stdio, input, fn -> Eval.run([]) end)

    assert output ==
             ~s({"returns":true}\n) <> ~s({"crash":"unknown function: cpf.nope"}\n)
  end
end
