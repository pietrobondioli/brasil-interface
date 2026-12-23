# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.BrasilApi do
  @moduledoc """
  The BrasilAPI community service (brasilApi.R1 to R20): CNPJ, banks, DDD, holidays, FIPE brands,
  ISBN, NCM, Pix participants, `.br` availability, reference rates and CPTEC forecasts. No key.

  `base_url`, `timeout` (milliseconds) and `user_agent` are the client options (C-NET-5). A value
  the rules refuse is `invalid_argument`, before any request. A value the service refuses with a 400
  is `invalid_input`. A `none` result is `nil`, where the rule gives one.

  Each record is a map with the keys the rule names (R4 to R20).
  """

  alias BrasilInterface.Apis.Error
  alias BrasilInterface.Apis.Http
  alias BrasilInterface.Apis.Shape
  alias BrasilInterface.Apis.Text
  alias BrasilInterface.BrasilApi.Reply

  @typedoc "A company in the CNPJ register (brasilApi.R4). `opened_on` is an ISO date or nil."
  @type cnpj_info :: %{
          cnpj: String.t(),
          legal_name: String.t(),
          trade_name: String.t(),
          status: String.t(),
          opened_on: String.t() | nil,
          city: String.t(),
          uf: String.t(),
          zip_code: String.t()
        }

  @typedoc "A bank or payment institution (brasilApi.R5). `code` is nil when it has no COMPE code."
  @type bank :: %{
          ispb: String.t(),
          name: String.t(),
          code: integer() | nil,
          full_name: String.t()
        }

  @typedoc "The state and the cities of an area code (brasilApi.R7)."
  @type ddd_info :: %{state: String.t(), cities: [String.t()]}

  @typedoc "A national holiday (brasilApi.R9)."
  @type holiday :: %{date: String.t(), name: String.t(), category: String.t()}

  @typedoc "A car brand of the FIPE table (brasilApi.R10)."
  @type fipe_brand :: %{code: String.t(), name: String.t()}

  @typedoc "A book, by its ISBN-13 (brasilApi.R12)."
  @type isbn_book :: %{
          isbn: String.t(),
          title: String.t(),
          subtitle: String.t() | nil,
          authors: [String.t()],
          publisher: String.t() | nil,
          year: integer() | nil
        }

  @typedoc "An NCM code, with its validity (brasilApi.R14). `end_date` is 9999-12-31 when it has no end."
  @type ncm_code :: %{
          code: String.t(),
          description: String.t(),
          start_date: String.t(),
          end_date: String.t()
        }

  @typedoc "An institution that takes part in Pix (brasilApi.R15)."
  @type pix_participant :: %{
          ispb: String.t(),
          name: String.t(),
          short_name: String.t(),
          modality: String.t(),
          participation_type: String.t(),
          started_on: String.t() | nil
        }

  @typedoc "Whether a `.br` domain is free to register (brasilApi.R17). Not RDAP (DEC-66)."
  @type domain_availability :: %{domain: String.t(), available: boolean()}

  @typedoc "A reference rate or index (brasilApi.R18). `value` is decimal text, e.g. `\"13.75\"`."
  @type rate :: %{name: String.t(), value: String.t()}

  @typedoc "One day of a CPTEC forecast (brasilApi.R20)."
  @type cptec_day :: %{
          date: String.t(),
          condition: String.t(),
          min: integer() | nil,
          max: integer() | nil
        }

  @typedoc "The forecast of a CPTEC city (brasilApi.R20). `days` are in the order of the reply."
  @type cptec_forecast :: %{
          city: String.t(),
          state: String.t(),
          updated_on: String.t(),
          days: [cptec_day()]
        }

  @base_url "https://brasilapi.com.br"
  @max_safe 9_007_199_254_740_991

  @typedoc "A client option, shared by every network function (C-NET-5)."
  @type option :: BrasilInterface.Apis.option()

  @doc "The company with this CNPJ, from 14 digits with or without the `.`, `/` and `-` marks (brasilApi.R3, R4)."
  @spec cnpj(String.t(), [option()]) :: {:ok, cnpj_info()} | {:error, Error.t()}
  def cnpj(value, opts \\ []) do
    fun = "brasilApi.cnpj"

    with {:ok, client} <- Http.client(fun, @base_url, opts),
         {:ok, value} <- capped(fun, "cnpj", value),
         digits =
           value
           |> Text.trim()
           |> String.replace(~r/[.\/ -]/, ""),
         {:ok, key} <- form(fun, "cnpj", "brasilApi.R3", digits, ~r/\A[0-9]{14}\z/),
         {:ok, body} <- Http.get_json(client, "/api/cnpj/v1/#{key}", {"cnpj", "brasilApi.R3"}) do
      Http.shaped(fun, fn -> Reply.cnpj_info(fun, body) end)
    end
  end

  @doc "Every bank and payment institution, by ISPB (brasilApi.R5)."
  @spec banks([option()]) :: {:ok, [bank()]} | {:error, Error.t()}
  def banks(opts \\ []) do
    fun = "brasilApi.banks"

    with {:ok, client} <- Http.client(fun, @base_url, opts),
         {:ok, body} <- Http.get_json(client, "/api/banks/v1") do
      Http.shaped(fun, fn ->
        body
        |> Shape.list(fun, &Reply.bank(fun, &1))
        |> Enum.sort_by(& &1.ispb)
      end)
    end
  end

  @doc "The state and the cities of a two-digit area code, or nil when there is no such DDD (brasilApi.R6, R7)."
  @spec ddd(String.t(), [option()]) :: {:ok, ddd_info() | nil} | {:error, Error.t()}
  def ddd(value, opts \\ []) do
    fun = "brasilApi.ddd"

    with {:ok, client} <- Http.client(fun, @base_url, opts),
         {:ok, value} <- capped(fun, "ddd", value),
         {:ok, key} <- form(fun, "ddd", "brasilApi.R6", Text.trim(value), ~r/\A[0-9]{2}\z/) do
      Http.record(client, "/api/ddd/v1/#{key}", {"ddd", "brasilApi.R6"}, &Reply.ddd_info(fun, &1))
    end
  end

  @doc "The national holidays of a year from 1900 to 2199, by date and then name (brasilApi.R8, R9)."
  @spec holidays(integer(), [option()]) :: {:ok, [holiday()]} | {:error, Error.t()}
  def holidays(year, opts \\ []) do
    fun = "brasilApi.holidays"

    with {:ok, client} <- Http.client(fun, @base_url, opts),
         {:ok, year} <- year_of(fun, year),
         {:ok, body} <- Http.get_json(client, "/api/feriados/v1/#{year}") do
      Http.shaped(fun, fn ->
        body
        |> Shape.list(fun, &Reply.holiday(fun, &1))
        |> Enum.sort_by(&{&1.date, &1.name})
      end)
    end
  end

  @doc "The car brands of the FIPE table, by code. The price lookup is not specified (brasilApi.R10, DEC-161)."
  @spec fipe([option()]) :: {:ok, [fipe_brand()]} | {:error, Error.t()}
  def fipe(opts \\ []) do
    fun = "brasilApi.fipe"

    with {:ok, client} <- Http.client(fun, @base_url, opts),
         {:ok, body} <- Http.get_json(client, "/api/fipe/marcas/v1") do
      Http.shaped(fun, fn ->
        body
        |> Shape.list(fun, &Reply.fipe_brand(fun, &1))
        |> Enum.sort_by(& &1.code)
      end)
    end
  end

  @doc "One book by its ISBN-10 or ISBN-13, with spaces and hyphens allowed (brasilApi.R11, R12)."
  @spec isbn(String.t(), [option()]) :: {:ok, isbn_book()} | {:error, Error.t()}
  def isbn(value, opts \\ []) do
    fun = "brasilApi.isbn"

    with {:ok, client} <- Http.client(fun, @base_url, opts),
         {:ok, value} <- capped(fun, "isbn", value),
         text =
           value
           |> Text.trim()
           |> String.replace(~r/[ -]/, ""),
         {:ok, key} <-
           form(fun, "isbn", "brasilApi.R11", text, ~r/\A([0-9]{9}[0-9Xx]|[0-9]{13})\z/),
         path = "/api/isbn/v1/#{String.upcase(key)}",
         {:ok, body} <- Http.get_json(client, path, {"isbn", "brasilApi.R11"}) do
      Http.shaped(fun, fn -> Reply.isbn_book(fun, body) end)
    end
  end

  @doc "One NCM code, with or without the dots, or nil when the nomenclature has no such code (brasilApi.R13, R14)."
  @spec ncm(String.t(), [option()]) :: {:ok, ncm_code() | nil} | {:error, Error.t()}
  def ncm(value, opts \\ []) do
    fun = "brasilApi.ncm"

    with {:ok, client} <- Http.client(fun, @base_url, opts),
         {:ok, value} <- capped(fun, "code", value),
         digits =
           value
           |> Text.trim()
           |> String.replace(".", ""),
         {:ok, key} <- form(fun, "code", "brasilApi.R13", digits, ~r/\A[0-9]{8}\z/) do
      Http.record(client, "/api/ncm/v1/#{key}", nil, &Reply.ncm_code(fun, &1))
    end
  end

  @doc "The institutions that take part in Pix, by ISPB (brasilApi.R15)."
  @spec pix_participants([option()]) :: {:ok, [pix_participant()]} | {:error, Error.t()}
  def pix_participants(opts \\ []) do
    fun = "brasilApi.pixParticipants"

    with {:ok, client} <- Http.client(fun, @base_url, opts),
         {:ok, body} <- Http.get_json(client, "/api/pix/v1/participants") do
      Http.shaped(fun, fn ->
        body
        |> Shape.list(fun, &Reply.participant(fun, &1))
        |> Enum.sort_by(& &1.ispb)
      end)
    end
  end

  @doc "Whether a `.br` domain is free to register. Case is ignored (brasilApi.R16, R17, DEC-163)."
  @spec registro_br_availability(String.t(), [option()]) ::
          {:ok, domain_availability()} | {:error, Error.t()}
  def registro_br_availability(domain, opts \\ []) do
    fun = "brasilApi.registroBrAvailability"

    with {:ok, client} <- Http.client(fun, @base_url, opts),
         {:ok, key} <- domain_of(fun, domain),
         {:ok, body} <- Http.get_json(client, "/api/registrobr/v1/#{key}") do
      Http.shaped(fun, fn -> Reply.availability(fun, body) end)
    end
  end

  @doc "The reference rates and indexes, by name (brasilApi.R18)."
  @spec rates([option()]) :: {:ok, [rate()]} | {:error, Error.t()}
  def rates(opts \\ []) do
    fun = "brasilApi.rates"

    with {:ok, client} <- Http.client(fun, @base_url, opts),
         {:ok, body} <- Http.get_json(client, "/api/taxas/v1", nil, true) do
      Http.shaped(fun, fn ->
        body
        |> Shape.list(fun, &Reply.rate(fun, &1))
        |> Enum.sort_by(& &1.name)
      end)
    end
  end

  @doc "The forecast of a CPTEC city by its city code, or nil when there is no such city (brasilApi.R19, R20, DEC-164)."
  @spec cptec(integer(), [option()]) :: {:ok, cptec_forecast() | nil} | {:error, Error.t()}
  def cptec(city_id, opts \\ []) do
    fun = "brasilApi.cptec"

    with {:ok, client} <- Http.client(fun, @base_url, opts),
         {:ok, id} <- city_id_of(fun, city_id) do
      Http.record(client, "/api/cptec/v1/clima/previsao/#{id}", nil, &Reply.forecast(fun, &1))
    end
  end

  @doc "Like `cnpj/2`, raising on error."
  @spec cnpj!(String.t(), [option()]) :: cnpj_info()
  def cnpj!(value, opts \\ []) do
    value
    |> cnpj(opts)
    |> Error.unwrap!()
  end

  @doc "Like `banks/1`, raising on error."
  @spec banks!([option()]) :: [bank()]
  def banks!(opts \\ []) do
    opts
    |> banks()
    |> Error.unwrap!()
  end

  @doc "Like `ddd/2`, raising on error."
  @spec ddd!(String.t(), [option()]) :: ddd_info() | nil
  def ddd!(value, opts \\ []) do
    value
    |> ddd(opts)
    |> Error.unwrap!()
  end

  @doc "Like `holidays/2`, raising on error."
  @spec holidays!(integer(), [option()]) :: [holiday()]
  def holidays!(year, opts \\ []) do
    year
    |> holidays(opts)
    |> Error.unwrap!()
  end

  @doc "Like `fipe/1`, raising on error."
  @spec fipe!([option()]) :: [fipe_brand()]
  def fipe!(opts \\ []) do
    opts
    |> fipe()
    |> Error.unwrap!()
  end

  @doc "Like `isbn/2`, raising on error."
  @spec isbn!(String.t(), [option()]) :: isbn_book()
  def isbn!(value, opts \\ []) do
    value
    |> isbn(opts)
    |> Error.unwrap!()
  end

  @doc "Like `ncm/2`, raising on error."
  @spec ncm!(String.t(), [option()]) :: ncm_code() | nil
  def ncm!(value, opts \\ []) do
    value
    |> ncm(opts)
    |> Error.unwrap!()
  end

  @doc "Like `pix_participants/1`, raising on error."
  @spec pix_participants!([option()]) :: [pix_participant()]
  def pix_participants!(opts \\ []) do
    opts
    |> pix_participants()
    |> Error.unwrap!()
  end

  @doc "Like `registro_br_availability/2`, raising on error."
  @spec registro_br_availability!(String.t(), [option()]) :: domain_availability()
  def registro_br_availability!(domain, opts \\ []) do
    domain
    |> registro_br_availability(opts)
    |> Error.unwrap!()
  end

  @doc "Like `rates/1`, raising on error."
  @spec rates!([option()]) :: [rate()]
  def rates!(opts \\ []) do
    opts
    |> rates()
    |> Error.unwrap!()
  end

  @doc "Like `cptec/2`, raising on error."
  @spec cptec!(integer(), [option()]) :: cptec_forecast() | nil
  def cptec!(city_id, opts \\ []) do
    city_id
    |> cptec(opts)
    |> Error.unwrap!()
  end

  # The value when it has the form the rule gives, else invalid_argument before any request.
  defp form(fun, field, rule, text, form) do
    if Regex.match?(form, text), do: {:ok, text}, else: invalid(fun, field, rule)
  end

  defp invalid(fun, field, rule),
    do: {:error, Error.bad_argument(fun, field, rule, "#{fun}: #{field} is not valid")}

  # The year, from 1900 to 2199 (brasilApi.R8).
  defp year_of(_fun, year) when is_integer(year) and year in 1900..2199, do: {:ok, year}
  defp year_of(fun, _year), do: invalid(fun, "year", "brasilApi.R8")

  # The CPTEC city code, a whole number from 1 to 2^53 - 1 (brasilApi.R19).
  defp city_id_of(_fun, id) when is_integer(id) and id >= 1 and id <= @max_safe, do: {:ok, id}
  defp city_id_of(fun, _id), do: invalid(fun, "cityId", "brasilApi.R19")

  # The domain in lower case ASCII, one or more labels and `.br`, at most 253 bytes (brasilApi.R16).
  defp domain_of(fun, value) do
    with {:ok, value} <- capped(fun, "domain", value) do
      text =
        value
        |> Text.trim()
        |> String.downcase(:ascii)

      if byte_size(text) <= 253 and
           Regex.match?(~r/\A([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+br\z/, text),
         do: {:ok, text},
         else: invalid(fun, "domain", "brasilApi.R16")
    end
  end

  # C-NORM-8: over 256 code points, counted before trim, is invalid_argument before any other check.
  defp capped(fun, field, value) do
    if Text.over_cap?(value),
      do:
        {:error,
         Error.bad_argument(fun, field, "C-NORM-8", "#{fun}: #{field} is over 256 code points")},
      else: {:ok, value}
  end
end
