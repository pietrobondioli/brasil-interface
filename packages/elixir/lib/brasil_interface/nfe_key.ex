# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.NfeKey do
  @moduledoc """
  NF-e access key: 44 characters, shown in groups of four (nfeKey.R1 to nfeKey.R9).

  `valid?/1` checks the shape and the check digit (nfeKey.R5). `format/1`, `parse/1` and
  `get_info/1` check the shape only, except `get_info/1`, which needs a valid check digit.
  """

  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise

  defmodule Info do
    @moduledoc "The fields of a valid NF-e access key (nfeKey.R6, nfeKey.R7)."
    defstruct [
      :uf,
      :year_month,
      :issuer,
      :model,
      :series,
      :number,
      :emission_type,
      :numeric_code,
      :check_digit
    ]

    @type t :: %__MODULE__{
            uf: String.t(),
            year_month: String.t(),
            issuer: String.t(),
            model: String.t(),
            series: String.t(),
            number: String.t(),
            emission_type: String.t(),
            numeric_code: String.t(),
            check_digit: String.t()
          }
  end

  @separators " "
  @shape ~r/\A[0-9]{6}[A-Z0-9]{12}[0-9]{26}\z/
  @mask "dddd dddd dddd dddd dddd dddd dddd dddd dddd dddd dddd"

  @doc "Whether `value` is an NF-e access key with a valid check digit (nfeKey.R1 to nfeKey.R5). A bad value gives `false`."
  @spec valid?(String.t()) :: boolean()
  def valid?(value) do
    case canonical("nfeKey.isValid", value) do
      {:ok, s} -> check_digit?(s)
      {:error, _error} -> false
    end
  end

  @doc "Return the 44 characters in groups of four, separated by one space. The check digit is not checked."
  @spec format(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def format(value) do
    with {:ok, s} <- canonical("nfeKey.format", value), do: {:ok, Digits.mask(@mask, s)}
  end

  @doc "Like `format/1`, raising on error."
  @spec format!(String.t()) :: String.t()
  def format!(value) do
    value
    |> format()
    |> Error.unwrap!()
  end

  @doc "Return the 44-character canonical form. The check digit is not checked."
  @spec parse(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value), do: canonical("nfeKey.parse", value)

  @doc "Like `parse/1`, raising on error."
  @spec parse!(String.t()) :: String.t()
  def parse!(value) do
    value
    |> parse()
    |> Error.unwrap!()
  end

  @doc "The fields of a valid NF-e access key (nfeKey.R6, nfeKey.R7). A wrong check digit gives `invalid_check_digit`."
  @spec get_info(String.t()) :: {:ok, Info.t()} | {:error, Error.t()}
  def get_info(value) do
    with {:ok, s} <- canonical("nfeKey.getInfo", value),
         :ok <- verify_check_digit("nfeKey.getInfo", s),
         do: {:ok, info(s)}
  end

  @doc "Like `get_info/1`, raising on error."
  @spec get_info!(String.t()) :: Info.t()
  def get_info!(value) do
    value
    |> get_info()
    |> Error.unwrap!()
  end

  defp canonical(function, value),
    do: Normalise.canonical(function, value, @separators, @shape, &rule/1)

  # C-ERR-3: a character that is not a letter or digit is R2. A letter or digit outside the
  # alphabet of its position is R4. A 44-character value in the alphabet but in the wrong layout
  # is R4. Otherwise the length is wrong: R1. Text that is not valid UTF-8, or over 256 code
  # points, is R1 (the shape is nil).
  defp rule(nil), do: "nfeKey.R1"

  defp rule(shape) do
    cond do
      shape =~ ~r/[^\p{L}\p{N}]/u -> "nfeKey.R2"
      shape =~ ~r/[^0-9A-Z]/ -> "nfeKey.R4"
      byte_size(shape) == 44 -> "nfeKey.R4"
      true -> "nfeKey.R1"
    end
  end

  defp check_digit?(s) do
    body = binary_part(s, 0, 43)
    Digits.key_check_digit(body) == Digits.value_at(s, 43)
  end

  defp verify_check_digit(function, s) do
    if check_digit?(s),
      do: :ok,
      else:
        {:error,
         Error.new(
           :invalid_check_digit,
           function,
           "#{function}: check digit does not match",
           "nfeKey.R5"
         )}
  end

  defp info(s) do
    <<uf::binary-size(2), aa::binary-size(2), mm::binary-size(2), issuer::binary-size(14),
      model::binary-size(2), series::binary-size(3), number::binary-size(9),
      emission_type::binary-size(1), numeric_code::binary-size(8),
      check_digit::binary-size(1)>> =
      s

    %Info{
      uf: uf,
      year_month: "20" <> aa <> "-" <> mm,
      issuer: issuer,
      model: model,
      series: series,
      number: number,
      emission_type: emission_type,
      numeric_code: numeric_code,
      check_digit: check_digit
    }
  end
end
