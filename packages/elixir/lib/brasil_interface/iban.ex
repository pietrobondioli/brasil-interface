# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Iban do
  @moduledoc """
  The Brazilian IBAN: BR, 25 digits, the account type and the holder, 29 characters (iban.R1 to iban.R7).

  `valid?/1` checks the shape, the check pair and the mod-97 check. `format/1` and `parse/1` check
  the shape only.
  """

  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise

  defmodule Info do
    @moduledoc "The parts of a valid IBAN, as `get_info/1` gives them."
    @enforce_keys [:ispb, :branch, :account, :account_type, :holder]
    defstruct @enforce_keys

    @type t :: %__MODULE__{
            ispb: String.t(),
            branch: String.t(),
            account: String.t(),
            account_type: String.t(),
            holder: String.t()
          }
  end

  @separators " "
  @shape ~r/\ABR[0-9]{25}[0-9A-Z]{2}\z/
  @mask "dddd dddd dddd dddd dddd dddd dddd d"

  @doc "Whether `value` is a Brazilian IBAN with the right check pair and mod-97 check (iban.R1, R3, R4)."
  @spec valid?(term()) :: boolean()
  def valid?(value) do
    case canonical("iban.isValid", value) do
      {:ok, s} -> check_ok?(s)
      {:error, _error} -> false
    end
  end

  @doc "The canonical form in groups of four, separated by a space."
  @spec format(term()) :: {:ok, String.t()} | {:error, Error.t()}
  def format(value) do
    with {:ok, s} <- canonical("iban.format", value), do: {:ok, Digits.mask(@mask, s)}
  end

  @doc "Like `format/1`, raising on error."
  @spec format!(term()) :: String.t()
  def format!(value) do
    value
    |> format()
    |> Error.unwrap!()
  end

  @doc "The 29-character canonical form. No check digits."
  @spec parse(term()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value), do: canonical("iban.parse", value)

  @doc "Like `parse/1`, raising on error."
  @spec parse!(term()) :: String.t()
  def parse!(value) do
    value
    |> parse()
    |> Error.unwrap!()
  end

  @doc "The ISPB, branch, account, account type and holder of a valid IBAN."
  @spec get_info(term()) :: {:ok, Info.t()} | {:error, Error.t()}
  def get_info(value) do
    with {:ok, s} <- canonical("iban.getInfo", value) do
      if check_ok?(s), do: {:ok, info(s)}, else: {:error, check_error(s)}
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
    do: Normalise.canonical(function, value, @separators, @shape, "iban.R1")

  defp info(s) do
    %Info{
      ispb: binary_part(s, 4, 8),
      branch: binary_part(s, 12, 5),
      account: binary_part(s, 17, 10),
      account_type: binary_part(s, 27, 1),
      holder: binary_part(s, 28, 1)
    }
  end

  defp check_error(s) do
    rule = if pair_in_range?(s), do: "iban.R4", else: "iban.R3"
    Error.new(:invalid_check_digit, "iban.getInfo", "iban.getInfo: wrong check digits", rule)
  end

  defp pair_in_range?(s) do
    pair =
      s
      |> binary_part(2, 2)
      |> String.to_integer()

    pair in 2..98
  end

  defp check_ok?(s), do: pair_in_range?(s) and mod97(s) == 1

  # The number mod 97 of the IBAN moved to the end, each letter as A=10 to Z=35 (R4).
  defp mod97(s) do
    rotated = binary_part(s, 4, 25) <> "BR" <> binary_part(s, 2, 2)

    digits =
      for <<c <- rotated>>, into: "" do
        if c in ?A..?Z, do: Integer.to_string(c - 55), else: <<c>>
      end

    digits
    |> String.to_integer()
    |> rem(97)
  end
end
