# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Normalise do
  @moduledoc false
  # Input normalisation shared by every domain (C-NORM-2 to C-NORM-8).
  #
  # Order: length cap in code points, trim the Unicode White_Space set, drop the domain's
  # separators, upper-case ASCII a-z, then match the pattern. Only ASCII is folded, and the
  # digit-only domains reject any letter after the fold too, so the fold is shared.

  alias BrasilInterface.Error

  @max_code_points 256
  @white_space [0x20, 0x85, 0xA0, 0x1680, 0x2028, 0x2029, 0x202F, 0x205F, 0x3000]

  @doc """
  Return `{:ok, canonical}` or `{:error, %Error{kind: :invalid_input}}` for `value`.

  `separators` is a string of ASCII characters to drop, `pattern` must match the whole result.
  """
  @spec canonical(String.t(), term(), String.t(), Regex.t()) ::
          {:ok, String.t()} | {:error, Error.t()}
  def canonical(function, value, separators, pattern) do
    case shape(value, separators, pattern) do
      {:ok, canonical} ->
        {:ok, canonical}

      :error ->
        {:error, Error.new(:invalid_input, function, "#{function}: value has the wrong shape")}
    end
  end

  defp shape(value, separators, pattern) when is_binary(value) do
    if String.valid?(value) do
      code_points = String.to_charlist(value)

      if length(code_points) <= @max_code_points,
        do: match(code_points, separators, pattern),
        else: :error
    else
      :error
    end
  end

  defp shape(_value, _separators, _pattern), do: :error

  defp match(code_points, separators, pattern) do
    dropped = String.to_charlist(separators)

    canonical =
      code_points
      |> trim()
      |> Enum.reject(&(&1 in dropped))
      |> Enum.map(&ascii_upper/1)
      |> List.to_string()

    if Regex.match?(pattern, canonical), do: {:ok, canonical}, else: :error
  end

  defp trim(code_points) do
    code_points
    |> Enum.drop_while(&white_space?/1)
    |> Enum.reverse()
    |> Enum.drop_while(&white_space?/1)
    |> Enum.reverse()
  end

  defp white_space?(c), do: c in 0x09..0x0D or c in 0x2000..0x200A or c in @white_space

  defp ascii_upper(c) when c in ?a..?z, do: c - 32
  defp ascii_upper(c), do: c
end
