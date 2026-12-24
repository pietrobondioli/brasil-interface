# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.BcbFocus do
  @moduledoc """
  The annual market expectations of the Banco Central do Brasil Focus survey (bcbFocus.R1 to R8),
  read from the Olinda service. No key.

  `base_url`, `timeout` (milliseconds) and `user_agent` are the client options (C-NET-5).
  """

  alias BrasilInterface.Apis.Error
  alias BrasilInterface.Apis.Http
  alias BrasilInterface.Apis.Shape
  alias BrasilInterface.Apis.Text
  alias BrasilInterface.BcbFocus.Expectation

  @base_url "https://olinda.bcb.gov.br"
  @resource "/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais"

  @doc "Every annual row of one Focus indicator, newest survey first (bcbFocus.R4). One request."
  @spec get_expectations(term(), [BrasilInterface.Apis.option()]) ::
          {:ok, [Expectation.t()]} | {:error, Error.t()}
  def get_expectations(indicator, opts \\ []) do
    fun = "bcbFocus.getExpectations"

    with {:ok, client} <- Http.client(fun, @base_url, opts),
         {:ok, name} <- indicator_of(fun, indicator),
         {:ok, body} <- Http.get_json(client, path(name), nil, true, "bcbFocus.R6") do
      Http.shaped(fun, fn -> expectations(fun, body) end)
    end
  end

  @doc "Like `get_expectations/2`, raising on error."
  @spec get_expectations!(term(), [BrasilInterface.Apis.option()]) :: [Expectation.t()]
  def get_expectations!(indicator, opts \\ []) do
    indicator
    |> get_expectations(opts)
    |> Error.unwrap!()
  end

  # Over 256 code points: invalid_argument, bcbFocus.R1 (DEC-345), before any trim. Not text: invalid_input (C-NORM-1).
  # Then the trimmed text, not empty (R1).
  defp indicator_of(fun, value) do
    cond do
      not is_binary(value) or not String.valid?(value) ->
        {:error,
         Error.bad_input(fun, "indicator", "bcbFocus.R1", "#{fun}: indicator is not valid text")}

      Text.over_cap?(value) ->
        {:error,
         Error.bad_argument(
           fun,
           "indicator",
           "bcbFocus.R1",
           "#{fun}: indicator is over 256 code points"
         )}

      true ->
        non_empty(fun, Text.trim(value))
    end
  end

  defp non_empty(fun, ""),
    do:
      {:error, Error.bad_argument(fun, "indicator", "bcbFocus.R1", "#{fun}: indicator is empty")}

  defp non_empty(_fun, text), do: {:ok, text}

  # The OData literal: each quote doubled, then percent-encoded (R2). Spaces are %20.
  defp path(name) do
    literal =
      name
      |> String.replace("'", "''")
      |> URI.encode(&URI.char_unreserved?/1)

    "#{@resource}?$filter=Indicador%20eq%20%27#{literal}%27" <>
      "&$orderby=Data%20desc,DataReferencia%20desc&$format=json"
  end

  defp expectations(fun, body) do
    fun
    |> Shape.object(body)
    |> Map.get("value")
    |> Shape.list(fun, &Expectation.read(fun, &1))
  end
end
