# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.BcbSgs do
  @moduledoc """
  Time series of the Banco Central do Brasil SGS (bcbSgs.R1 to R13). The API takes at most ten
  years at a time, so a longer range is several GETs, joined in date order.

  `base_url`, `timeout` (milliseconds) and `user_agent` are the client options (C-NET-5).
  """

  alias BrasilInterface.Apis.Error
  alias BrasilInterface.Apis.Http
  alias BrasilInterface.Apis.IsoDate
  alias BrasilInterface.Apis.Shape

  defmodule SeriesPoint do
    @moduledoc "One value of a series: its ISO date and its decimal text (bcbSgs.R5)."
    @enforce_keys [:date, :value]
    defstruct [:date, :value]

    @type t :: %__MODULE__{date: String.t(), value: String.t()}
  end

  @base_url "https://api.bcb.gov.br"
  @max_safe 9_007_199_254_740_991
  @selic_code 11
  @ipca_code 433
  @cdi_code 12

  @doc "The points of series `code` from `start_date` to `end_date`, both included, in date order."
  @spec get_series(term(), String.t(), String.t(), [BrasilInterface.Apis.option()]) ::
          {:ok, [SeriesPoint.t()]} | {:error, Error.t()}
  def get_series(code, start_date, end_date, opts \\ []) do
    fun = "bcbSgs.getSeries"

    with {:ok, client} <- Http.client(fun, @base_url, opts),
         :ok <- check_code(fun, code) do
      between(client, fun, code, start_date, end_date)
    end
  end

  @doc "The daily Selic rate (series 11, bcbSgs.R11): `get_series/4` with code 11, in % a.d."
  @spec selic(String.t(), String.t(), [BrasilInterface.Apis.option()]) ::
          {:ok, [SeriesPoint.t()]} | {:error, Error.t()}
  def selic(start_date, end_date, opts \\ []) do
    fun = "bcbSgs.selic"

    with {:ok, client} <- Http.client(fun, @base_url, opts) do
      between(client, fun, @selic_code, start_date, end_date)
    end
  end

  @doc "The monthly IPCA change (series 433, bcbSgs.R12): `get_series/4` with code 433, in % per month."
  @spec ipca(String.t(), String.t(), [BrasilInterface.Apis.option()]) ::
          {:ok, [SeriesPoint.t()]} | {:error, Error.t()}
  def ipca(start_date, end_date, opts \\ []) do
    fun = "bcbSgs.ipca"

    with {:ok, client} <- Http.client(fun, @base_url, opts) do
      between(client, fun, @ipca_code, start_date, end_date)
    end
  end

  @doc "The daily CDI rate (series 12, bcbSgs.R13): `get_series/4` with code 12, in % a.d."
  @spec cdi(String.t(), String.t(), [BrasilInterface.Apis.option()]) ::
          {:ok, [SeriesPoint.t()]} | {:error, Error.t()}
  def cdi(start_date, end_date, opts \\ []) do
    fun = "bcbSgs.cdi"

    with {:ok, client} <- Http.client(fun, @base_url, opts) do
      between(client, fun, @cdi_code, start_date, end_date)
    end
  end

  defp between(client, fun, code, start_date, end_date) do
    with {:ok, start} <- date_of(fun, start_date),
         {:ok, finish} <- date_of(fun, end_date),
         :ok <- check_order(fun, start, finish) do
      fetch_windows(client, fun, code, start, finish)
    end
  end

  defp fetch_windows(client, fun, code, start, finish) do
    start
    |> windows(finish)
    |> Enum.reduce_while({:ok, []}, &fetch_window(client, fun, code, &1, &2))
    |> sorted_points()
  end

  defp fetch_window(client, fun, code, {from, to}, {:ok, acc}) do
    case window_points(client, fun, path(code, from, to)) do
      {:ok, points} -> {:cont, {:ok, [points | acc]}}
      {:error, _error} = error -> {:halt, error}
    end
  end

  defp sorted_points({:ok, chunks}) do
    points =
      chunks
      |> Enum.reverse()
      |> List.flatten()
      |> Enum.sort_by(& &1.date)

    {:ok, points}
  end

  defp sorted_points({:error, _error} = error), do: error

  @doc "Like `get_series/4`, raising on error."
  @spec get_series!(term(), String.t(), String.t(), [BrasilInterface.Apis.option()]) :: [
          SeriesPoint.t()
        ]
  def get_series!(code, start_date, end_date, opts \\ []) do
    code
    |> get_series(start_date, end_date, opts)
    |> Error.unwrap!()
  end

  @doc "Like `selic/3`, raising on error."
  @spec selic!(String.t(), String.t(), [BrasilInterface.Apis.option()]) :: [SeriesPoint.t()]
  def selic!(start_date, end_date, opts \\ []) do
    start_date
    |> selic(end_date, opts)
    |> Error.unwrap!()
  end

  @doc "Like `ipca/3`, raising on error."
  @spec ipca!(String.t(), String.t(), [BrasilInterface.Apis.option()]) :: [SeriesPoint.t()]
  def ipca!(start_date, end_date, opts \\ []) do
    start_date
    |> ipca(end_date, opts)
    |> Error.unwrap!()
  end

  @doc "Like `cdi/3`, raising on error."
  @spec cdi!(String.t(), String.t(), [BrasilInterface.Apis.option()]) :: [SeriesPoint.t()]
  def cdi!(start_date, end_date, opts \\ []) do
    start_date
    |> cdi(end_date, opts)
    |> Error.unwrap!()
  end

  defp check_code(fun, code) do
    if is_integer(code) and code >= 1 and code <= @max_safe,
      do: :ok,
      else:
        {:error, Error.bad_argument(fun, "code", "bcbSgs.R1", "#{fun}: code must be 1 or more")}
  end

  defp date_of(fun, value) do
    case IsoDate.parse_day(value) do
      nil ->
        {:error,
         Error.new(:invalid_input, fun, "#{fun}: not an ISO date: #{inspect(value)}", "bcbSgs.R2")}

      day ->
        {:ok, day}
    end
  end

  defp check_order(fun, start, finish) do
    if start > finish,
      do:
        {:error,
         Error.bad_argument(fun, "startDate", "bcbSgs.R2", "#{fun}: startDate is after endDate")},
      else: :ok
  end

  # Consecutive windows of at most ten years, in date order (R3).
  defp windows(start, finish) do
    last = IsoDate.ten_years_later(start) - 1

    if last < finish,
      do: [{start, last} | windows(last + 1, finish)],
      else: [{start, finish}]
  end

  defp path(code, from, to) do
    "/dados/serie/bcdata.sgs.#{code}/dados?formato=json&dataInicial=#{brazilian(from)}&dataFinal=#{brazilian(to)}"
  end

  # The `dd/MM/yyyy` form the API reads (R4).
  defp brazilian(day) do
    [y, m, d] =
      day
      |> IsoDate.iso()
      |> String.split("-")

    "#{d}/#{m}/#{y}"
  end

  # The points of one window. A 404 with an `erro` object means there are none (R6, R7).
  defp window_points(client, fun, path) do
    with {:ok, reply} <- Http.get(client, path) do
      body = Http.json(reply.text)

      cond do
        reply.status == 404 and no_points?(body) ->
          {:ok, []}

        reply.status == 404 ->
          {:error, Error.new(:not_found, fun, "#{fun}: HTTP 404", "bcbSgs.R7")}

        true ->
          shaped_points(fun, body)
      end
    end
  end

  defp shaped_points(fun, body) do
    Http.shaped(fun, fn -> Shape.list(body, fun, &point(fun, &1)) end)
  end

  # Only an object in `erro` counts: a list there is not this answer (R6, R7).
  defp no_points?(body) when is_map(body), do: is_map(body["erro"])
  defp no_points?(_body), do: false

  # One object of a reply (R5): `data` as dd/MM/yyyy, `valor` as decimal text.
  defp point(fun, raw) do
    with %{"data" => data, "valor" => valor} when is_binary(data) and is_binary(valor) <- raw,
         [_all, day, month, year] <- Regex.run(~r/\A([0-9]{2})\/([0-9]{2})\/([0-9]{4})\z/, data),
         date = "#{year}-#{month}-#{day}",
         true <- IsoDate.parse_day(date) != nil,
         true <- Regex.match?(~r/\A-?[0-9]+(?:\.[0-9]+)?\z/, valor) do
      %SeriesPoint{date: date, value: valor}
    else
      _other -> raise Shape.mismatch(fun)
    end
  end
end
