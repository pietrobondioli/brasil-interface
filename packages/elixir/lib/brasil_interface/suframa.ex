# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Suframa do
  @moduledoc """
  SUFRAMA registration: 8 or 9 digits, the 9th a check digit (suframa.R1 to R5).

  `valid?/1` checks the `00` prefix and the check digit. `format/1` and `parse/1` check the shape
  and the `00` prefix, not the check digit. `generate/0` returns test data only.
  """

  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise

  @shape ~r/\A[0-9]{8,9}\z/
  @weights [9, 8, 7, 6, 5, 4, 3, 2]

  @doc "Whether `value` is a SUFRAMA registration (suframa.R1 to R5). A bad value gives `false`."
  @spec valid?(term()) :: boolean()
  def valid?(value) do
    case canonical("suframa.isValid", value) do
      {:ok, s} -> valid_form?(nine(s))
      {:error, _error} -> false
    end
  end

  @doc "Return the 9-digit form (suframa.R3). The prefix and the check digit are not checked."
  @spec format(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def format(value) do
    shaped("suframa.format", value)
  end

  @doc "Like `format/1`, raising on error."
  @spec format!(String.t()) :: String.t()
  def format!(value) do
    value
    |> format()
    |> Error.unwrap!()
  end

  @doc "The same result as `format/1`: the sources give no mask."
  @spec parse(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value) do
    shaped("suframa.parse", value)
  end

  @doc "Like `parse/1`, raising on error."
  @spec parse!(String.t()) :: String.t()
  def parse!(value) do
    value
    |> parse()
    |> Error.unwrap!()
  end

  @doc "A random value that passes `valid?/1`. Test data only."
  @spec generate() :: String.t()
  def generate do
    head =
      1..99
      |> Enum.random()
      |> Integer.to_string()
      |> String.pad_leading(2, "0")

    body = head <> Digits.random(6, Digits.digits())
    check = check_digit(body)
    body <> Integer.to_string(check)
  end

  # The 9-digit form; a 00 prefix is invalid_input naming suframa.R4 (C-SIG-2).
  defp shaped(function, value) do
    with {:ok, s} <- canonical(function, value) do
      n = nine(s)

      if String.starts_with?(n, "00"),
        do:
          {:error,
           Error.new(:invalid_input, function, "#{function}: value starts with 00", "suframa.R4")},
        else: {:ok, n}
    end
  end

  defp canonical(function, value),
    do: Normalise.canonical(function, value, "", @shape, &rule/1)

  # C-ERR-3: a character that is neither a letter nor a number is R2. Not text, or over 256 code
  # points, a letter, a non-ASCII digit or a wrong length is R1.
  defp rule(shape) when is_binary(shape) do
    if shape =~ ~r/[^\p{L}\p{N}]/u, do: "suframa.R2", else: "suframa.R1"
  end

  defp rule(nil), do: "suframa.R1"

  defp nine(s) when byte_size(s) == 8, do: "0" <> s
  defp nine(s), do: s

  defp valid_form?(v) do
    not String.starts_with?(v, "00") and
      Digits.value_at(v, 8) == check_digit(binary_part(v, 0, 8))
  end

  defp check_digit(body), do: Digits.check_digit(body, @weights)
end
