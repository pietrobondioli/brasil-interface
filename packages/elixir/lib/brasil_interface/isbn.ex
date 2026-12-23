# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Isbn do
  @moduledoc """
  The ISBN-13: 13 digits, with the GS1 prefix 978 or 979 and a check digit (isbn.R1 to isbn.R5).
  ISBN-10 is not accepted (DEC-115).

  `valid?/1` checks the shape, the prefix and the check digit. `format/1` and `parse/1` check the
  shape and the prefix, not the check digit (C-SIG-2).
  """

  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise

  defmodule Info do
    @moduledoc "The parts of a valid ISBN-13, as `get_info/1` gives them."
    @enforce_keys [:canonical, :prefix, :check_digit]
    defstruct @enforce_keys

    @type t :: %__MODULE__{canonical: String.t(), prefix: String.t(), check_digit: String.t()}
  end

  @separators "- "
  @shape ~r/\A[0-9]{13}\z/
  @weights [1, 3, 1, 3, 1, 3, 1, 3, 1, 3, 1, 3]

  @doc "Whether `value` is an ISBN-13 with prefix 978 or 979 and the right check digit (isbn.R1 to R5). A bad value gives `false`."
  @spec valid?(term()) :: boolean()
  def valid?(value) do
    case canonical("isbn.isValid", value) do
      {:ok, s} -> prefix_ok?(s) and check_ok?(s)
      {:error, _error} -> false
    end
  end

  @doc "The 13 digits, with no hyphens (isbn.R6). Checks the prefix (isbn.R3), not the check digit."
  @spec format(term()) :: {:ok, String.t()} | {:error, Error.t()}
  def format(value), do: checked("isbn.format", value)

  @doc "Like `format/1`, raising on error."
  @spec format!(term()) :: String.t()
  def format!(value) do
    value
    |> format()
    |> Error.unwrap!()
  end

  @doc "The 13-digit canonical form (isbn.R7). Checks the prefix (isbn.R3), not the check digit."
  @spec parse(term()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value), do: checked("isbn.parse", value)

  @doc "Like `parse/1`, raising on error."
  @spec parse!(term()) :: String.t()
  def parse!(value) do
    value
    |> parse()
    |> Error.unwrap!()
  end

  @doc "The canonical form, prefix and check digit of an ISBN-13. The prefix is checked first (isbn.R3), then the check digit (isbn.R4)."
  @spec get_info(term()) :: {:ok, Info.t()} | {:error, Error.t()}
  def get_info(value) do
    with {:ok, s} <- canonical("isbn.getInfo", value) do
      cond do
        not prefix_ok?(s) ->
          {:error,
           Error.new(
             :invalid_input,
             "isbn.getInfo",
             "isbn.getInfo: prefix is not 978 or 979",
             "isbn.R3"
           )}

        not check_ok?(s) ->
          {:error,
           Error.new(
             :invalid_check_digit,
             "isbn.getInfo",
             "isbn.getInfo: wrong check digit",
             "isbn.R4"
           )}

        true ->
          {:ok,
           %Info{
             canonical: s,
             prefix: binary_part(s, 0, 3),
             check_digit: binary_part(s, 12, 1)
           }}
      end
    end
  end

  @doc "Like `get_info/1`, raising on error."
  @spec get_info!(term()) :: Info.t()
  def get_info!(value) do
    value
    |> get_info()
    |> Error.unwrap!()
  end

  defp canonical(function, value),
    do: Normalise.canonical(function, value, @separators, @shape, &rule/1)

  defp checked(function, value) do
    with {:ok, s} <- canonical(function, value) do
      if prefix_ok?(s),
        do: {:ok, s},
        else:
          {:error,
           Error.new(:invalid_input, function, "#{function}: prefix is not 978 or 979", "isbn.R3")}
    end
  end

  # C-ERR-3: the rule that failed. Not text, or over 256 code points, is R1. A character that is
  # not an ASCII digit is R2. Otherwise the length is wrong: R1.
  defp rule(nil), do: "isbn.R1"

  defp rule(shape) do
    if shape =~ ~r/[^0-9]/, do: "isbn.R2", else: "isbn.R1"
  end

  defp prefix_ok?(s), do: binary_part(s, 0, 3) in ["978", "979"]

  # The first 12 digits weighted 1 and 3 alternately from the left, then (10 - S mod 10) mod 10 (R4).
  defp check_ok?(s) do
    total =
      s
      |> binary_part(0, 12)
      |> Digits.weighted_sum(@weights)

    last =
      s
      |> binary_part(12, 1)
      |> Digits.digit_value()

    rem(10 - rem(total, 10), 10) == last
  end
end
