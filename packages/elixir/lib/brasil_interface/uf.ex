# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Uf do
  @moduledoc false
  # The 27 UF codes (C-NORM-9): two ASCII letters, trimmed, any case.

  alias BrasilInterface.Error
  alias BrasilInterface.Normalise

  @ufs ~w(AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO)

  @doc "The canonical UF of `value`, or invalid_argument naming `function`."
  @spec of(String.t(), term()) :: {:ok, String.t()} | {:error, Error.t()}
  def of(function, value) do
    code = if is_binary(value), do: Normalise.trim(value), else: ""
    uf = String.upcase(code)

    if Regex.match?(~r/\A[A-Za-z]{2}\z/, code) and uf in @ufs,
      do: {:ok, uf},
      else:
        {:error,
         Error.bad_argument(
           function,
           "uf",
           "C-NORM-9",
           "#{function}: uf is not one of the 27 codes"
         )}
  end
end
