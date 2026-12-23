# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Apis do
  @moduledoc """
  Network clients for the Brazilian public APIs: BCB SGS, IBGE, BrasilAPI and CEP (ViaCEP, BrasilAPI).
  """

  @spec_version "0.1.0"

  @typedoc "A client option, shared by every network function (C-NET-5)."
  @type option :: {:base_url, String.t()} | {:timeout, number()} | {:user_agent, String.t()}

  @doc "The spec version this package implements (C-VER-1)."
  @spec spec_version() :: String.t()
  def spec_version, do: @spec_version
end
