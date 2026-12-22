# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Normalise do
  @moduledoc false
  # Input normalisation shared by every domain (C-NORM-2 to C-NORM-8).
  #
  # Order: length cap in code points on the raw input, trim the Unicode White_Space set, drop the
  # domain's separators, upper-case ASCII a-z, then match the pattern. Only ASCII is folded, and
  # the digit-only domains reject any letter after the fold too, so the fold is shared.

  alias BrasilInterface.Error

  @max_code_points 256
  # C-NORM-2, listed on purpose: String.trim/1 also strips U+FEFF.
  @white_space ~S(\t-\r \x{85}\x{A0}\x{1680}\x{2000}-\x{200A}\x{2028}\x{2029}\x{202F}\x{205F}\x{3000})

  # Text that is not valid UTF-8 is not text: it comes back unchanged, and every caller then fails
  # its shape or UF check. (A /u regex would raise on it, which C-ERR-6 forbids.)
  # The lookbehind starts a trailing run at its first space only. Without it a long run inside the
  # text takes quadratic time.
  @doc "Trim the C-NORM-2 spaces at both ends."
  @spec trim(String.t()) :: String.t()
  def trim(s) do
    if String.valid?(s),
      do:
        Regex.replace(~r/\A[#{@white_space}]+|(?<![#{@white_space}])[#{@white_space}]+\z/u, s, ""),
      else: s
  end

  @doc "Trim, then each run of spaces becomes one U+0020."
  @spec collapse(String.t()) :: String.t()
  def collapse(s), do: Regex.replace(~r/[#{@white_space}]+/u, trim(s), " ")

  @doc "The trimmed text, or nil when it is not text or is over 256 code points (C-NORM-1, C-NORM-8)."
  @spec bounded(term()) :: String.t() | nil
  def bounded(value) when is_binary(value) do
    if String.valid?(value) and length(String.to_charlist(value)) <= @max_code_points,
      do: trim(value),
      else: nil
  end

  def bounded(_value), do: nil

  @doc """
  Return `{:ok, canonical}` or `{:error, %Error{kind: :invalid_input}}` for `value`.

  `separators` is a string of ASCII characters to drop, `pattern` must match the whole result,
  and `rule` is the domain's shape rule (`"cpf.R1"`), given on a wrong shape.
  """
  @spec canonical(String.t(), term(), String.t(), Regex.t(), String.t()) ::
          {:ok, String.t()} | {:error, Error.t()}
  def canonical(function, value, separators, pattern, rule) do
    dropped = String.to_charlist(separators)

    with text when is_binary(text) <- bounded(value),
         shape =
           text
           |> String.to_charlist()
           |> Enum.reject(&(&1 in dropped))
           |> Enum.map(&ascii_upper/1)
           |> List.to_string(),
         true <- Regex.match?(pattern, shape) do
      {:ok, shape}
    else
      _other ->
        {:error,
         Error.new(:invalid_input, function, "#{function}: value has the wrong shape", rule)}
    end
  end

  defp ascii_upper(c) when c in ?a..?z, do: c - 32
  defp ascii_upper(c), do: c
end
