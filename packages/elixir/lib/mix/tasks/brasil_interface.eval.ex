# Copyright 2023-2026 Pietro Bondioli
defmodule Mix.Tasks.BrasilInterface.Eval do
  @moduledoc """
  Eval program for the shared conformance runner: `mix brasil_interface.eval`.

  Reads conformance requests on stdin and writes one JSON response per line (PROTOCOL.md).
  """

  use Mix.Task

  @shortdoc "Answers conformance requests on stdin"

  @impl Mix.Task
  def run(_args) do
    Mix.Task.run("compile")
    BrasilInterface.Eval.serve()
  end
end
