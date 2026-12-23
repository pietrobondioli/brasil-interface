# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Number do
  @moduledoc """
  Whole numbers in Brazilian Portuguese words, in lower case (number.R1 to R11). The value is text
  of ASCII digits, such as `1205`, which is `mil duzentos e cinco`. Values from 10^12 raise `out_of_range`.
  """

  alias BrasilInterface.Error
  alias BrasilInterface.Normalise
  alias BrasilInterface.Options

  # The word of n is at index n - 1, from 1 to 14 (14 is `quatorze` unless `fourteen` says otherwise).
  @units ~w(um dois três quatro cinco seis sete oito nove dez onze doze treze quatorze quinze
            dezesseis dezessete dezoito dezenove)
  @tens ~w(vinte trinta quarenta cinquenta sessenta setenta oitenta noventa)
  @hundreds ~w(cento duzentos trezentos quatrocentos quinhentos seiscentos setecentos
               oitocentos novecentos)
  @hundreds_feminine ~w(cento duzentas trezentas quatrocentas quinhentas seiscentas setecentas
                        oitocentas novecentas)
  # The classes from the largest: the power of ten, the word for 1 and the plural suffix (number.R4, R7).
  @classes [
    {1_000_000_000, "um bilhão", " bilhões"},
    {1_000_000, "um milhão", " milhões"},
    {1_000, "mil", " mil"},
    {1, "", ""}
  ]
  # R10: below one trillion.
  @max_digits 12

  @typedoc "An option of convert_to_words: `gender` (default `:masculine`) and `fourteen` (default `:quatorze`)."
  @type option :: {:gender, :masculine | :feminine} | {:fourteen, :quatorze | :catorze}

  @doc "The whole number in words, in lower case (number.R1 to R11)."
  @spec convert_to_words(String.t(), [option()]) :: {:ok, String.t()} | {:error, Error.t()}
  def convert_to_words(value, opts \\ []) do
    fn_name = "number.convertToWords"

    with {:ok, %{gender: gender, fourteen: fourteen}} <-
           Options.take(fn_name, opts,
             gender: {[:masculine, :feminine], :masculine},
             fourteen: {[:quatorze, :catorze], :quatorze}
           ),
         {:ok, digits} <- digits(fn_name, value) do
      {:ok, words(digits, gender, fourteen)}
    end
  end

  @doc "Like `convert_to_words/2`, raising on error."
  @spec convert_to_words!(String.t(), [option()]) :: String.t()
  def convert_to_words!(value, opts \\ []) do
    value
    |> convert_to_words(opts)
    |> Error.unwrap!()
  end

  # The digits without leading zeros (R1 to R3, R10). "0" is the zero of R3.
  defp digits(function, value) do
    case Normalise.bounded(value) do
      nil -> {:error, invalid_value(function, value)}
      trimmed -> check_digits(function, trimmed)
    end
  end

  # Valid UTF-8 that is nil is over 256 code points (R2). Other non-text is R1, as in PHP and Ruby.
  defp invalid_value(function, value) do
    if is_binary(value) and String.valid?(value) do
      Error.new(
        :invalid_input,
        function,
        "#{function}: value is over 256 code points",
        "number.R2"
      )
    else
      Error.new(:invalid_input, function, "#{function}: value is not digits", "number.R1")
    end
  end

  defp check_digits(function, trimmed) do
    if Regex.match?(~r/\A[0-9]+\z/, trimmed) do
      digits = String.replace(trimmed, ~r/\A0+(?=[0-9])/, "")

      if byte_size(digits) > @max_digits do
        message = "#{function}: value is ten to the twelfth or more"
        {:error, Error.new(:out_of_range, function, message, "number.R10")}
      else
        {:ok, digits}
      end
    else
      {:error,
       Error.new(:invalid_input, function, "#{function}: value is not digits", "number.R1")}
    end
  end

  defp words("0", _gender, _fourteen), do: "zero"

  defp words(digits, gender, fourteen) do
    n = String.to_integer(digits)

    @classes
    |> Enum.flat_map(fn {power, one, plural} ->
      value = rem(div(n, power), 1000)

      if value == 0,
        do: [],
        else: [{value, class_text(value, power, one, plural, gender, fourteen)}]
    end)
    |> join_classes()
  end

  # number.R7: "um" before the scale words, "mil" alone, the plural by the class value. Gender applies to units and mil.
  defp class_text(value, power, one, plural, gender, fourteen) do
    feminine = gender == :feminine and power <= 1_000
    words = class_words(value, feminine, fourteen)

    cond do
      power == 1 -> words
      value == 1 -> one
      true -> words <> plural
    end
  end

  # number.R6: " e " before the last class only when it is below 100 or a round hundred.
  defp join_classes(classes) do
    last = length(classes) - 1

    classes
    |> Enum.with_index()
    |> Enum.reduce("", fn
      {{_value, text}, 0}, _acc ->
        text

      {{value, text}, i}, acc ->
        joiner = if i == last and (value < 100 or rem(value, 100) == 0), do: " e ", else: " "
        acc <> joiner <> text
    end)
  end

  # number.R5: 1 to 999 in words.
  defp class_words(100, _feminine, _fourteen), do: "cem"

  defp class_words(value, feminine, fourteen) do
    hundreds = if feminine, do: @hundreds_feminine, else: @hundreds
    head = if value >= 100, do: [Enum.at(hundreds, div(value, 100) - 1)], else: []

    (head ++ tens_units(rem(value, 100), feminine, fourteen))
    |> Enum.reject(&(&1 == ""))
    |> Enum.join(" e ")
  end

  defp tens_units(n, feminine, fourteen) when n >= 20,
    do: [Enum.at(@tens, div(n, 10) - 2), unit(rem(n, 10), feminine, fourteen)]

  defp tens_units(n, feminine, fourteen), do: [unit(n, feminine, fourteen)]

  # number.R8, R9: "uma" and "duas" for the feminine; 14 by option.
  defp unit(0, _feminine, _fourteen), do: ""
  defp unit(14, _feminine, :catorze), do: "catorze"
  defp unit(1, true, _fourteen), do: "uma"
  defp unit(2, true, _fourteen), do: "duas"
  defp unit(n, _feminine, _fourteen), do: Enum.at(@units, n - 1)
end
