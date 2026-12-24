# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.LegalProcess do
  @moduledoc """
  CNJ unified process number, `NNNNNNN-DD.AAAA.J.TR.OOOO` (legalProcess.R1 to legalProcess.R9).

  The check digits DD are ISO 7064 MOD 97-10 over the 20 digits (legalProcess.R4). `valid?/1`
  checks the digits only, not the segment table (legalProcess.R6).
  """

  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise
  alias BrasilInterface.Options

  defmodule Info do
    @moduledoc "The parts of a valid number (legalProcess.R11). Every field is text, leading zeros kept."
    @enforce_keys [:sequence, :check_digits, :year, :branch, :court, :unit]
    defstruct [:sequence, :check_digits, :year, :branch, :court, :unit]

    @type t :: %__MODULE__{
            sequence: String.t(),
            check_digits: String.t(),
            year: String.t(),
            branch: String.t(),
            court: String.t(),
            unit: String.t()
          }
  end

  @separators "-. "
  @shape ~r/\A[0-9]{20}\z/
  @mask "ddddddd-dd.dddd.d.dd.dddd"

  @typedoc "An option of generate: `formatted: true` returns the masked form."
  @type generate_option :: {:formatted, boolean()}

  @doc "Whether `value` has a valid shape and correct check digits (legalProcess.R1 to R5). A bad value is `false`."
  @spec valid?(String.t()) :: boolean()
  def valid?(value) do
    case canonical("legalProcess.isValid", value) do
      {:ok, s} -> check_digits?(s)
      {:error, _error} -> false
    end
  end

  @doc "Return the 20 digits, no separators. Checks the shape only, not the check digits."
  @spec parse(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value), do: canonical("legalProcess.parse", value)

  @doc "Like `parse/1`, raising on error."
  @spec parse!(String.t()) :: String.t()
  def parse!(value) do
    value
    |> parse()
    |> Error.unwrap!()
  end

  @doc "Split a valid number into its parts (legalProcess.R11). A wrong shape is invalid_input; a failed mod 97 check is invalid_check_digit (R4)."
  @spec get_info(String.t()) :: {:ok, Info.t()} | {:error, Error.t()}
  def get_info(value) do
    with {:ok, s} <- canonical("legalProcess.getInfo", value),
         :ok <- check_digits("legalProcess.getInfo", s) do
      <<sequence::binary-size(7), check_digits::binary-size(2), year::binary-size(4),
        branch::binary-size(1), court::binary-size(2), unit::binary-size(4)>> = s

      {:ok,
       %Info{
         sequence: sequence,
         check_digits: check_digits,
         year: year,
         branch: branch,
         court: court,
         unit: unit
       }}
    end
  end

  @doc "Like `get_info/1`, raising on error."
  @spec get_info!(String.t()) :: Info.t()
  def get_info!(value) do
    value
    |> get_info()
    |> Error.unwrap!()
  end

  @doc "Return the mask `NNNNNNN-DD.AAAA.J.TR.OOOO`. Checks the shape only, not the check digits."
  @spec format(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def format(value) do
    with {:ok, s} <- canonical("legalProcess.format", value), do: {:ok, Digits.mask(@mask, s)}
  end

  @doc "Like `format/1`, raising on error."
  @spec format!(String.t()) :: String.t()
  def format!(value) do
    value
    |> format()
    |> Error.unwrap!()
  end

  @doc "Return a random number with correct check digits, masked with `formatted: true`. Test data only."
  @spec generate([generate_option()]) :: String.t()
  def generate(opts \\ []) do
    %{formatted: formatted} =
      Options.take!("legalProcess.generate", opts, formatted: {:boolean, false})

    s = build()
    if formatted, do: Digits.mask(@mask, s), else: s
  end

  defp canonical(function, value),
    do:
      Normalise.canonical(function, value, @separators, @shape, "legalProcess.R1",
        symbol: "legalProcess.R2",
        alphabet: "legalProcess.R1",
        length: "legalProcess.R1",
        chars: "0-9"
      )

  defp check_digits(function, s) do
    if check_digits?(s),
      do: :ok,
      else:
        {:error,
         Error.new(
           :invalid_check_digit,
           function,
           "#{function}: check digits do not match",
           "legalProcess.R4"
         )}
  end

  # legalProcess.R4: NNNNNNN AAAA J TR OOOO DD as one number, mod 97 equals 1.
  defp check_digits?(<<head::binary-size(7), dd::binary-size(2), tail::binary-size(11)>>),
    do: rem(String.to_integer(head <> tail <> dd), 97) == 1

  # legalProcess.R3: DD = 98 - (the 18 base digits followed by 00) mod 97.
  defp build do
    base = Digits.random(18, Digits.digits())
    dd = 98 - rem(String.to_integer(base <> "00"), 97)
    <<head::binary-size(7), tail::binary>> = base

    padded =
      dd
      |> Integer.to_string()
      |> String.pad_leading(2, "0")

    head <> padded <> tail
  end
end
