# Copyright 2023-2026 Pietro Bondioli
defmodule Mix.Tasks.BrasilInterface.Eval do
  @shortdoc "Answers conformance requests on stdin"

  @moduledoc """
  Eval program for the shared conformance runner: `mix brasil_interface.eval`.

  Reads conformance requests on stdin and writes one JSON response per line (PROTOCOL.md).
  """

  use Mix.Task

  alias BrasilInterface.Apis.Eval

  @impl Mix.Task
  @spec run([String.t()]) :: :ok
  def run(_args) do
    _compiled = Mix.Task.run("compile")
    Eval.serve()
  end
end
