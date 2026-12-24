# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Cnpj do
  @moduledoc """
  CNPJ: company number, numeric or alphanumeric since 07/2026 (cnpj.R1 to cnpj.R14).

  Letters are allowed in positions 1-12 and are upper-cased before the check.
  """

  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise
  alias BrasilInterface.Options

  defmodule Info do
    @moduledoc "Root, branch and check digits of a valid CNPJ (cnpj.R12)."
    @enforce_keys [:root, :branch, :check_digits]
    defstruct [:root, :branch, :check_digits]

    @type t :: %__MODULE__{root: String.t(), branch: String.t(), check_digits: String.t()}
  end

  @separators " ./-"
  @mask "dd.ddd.ddd/dddd-dd"
  @w1 [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
  @w2 [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]

  @typedoc "An option of generate: `formatted: true` returns the masked form."
  @type generate_option :: {:formatted, boolean()}

  @doc "Whether `value` is a valid CNPJ (cnpj.R1 to cnpj.R7). A bad value gives `false`."
  @spec valid?(String.t()) :: boolean()
  def valid?(value) do
    case canonical("cnpj.isValid", value) do
      {:ok, s} -> wrong_digit_rule(s) == nil
      {:error, _error} -> false
    end
  end

  @doc "Return the mask `dd.ddd.ddd/dddd-dd`."
  @spec format(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def format(value) do
    with {:ok, s} <- canonical("cnpj.format", value), do: {:ok, Digits.mask(@mask, s)}
  end

  @doc "Like `format/1`, raising on error."
  @spec format!(String.t()) :: String.t()
  def format!(value) do
    value
    |> format()
    |> Error.unwrap!()
  end

  @doc "Return the 14-character canonical form."
  @spec parse(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value), do: canonical("cnpj.parse", value)

  @doc "Like `parse/1`, raising on error."
  @spec parse!(String.t()) :: String.t()
  def parse!(value) do
    value
    |> parse()
    |> Error.unwrap!()
  end

  @doc "Return the root (positions 1-8), branch (9-12) and check digits (13-14) of a valid CNPJ (cnpj.R12)."
  @spec get_info(String.t()) :: {:ok, Info.t()} | {:error, Error.t()}
  def get_info(value) do
    with {:ok, s} <- canonical("cnpj.getInfo", value),
         :ok <- check_digits("cnpj.getInfo", s) do
      <<root::binary-size(8), branch::binary-size(4), check_digits::binary>> = s
      {:ok, %Info{root: root, branch: branch, check_digits: check_digits}}
    end
  end

  @doc "Like `get_info/1`, raising on error."
  @spec get_info!(String.t()) :: Info.t()
  def get_info!(value) do
    value
    |> get_info()
    |> Error.unwrap!()
  end

  @doc "Return a random valid CNPJ in canonical form, or masked with `formatted: true`. Test data only."
  @spec generate([generate_option()]) :: String.t()
  def generate(opts \\ []) do
    %{formatted: formatted} = Options.take!("cnpj.generate", opts, formatted: {:boolean, false})
    s = build()
    if formatted, do: Digits.mask(@mask, s), else: s
  end

  defp canonical(function, value),
    do:
      Normalise.canonical(function, value, @separators, ~r/\A[0-9A-Z]{12}[0-9]{2}\z/, "cnpj.R1",
        symbol: "cnpj.R2",
        alphabet: "cnpj.R1",
        length: "cnpj.R1",
        chars: "0-9A-Z"
      )

  defp check_digits(function, s) do
    case wrong_digit_rule(s) do
      nil ->
        :ok

      rule ->
        {:error,
         Error.new(:invalid_check_digit, function, "#{function}: check digits do not match", rule)}
    end
  end

  # The rule of the first check digit that is wrong (R5, then R6), or nil when both match.
  defp wrong_digit_rule(s) do
    <<base::binary-size(12), dv1::binary-size(1), dv2::binary-size(1)>> = s

    cond do
      Digits.check_digit(base, @w1) != Digits.digit_value(dv1) -> "cnpj.R5"
      Digits.check_digit(base <> dv1, @w2) != Digits.digit_value(dv2) -> "cnpj.R6"
      true -> nil
    end
  end

  defp build do
    base = Digits.random(12, Digits.alnum_upper())
    dv1 = Digits.check_digit(base, @w1)
    dv2 = Digits.check_digit(base <> Integer.to_string(dv1), @w2)
    base <> Integer.to_string(dv1) <> Integer.to_string(dv2)
  end
end
