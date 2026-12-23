# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Gtin do
  @moduledoc """
  The GTIN: 8, 12, 13 or 14 digits, with the GS1 check digit (gtin.R1 to gtin.R5).

  `valid?/1` checks the length and the check digit. `get_info/1` also gives the type, by length.
  The GS1 prefix table is not checked.
  """

  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise

  defmodule Info do
    @moduledoc "The parts of a valid GTIN, as `get_info/1` gives them."
    @enforce_keys [:type, :value, :check_digit]
    defstruct @enforce_keys

    @type t :: %__MODULE__{type: String.t(), value: String.t(), check_digit: String.t()}
  end

  @separators " "
  @shape ~r/\A(?:[0-9]{8}|[0-9]{12,14})\z/

  @doc "Whether `value` is a GTIN of 8, 12, 13 or 14 digits with the right check digit (gtin.R1 to R4). A bad value gives `false`."
  @spec valid?(term()) :: boolean()
  def valid?(value) do
    case canonical("gtin.isValid", value) do
      {:ok, s} -> check_ok?(s)
      {:error, _error} -> false
    end
  end

  @doc "The type, the canonical digits and the check digit of a valid GTIN (gtin.R5)."
  @spec get_info(term()) :: {:ok, Info.t()} | {:error, Error.t()}
  def get_info(value) do
    with {:ok, s} <- canonical("gtin.getInfo", value) do
      if check_ok?(s),
        do: {:ok, info(s)},
        else:
          {:error,
           Error.new(
             :invalid_check_digit,
             "gtin.getInfo",
             "gtin.getInfo: wrong check digit",
             "gtin.R3"
           )}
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
    do: Normalise.canonical(function, value, @separators, @shape, "gtin.R1")

  defp info(s) do
    {_data, last} = split(s)
    %Info{type: "GTIN-#{byte_size(s)}", value: s, check_digit: last}
  end

  defp split(s) do
    n = byte_size(s) - 1
    {binary_part(s, 0, n), binary_part(s, n, 1)}
  end

  defp check_ok?(s) do
    {data, last} = split(s)
    check_digit(data) == Digits.digit_value(last)
  end

  # Weights 3 and 1 from the right, so the digit next to the check digit has weight 3 (R2).
  # The check digit is (10 - S mod 10) mod 10, so a sum that is a multiple of 10 gives 0 (R3).
  defp check_digit(data) do
    weights =
      [3, 1]
      |> Stream.cycle()
      |> Enum.take(byte_size(data))
      |> Enum.reverse()

    total = Digits.weighted_sum(data, weights)
    rem(10 - rem(total, 10), 10)
  end
end
