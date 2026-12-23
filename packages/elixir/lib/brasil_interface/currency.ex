# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Currency do
  @moduledoc """
  Brazilian real amounts (currency.R1 to R23). An amount is text, such as `1234.5`:
  whole reais with no sign, and up to two decimal places. Money is never a float.
  """

  alias BrasilInterface.Error
  alias BrasilInterface.Normalise
  alias BrasilInterface.Options

  # The word of n is at index n - 1 (units) or n / 10 - 2 (tens, from 20), and 100 is "cem".
  @units ~w(um dois três quatro cinco seis sete oito nove dez onze doze treze quatorze quinze
            dezesseis dezessete dezoito dezenove)
  @tens ~w(vinte trinta quarenta cinquenta sessenta setenta oitenta noventa)
  @hundreds ~w(cento duzentos trezentos quatrocentos quinhentos seiscentos setecentos
               oitocentos novecentos)
  # One of each class of three digits, billions first, and what follows the words of any other count.
  @classes [{"um bilhão", " bilhões"}, {"um milhão", " milhões"}, {"mil", " mil"}, {"um", ""}]
  # R16: below one trillion.
  @max_digits 12
  @amount ~r/\A0*(?<whole>[0-9]+)(?:\.(?<cents>[0-9]{1,2}))?\z/

  @typedoc "An option of convert_to_words: `fourteen` picks the word for 14, `:quatorze` by default."
  @type option :: {:fourteen, :quatorze | :catorze}

  @doc "The amount with a thousands dot and a comma before the centavos: `R$ 1.234,50` (currency.R1, R2)."
  @spec format(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def format(value) do
    with {:ok, {whole, cents}} <- amount("currency.format", value) do
      grouped = Regex.replace(~r/\B(?=(?:[0-9]{3})+\z)/, whole, ".")
      {:ok, "R$ #{grouped},#{cents}"}
    end
  end

  @doc "Like `format/1`, raising on error."
  @spec format!(String.t()) :: String.t()
  def format!(value) do
    value
    |> format()
    |> Error.unwrap!()
  end

  @doc "The amount in words, in Portuguese (currency.R9 to R19)."
  @spec convert_to_words(String.t(), [option()]) :: {:ok, String.t()} | {:error, Error.t()}
  def convert_to_words(value, opts \\ []) do
    fn_name = "currency.convertToWords"

    with {:ok, %{fourteen: fourteen}} <-
           Options.take(fn_name, opts, fourteen: {[:quatorze, :catorze], :quatorze}),
         {:ok, {whole, cents}} <- amount(fn_name, value),
         :ok <- within_trillion(fn_name, whole) do
      parts = Enum.reject([whole_words(whole, fourteen), cents_words(cents, fourteen)], &is_nil/1)
      {:ok, if(parts == [], do: "zero reais", else: Enum.join(parts, " e "))}
    end
  end

  @doc "Like `convert_to_words/2`, raising on error."
  @spec convert_to_words!(String.t(), [option()]) :: String.t()
  def convert_to_words!(value, opts \\ []) do
    value
    |> convert_to_words(opts)
    |> Error.unwrap!()
  end

  @display ~r/\A(?:R\$ )?(?<whole>[0-9]{1,3}(?:\.[0-9]{3})+|[0-9]+),(?<cents>[0-9]{2})\z/
  @grouped ~r/\A(?:R\$ )?[0-9.]+,[0-9]{2}\z/

  @doc "The canonical form of a display amount: `R$ 1.234,56` is `1234.56` (currency.R20 to R23)."
  @spec parse(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value) do
    value
    |> Normalise.bounded()
    |> display("currency.parse", value)
  end

  defp display(nil, function, value) do
    if is_binary(value) and String.valid?(value) do
      {:error,
       Error.new(
         :invalid_input,
         function,
         "#{function}: value is over 256 code points",
         "currency.R23"
       )}
    else
      {:error,
       Error.new(:invalid_input, function, "#{function}: value is not text", "currency.R20")}
    end
  end

  defp display(text, function, _value) do
    case Regex.named_captures(@display, text) do
      %{"whole" => whole, "cents" => cents} ->
        digits =
          whole
          |> String.replace(".", "")
          |> String.replace(~r/\A0+(?=[0-9])/, "")

        {:ok, "#{digits}.#{cents}"}

      nil ->
        {:error,
         Error.new(
           :invalid_input,
           function,
           "#{function}: not an amount like R$ 1.234,56",
           mismatch(text)
         )}
    end
  end

  defp mismatch(text) do
    cond do
      String.contains?(text, "-") -> "currency.R23"
      Regex.match?(@grouped, text) -> "currency.R21"
      true -> "currency.R20"
    end
  end

  defp amount(function, value) do
    case Regex.named_captures(@amount, Normalise.bounded(value) || "") do
      %{"whole" => whole, "cents" => cents} ->
        {:ok, {whole, String.pad_trailing(cents, 2, "0")}}

      nil ->
        message = "#{function}: value is not an amount like 1234.5"
        {:error, Error.new(:invalid_input, function, message, "currency.R1")}
    end
  end

  defp within_trillion(function, whole) do
    if byte_size(whole) > @max_digits do
      message = "#{function}: value is one trillion or more"
      {:error, Error.new(:out_of_range, function, message, "currency.R16")}
    else
      :ok
    end
  end

  # The reais in words (R9 to R13, R16). nil for zero, which the sentence leaves out.
  defp whole_words("0", _fourteen), do: nil

  defp whole_words(whole, fourteen) do
    padded = String.pad_leading(whole, @max_digits, "0")

    classes =
      @classes
      |> Enum.with_index()
      |> Enum.reduce("", fn {class, i}, acc -> add_class(acc, padded, i, class, fourteen) end)

    de = if String.ends_with?(padded, "000000"), do: " de", else: ""
    classes <> de <> " " <> if(whole == "1", do: "real", else: "reais")
  end

  # Adds class `i` (counted from the left, in threes) to the words so far, unless the class is zero.
  defp add_class(acc, padded, i, {one, many}, fourteen) do
    last = 3 * i + 3

    n =
      padded
      |> String.slice(last - 3, 3)
      |> String.to_integer()

    if n == 0,
      do: acc,
      else: acc <> joiner(acc, padded, last, n) <> class_words(n, one, many, fourteen)
  end

  defp joiner("", _padded, _last, _n), do: ""

  defp joiner(_acc, padded, last, n) do
    if last_class?(padded, last) and (n < 100 or rem(n, 100) == 0), do: " e ", else: " "
  end

  defp last_class?(padded, last) do
    rest = String.slice(padded, last, @max_digits)
    rest == "" or String.to_integer(rest) == 0
  end

  defp class_words(1, one, _many, _fourteen), do: one
  defp class_words(n, _one, many, fourteen), do: small(n, fourteen) <> many

  defp cents_words("00", _fourteen), do: nil

  defp cents_words(cents, fourteen) do
    unit = if cents == "01", do: "centavo", else: "centavos"
    small(String.to_integer(cents), fourteen) <> " " <> unit
  end

  # 1 to 999 in words, `fourteen` being the word for 14.
  defp small(100, _fourteen), do: "cem"

  defp small(n, fourteen) do
    head = if n >= 100, do: [Enum.at(@hundreds, div(n, 100) - 1)], else: []

    (head ++ tens_units(rem(n, 100), fourteen))
    |> Enum.reject(&(&1 == ""))
    |> Enum.join(" e ")
  end

  defp tens_units(14, fourteen), do: [fourteen]

  defp tens_units(n, _fourteen) when n >= 20,
    do: [Enum.at(@tens, div(n, 10) - 2), unit(rem(n, 10))]

  defp tens_units(n, _fourteen), do: [unit(n)]

  defp unit(0), do: ""
  defp unit(n), do: Enum.at(@units, n - 1)
end
