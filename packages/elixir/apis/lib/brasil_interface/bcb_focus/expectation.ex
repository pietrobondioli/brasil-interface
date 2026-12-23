# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.BcbFocus.Expectation do
  @moduledoc "One annual expectation of a survey (bcbFocus.R3). Decimals are texts, as the BCB writes them."

  alias BrasilInterface.Apis.IsoDate
  alias BrasilInterface.Apis.Shape

  defstruct [
    :indicator,
    :detail,
    :survey_date,
    :reference_year,
    :mean,
    :median,
    :standard_deviation,
    :min,
    :max,
    :respondents,
    :base_count
  ]

  @type t :: %__MODULE__{
          indicator: String.t(),
          detail: String.t() | nil,
          survey_date: String.t(),
          reference_year: String.t(),
          mean: String.t(),
          median: String.t(),
          standard_deviation: String.t(),
          min: String.t() | nil,
          max: String.t() | nil,
          respondents: integer() | nil,
          base_count: integer()
        }

  # One row of the reply (R3). A missing key or a wrong shape is upstream.
  @spec read(String.t(), map()) :: t()
  def read(fun, raw) do
    survey_date = Shape.text(fun, raw, "Data")
    if IsoDate.parse_day(survey_date) == nil, do: raise(Shape.mismatch(fun))

    %__MODULE__{
      indicator: Shape.text(fun, raw, "Indicador"),
      detail: Shape.optional_text(fun, raw, "IndicadorDetalhe"),
      survey_date: survey_date,
      reference_year: Shape.text(fun, raw, "DataReferencia"),
      mean: Shape.decimal(fun, raw, "Media"),
      median: Shape.decimal(fun, raw, "Mediana"),
      standard_deviation: Shape.decimal(fun, raw, "DesvioPadrao"),
      min: optional_decimal(fun, raw, "Minimo"),
      max: optional_decimal(fun, raw, "Maximo"),
      respondents: optional_whole(fun, raw, "numeroRespondentes"),
      base_count: whole(fun, raw, "baseCalculo")
    }
  end

  # A key the reply does not send is a shape error; a null is none (R3). Map.get cannot tell the
  # two apart, so the key is fetched here. Shape.optional_text does the same for the text field.
  defp optional_decimal(fun, raw, key) do
    if Map.fetch(raw, key) == {:ok, nil}, do: nil, else: Shape.decimal(fun, raw, key)
  end

  defp optional_whole(fun, raw, key) do
    if Map.fetch(raw, key) == {:ok, nil}, do: nil, else: whole(fun, raw, key)
  end

  # A whole number, read from the text of its JSON number, so `16.0` and `1e3` are not whole (R3).
  defp whole(fun, raw, key) do
    with %{"\u0001" => text} = number when map_size(number) == 1 and is_binary(text) <-
           Map.get(raw, key),
         true <- Regex.match?(~r/\A-?(?:0|[1-9][0-9]*)\z/, text) do
      String.to_integer(text)
    else
      _other -> raise Shape.mismatch(fun)
    end
  end
end
