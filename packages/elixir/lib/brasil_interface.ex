# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface do
  @moduledoc """
  Brazilian documents, dates, money and payment codes: the rules of the spec, with no network access.
  """

  @spec_version "0.1.0"

  @doc "The spec version this package implements (C-VER-1)."
  @spec spec_version() :: String.t()
  def spec_version, do: @spec_version
end
