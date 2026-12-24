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

  # The accented letters that fold, by base letter (C-NORM-10).
  @accents %{
    "a" => "áàâãäÁÀÂÃÄ",
    "c" => "çÇ",
    "e" => "éêÉÊ",
    "i" => "íÍ",
    "o" => "óôõÓÔÕ",
    "u" => "úüÚÜ"
  }
  @base for {base, letters} <- @accents,
            <<c::utf8 <- letters>>,
            into: %{},
            do: {<<c::utf8>>, base}

  @doc "The form two names are compared in: one space between words, no accents, ASCII lower case (C-NORM-10)."
  @spec fold(String.t()) :: String.t()
  def fold(name) do
    name
    |> collapse()
    |> String.replace(~r/[A-Z]/, &String.downcase/1)
    |> String.to_charlist()
    |> Enum.map_join(&Map.get(@base, <<&1::utf8>>, <<&1::utf8>>))
  end

  @doc "The trimmed text, or nil when it is not text or is over 256 code points (C-NORM-1, C-NORM-8)."
  @spec bounded(term()) :: String.t() | nil
  def bounded(value) when is_binary(value) do
    if String.valid?(value) and length(String.to_charlist(value)) <= @max_code_points,
      do: trim(value),
      else: nil
  end

  def bounded(_value), do: nil

  @doc "The trimmed text with no cap, or nil when it is not text. For region and UF, which are not identifiers (C-NORM-8)."
  @spec trimmed(term()) :: String.t() | nil
  def trimmed(value) when is_binary(value), do: trim(value)
  def trimmed(_value), do: nil

  @doc """
  Return `{:ok, canonical}` or `{:error, %Error{kind: :invalid_input}}` for `value`.

  `separators` is a string of ASCII characters to drop, and `pattern` must match the whole result.
  `rule` is the domain's shape rule (`"cpf.R1"`) given on a wrong shape, or a function that takes
  the shape (nil when the value is not text) and returns the id of the rule that failed (C-ERR-3).

  `steps` is optional: `symbol`, `alphabet` and `length` are the rule ids of the three steps a
  wrong shape can break, checked in that order; `chars` is the ASCII class ("0-9") of allowed
  characters; `size` is the canonical length, if the domain has one. Without `steps`, every wrong
  shape gives `rule`.
  """
  @spec canonical(
          String.t(),
          term(),
          String.t(),
          Regex.t(),
          String.t() | (String.t() | nil -> String.t()),
          keyword() | nil
        ) ::
          {:ok, String.t()} | {:error, Error.t()}
  def canonical(function, value, separators, pattern, rule, steps \\ nil) do
    shape = shape_of(value, separators)

    if shape && Regex.match?(pattern, shape) do
      {:ok, shape}
    else
      {:error,
       Error.new(
         :invalid_input,
         function,
         "#{function}: value has the wrong shape",
         broken_rule(shape, rule, steps)
       )}
    end
  end

  # The first step of `steps` that `shape` breaks, else the domain rule (Python `_broken_rule`).
  defp broken_rule(shape, rule, nil), do: rule_of(rule, shape)
  defp broken_rule(nil, _rule, steps), do: steps[:length]

  defp broken_rule(shape, rule, steps) do
    cond do
      shape =~ ~r/[^0-9A-Za-z]/ -> steps[:symbol]
      not Regex.match?(~r/\A[#{steps[:chars]}]*\z/, shape) -> steps[:alphabet]
      String.length(shape) == steps[:size] -> rule_of(rule, shape)
      true -> steps[:length]
    end
  end

  defp rule_of(rule, shape) when is_function(rule), do: rule.(shape)
  defp rule_of(rule, _shape), do: rule

  # The bounded text without the separators, ASCII a-z upper-cased; nil when the value is not text.
  defp shape_of(value, separators) do
    case bounded(value) do
      nil ->
        nil

      text ->
        dropped = String.to_charlist(separators)

        text
        |> String.to_charlist()
        |> Enum.reject(&(&1 in dropped))
        |> Enum.map(&ascii_upper/1)
        |> List.to_string()
    end
  end

  defp ascii_upper(c) when c in ?a..?z, do: c - 32
  defp ascii_upper(c), do: c
end
