# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.BcbPtax do
  @moduledoc """
  The PTAX closing rate of the Banco Central do Brasil (bcbPtax.R1 to R8), read from the Olinda
  service. No key.

  `base_url`, `timeout` (milliseconds) and `user_agent` are the client options (C-NET-5).
  """

  alias BrasilInterface.Apis.Error
  alias BrasilInterface.Apis.Http
  alias BrasilInterface.Apis.IsoDate
  alias BrasilInterface.Apis.Text
  alias BrasilInterface.BcbPtax.PtaxRate

  @base_url "https://olinda.bcb.gov.br"

  @doc "The closing PTAX rate of `currency` on `date`, or nil when there is none (bcbPtax.R5)."
  @spec get_rate(term(), term(), [BrasilInterface.Apis.option()]) ::
          {:ok, PtaxRate.t() | nil} | {:error, Error.t()}
  def get_rate(currency, date, opts \\ []) do
    fun = "bcbPtax.getRate"

    with {:ok, client} <- Http.client(fun, @base_url, opts),
         {:ok, code} <- currency_of(fun, currency),
         {:ok, _day} <- date_of(fun, date),
         {:ok, body} <- Http.get_json(client, path(code, date), nil, true, "bcbPtax.R6") do
      Http.shaped(fun, fn -> PtaxRate.from_reply(fun, body, code, date) end)
    end
  end

  @doc "Like `get_rate/3`, raising on error."
  @spec get_rate!(term(), term(), [BrasilInterface.Apis.option()]) :: PtaxRate.t() | nil
  def get_rate!(currency, date, opts \\ []) do
    currency
    |> get_rate(date, opts)
    |> Error.unwrap!()
  end

  # Over 256 code points: invalid_argument, bcbPtax.R1 (DEC-345), before any trim. Not text: invalid_input (C-NORM-1).
  # Then three ASCII letters (R1).
  defp currency_of(fun, value) do
    cond do
      not is_binary(value) or not String.valid?(value) ->
        {:error,
         Error.bad_input(fun, "currency", "bcbPtax.R1", "#{fun}: currency is not valid text")}

      Text.over_cap?(value) ->
        {:error,
         Error.bad_argument(
           fun,
           "currency",
           "bcbPtax.R1",
           "#{fun}: currency is over 256 code points"
         )}

      true ->
        code_of(fun, Text.trim(value))
    end
  end

  defp code_of(fun, code) do
    if Regex.match?(~r/\A[A-Za-z]{3}\z/, code),
      do: {:ok, String.upcase(code, :ascii)},
      else:
        {:error,
         Error.bad_argument(
           fun,
           "currency",
           "bcbPtax.R1",
           "#{fun}: currency must be three ASCII letters"
         )}
  end

  defp date_of(fun, value) do
    case IsoDate.parse_day(value) do
      nil -> {:error, Error.bad_input(fun, "date", "bcbPtax.R2", "#{fun}: not an ISO date")}
      day -> {:ok, day}
    end
  end

  # The month-first date the service reads (R3). The characters need no encoding.
  defp path(code, date) do
    [year, month, day] = String.split(date, "-")

    "/olinda/servico/PTAX/versao/v1/odata/CotacaoMoedaDia(moeda=@moeda,dataCotacao=@dataCotacao)" <>
      "?@moeda='#{code}'&@dataCotacao='#{month}-#{day}-#{year}'&$format=json"
  end
end
