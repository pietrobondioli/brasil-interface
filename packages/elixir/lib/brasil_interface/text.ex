# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Text do
  @moduledoc """
  Text helpers (text.R1 to R5, DEC-271). A value is kept as it came in: no trim, no alphabet check.
  `capitalize/1` upper-cases the first letter, and `remove_accents/1` folds the accents of Portuguese
  letters, both by the case table of C-NORM-10 and nothing else.
  """

  alias BrasilInterface.Error

  # C-NORM-10: the letters of the table, and their upper-case pairs.
  @lower String.codepoints("abcdefghijklmnopqrstuvwxyzáàâãäçéêíóôõúü")
  @upper String.codepoints("ABCDEFGHIJKLMNOPQRSTUVWXYZÁÀÂÃÄÇÉÊÍÓÔÕÚÜ")
  @upper_of @lower
            |> Enum.zip(@upper)
            |> Map.new()
  # C-NORM-10: each accented letter folds to its base letter, in the same case.
  @accented String.codepoints("áàâãäçéêíóôõúüÁÀÂÃÄÇÉÊÍÓÔÕÚÜ")
  @base String.codepoints("aaaaaceeiooouuAAAAACEEIOOOUU")
  @base_of @accented
           |> Enum.zip(@base)
           |> Map.new()
  # C-NORM-8, counted in code points as given (DEC-271).
  @max_code_points 256

  @doc "The first letter in upper case, the rest unchanged (text.R1, R2, R4)."
  @spec capitalize(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def capitalize(value) do
    with {:ok, text} <- checked("text.capitalize", value) do
      case String.codepoints(text) do
        [] -> {:ok, ""}
        [first | rest] -> {:ok, Map.get(@upper_of, first, first) <> Enum.join(rest)}
      end
    end
  end

  @doc "The value with the accents of Portuguese letters folded to their base letter (text.R3, R4)."
  @spec remove_accents(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def remove_accents(value) do
    with {:ok, text} <- checked("text.removeAccents", value) do
      chars = String.codepoints(text)
      {:ok, Enum.map_join(chars, &Map.get(@base_of, &1, &1))}
    end
  end

  # text.R5: text of at most 256 code points. Anything else is invalid_input.
  defp checked(function, value) do
    cond do
      not is_binary(value) or not String.valid?(value) ->
        {:error, Error.new(:invalid_input, function, "#{function}: value is not text", "text.R5")}

      length(String.codepoints(value)) > @max_code_points ->
        message = "#{function}: value is over 256 code points"
        {:error, Error.new(:invalid_input, function, message, "text.R5")}

      true ->
        {:ok, value}
    end
  end
end
