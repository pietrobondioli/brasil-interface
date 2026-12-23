# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.LicensePlate do
  @moduledoc """
  Vehicle plate: Mercosul `LLLNLNN` or the old `LLLNNNN` (licensePlate.R1 to licensePlate.R13).

  A plate has no check digit (licensePlate.R7), so `valid?/1` is a shape check.
  `convert_to_mercosul/1` turns the fifth position of an old plate into a letter (licensePlate.R10).
  """

  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise
  alias BrasilInterface.Options

  defmodule Format do
    @moduledoc "Format of a valid plate, `mercosul` or `legacy` (licensePlate.R9)."
    @enforce_keys [:format]
    defstruct [:format]

    @type t :: %__MODULE__{format: String.t()}
  end

  @separators "- "
  @letters "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

  @typedoc """
  An option of generate: `formatted: true` returns the masked form, and `plate_format` is
  `:mercosul` (default) or `:legacy` (licensePlate.R13).
  """
  @type generate_option :: {:formatted, boolean()} | {:plate_format, :mercosul | :legacy}

  @doc "Whether `value` is a plate, Mercosul or old (licensePlate.R1 to licensePlate.R6). A bad value gives `false`."
  @spec valid?(String.t()) :: boolean()
  def valid?(value), do: match?({:ok, _s}, canonical("licensePlate.isValid", value))

  @doc "Return the mask: `AAA1A11` for Mercosul, `AAA-1111` for the old form (licensePlate.R8)."
  @spec format(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def format(value) do
    with {:ok, s} <- canonical("licensePlate.format", value), do: {:ok, display(s)}
  end

  @doc "Like `format/1`, raising on error."
  @spec format!(String.t()) :: String.t()
  def format!(value) do
    value
    |> format()
    |> Error.unwrap!()
  end

  @doc "Return the canonical 7-character form of a plate valid under licensePlate.R6, with no mask (licensePlate.R14)."
  @spec parse(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value), do: canonical("licensePlate.parse", value)

  @doc "Return the format of a valid plate, `mercosul` or `legacy` (licensePlate.R9)."
  @spec get_format(String.t()) :: {:ok, Format.t()} | {:error, Error.t()}
  def get_format(value) do
    with {:ok, s} <- canonical("licensePlate.getFormat", value),
         do: {:ok, %Format{format: format_name(s)}}
  end

  @doc "Like `get_format/1`, raising on error."
  @spec get_format!(String.t()) :: Format.t()
  def get_format!(value) do
    value
    |> get_format()
    |> Error.unwrap!()
  end

  @doc "Return a random plate in canonical form, or masked with `formatted: true`. Test data only (licensePlate.R13)."
  @spec generate([generate_option()]) :: String.t()
  def generate(opts \\ []) do
    %{formatted: formatted, plate_format: plate_format} =
      Options.take!("licensePlate.generate", opts,
        formatted: {:boolean, false},
        plate_format: {[:mercosul, :legacy], :mercosul}
      )

    s = random(plate_format)
    if formatted, do: display(s), else: s
  end

  @doc "Return the Mercosul form of a valid plate. A Mercosul plate comes back unchanged (licensePlate.R10, R11)."
  @spec convert_to_mercosul(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def convert_to_mercosul(value) do
    with {:ok, s} <- canonical("licensePlate.convertToMercosul", value), do: {:ok, to_mercosul(s)}
  end

  @doc "Like `convert_to_mercosul/1`, raising on error."
  @spec convert_to_mercosul!(String.t()) :: String.t()
  def convert_to_mercosul!(value) do
    value
    |> convert_to_mercosul()
    |> Error.unwrap!()
  end

  defp canonical(function, value) do
    Normalise.canonical(
      function,
      value,
      @separators,
      ~r/\A(?:[A-Z]{3}[0-9][A-Z][0-9]{2}|[A-Z]{3}[0-9]{4})\z/,
      &rule/1
    )
  end

  # C-ERR-3: the rule that failed. Not text is R1. A character that is neither a separator nor a
  # letter or digit is R2. A character that is not ASCII A-Z or 0-9 is R3. Another length is R1.
  # A 7-character value that fits neither form fails the positions of both, and R4 (the Mercosul
  # form) is named.
  defp rule(nil), do: "licensePlate.R1"

  defp rule(shape) do
    cond do
      shape =~ ~r/[^\p{L}\p{N}]/u -> "licensePlate.R2"
      shape =~ ~r/[^A-Z0-9]/ -> "licensePlate.R3"
      byte_size(shape) != 7 -> "licensePlate.R1"
      true -> "licensePlate.R4"
    end
  end

  defp mercosul?(s), do: Regex.match?(~r/\A[A-Z]{3}[0-9][A-Z][0-9]{2}\z/, s)

  defp format_name(s), do: if(mercosul?(s), do: "mercosul", else: "legacy")

  # Mercosul is shown as it is; the old form takes a hyphen after the three letters (licensePlate.R8).
  defp display(s), do: if(mercosul?(s), do: s, else: Digits.mask("ddd-dddd", s))

  defp to_mercosul(s) do
    if mercosul?(s) do
      s
    else
      <<head::binary-size(4), digit, tail::binary>> = s
      letter = ?A + Digits.digit_value(<<digit>>)
      head <> <<letter>> <> tail
    end
  end

  defp random(:mercosul), do: letters(3) <> digits(1) <> letters(1) <> digits(2)
  defp random(:legacy), do: letters(3) <> digits(4)

  defp letters(n), do: Digits.random(n, @letters)
  defp digits(n), do: Digits.random(n, Digits.digits())
end
