# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Csosn do
  @moduledoc """
  CSOSN: the 3-digit tax situation code of the Simples Nacional, one of the 10 codes of Annex III-A
  (csosn.R1 to csosn.R5).

  Spaces are removed anywhere (csosn.R2, C-NORM-3). The CRT is not checked (csosn.R4, a use rule).
  """

  alias BrasilInterface.Normalise

  @shape ~r/\A(?:101|102|103|201|202|203|300|400|500|900)\z/

  @doc "Whether `value` is one of the 10 CSOSN codes of Annex III-A (csosn.R5). A bad value gives `false`."
  @spec valid?(String.t()) :: boolean()
  def valid?(value) do
    case Normalise.canonical("csosn.isValid", value, " ", @shape, "csosn.R3") do
      {:ok, _s} -> true
      {:error, _error} -> false
    end
  end
end
