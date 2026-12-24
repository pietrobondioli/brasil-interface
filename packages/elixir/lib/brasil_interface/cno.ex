# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Cno do
  @moduledoc """
  CNO: 12 digits, shown as `XX.XXX.XXXXX/XX` (cno.R1 to cno.R5).

  `valid?/1` checks the shape and the check digit (cno.R3).
  """

  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise

  @separators "./- "
  @shape ~r/\A[0-9]{12}\z/
  @steps symbol: "cno.R2", alphabet: "cno.R2", length: "cno.R1", chars: "0-9"
  @mask "dd.ddd.ddddd/dd"

  @doc "Whether `value` is a CNO with a valid check digit (cno.R1 to cno.R3). A bad value gives `false`."
  @spec valid?(String.t()) :: boolean()
  def valid?(value) do
    case canonical("cno.isValid", value) do
      {:ok, s} -> check_digit?(s)
      {:error, _error} -> false
    end
  end

  @doc "Return the mask `XX.XXX.XXXXX/XX`. The check digit is not checked."
  @spec format(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def format(value) do
    with {:ok, s} <- canonical("cno.format", value), do: {:ok, Digits.mask(@mask, s)}
  end

  @doc "Like `format/1`, raising on error."
  @spec format!(String.t()) :: String.t()
  def format!(value) do
    value
    |> format()
    |> Error.unwrap!()
  end

  @doc "Return the 12 digits without separators. The check digit is not checked."
  @spec parse(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value), do: canonical("cno.parse", value)

  @doc "Like `parse/1`, raising on error."
  @spec parse!(String.t()) :: String.t()
  def parse!(value) do
    value
    |> parse()
    |> Error.unwrap!()
  end

  defp canonical(function, value),
    do: Normalise.canonical(function, value, @separators, @shape, "cno.R1", @steps)

  defp check_digit?(s) do
    body = binary_part(s, 0, 11)
    Digits.cei_digit(body) == Digits.value_at(s, 11)
  end
end
