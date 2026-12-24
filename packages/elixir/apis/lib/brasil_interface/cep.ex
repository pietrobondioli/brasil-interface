# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Cep do
  @moduledoc """
  Brazilian addresses by CEP, from ViaCEP or BrasilAPI, and the ViaCEP search by UF, city and street
  (cep.R9 to R28). Only the fields both providers give are read (DEC-159). Neither provider is a source
  of rules (DEC-53), and the library does not scan CEPs (cep.R15).

  `provider` (`:viaCep`, the default, or `:brasilApi`) is an option of `get_address_info`. `base_url`,
  `timeout` (milliseconds) and `user_agent` are the client options (C-NET-5), and the base URL of the
  provider is the default for `base_url`.
  """

  alias BrasilInterface.Apis.Error
  alias BrasilInterface.Apis.Http
  alias BrasilInterface.Apis.Shape
  alias BrasilInterface.Apis.Text

  @via_cep "https://viacep.com.br"
  @brasil_api "https://brasilapi.com.br"

  defmodule Address do
    @moduledoc "A Brazilian address (cep.R24). Empty text where the provider has no value."
    defstruct [:cep, :uf, :city, :neighborhood, :street]

    @type t :: %__MODULE__{
            cep: String.t(),
            uf: String.t(),
            city: String.t(),
            neighborhood: String.t(),
            street: String.t()
          }
  end

  @typedoc "A Brazilian address (cep.R24). Empty text where the provider has no value."
  @type address :: Address.t()

  @typedoc "The provider of `get_address_info/2` (cep.R23)."
  @type provider :: :viaCep | :brasilApi

  @typedoc "A client option (C-NET-5), or the provider of `get_address_info/2`."
  @type option :: BrasilInterface.Apis.option() | {:provider, provider()}

  @doc """
  The address of a CEP, from 8 digits with or without `.`, `-` and spaces, or nil when the provider
  does not have it (cep.R9, R11, R23, R26, R27). ViaCEP gives an exact answer; BrasilAPI's 404 also
  covers an outage, so `:brasilApi` can say none for a CEP it could not reach (DEC-160).
  """
  @spec get_address_info(String.t(), [option()]) :: {:ok, address() | nil} | {:error, Error.t()}
  def get_address_info(cep, opts \\ []) do
    fun = "cep.getAddressInfo"

    with {:ok, provider, rest} <- provider_of(fun, opts),
         {:ok, client} <- Http.client(fun, base_url(provider), rest),
         {:ok, key} <- cep_key(fun, cep) do
      lookup(provider, client, fun, key)
    end
  end

  @doc """
  The addresses of a UF, city and street search on ViaCEP, at most 50, in the order of the reply.
  City and street need at least 3 characters (cep.R13, R14, R28).
  """
  @spec get_info_by_address(String.t(), String.t(), String.t(), [BrasilInterface.Apis.option()]) ::
          {:ok, [address()]} | {:error, Error.t()}
  def get_info_by_address(uf, city, street, opts \\ []) do
    fun = "cep.getInfoByAddress"

    with {:ok, client} <- Http.client(fun, @via_cep, opts),
         {:ok, state} <- Text.uf(fun, uf),
         {:ok, town} <- term_of(fun, "city", city),
         {:ok, road} <- term_of(fun, "street", street),
         path = "/ws/#{state}/#{encode(town)}/#{encode(road)}/json/",
         {:ok, body} <- Http.get_json(client, path) do
      Http.shaped(fun, fn -> Shape.list(body, fun, &via_address(fun, &1)) end)
    end
  end

  @doc "Like `get_address_info/2`, raising on error."
  @spec get_address_info!(String.t(), [option()]) :: address() | nil
  def get_address_info!(cep, opts \\ []) do
    cep
    |> get_address_info(opts)
    |> Error.unwrap!()
  end

  @doc "Like `get_info_by_address/4`, raising on error."
  @spec get_info_by_address!(String.t(), String.t(), String.t(), [BrasilInterface.Apis.option()]) ::
          [address()]
  def get_info_by_address!(uf, city, street, opts \\ []) do
    uf
    |> get_info_by_address(city, street, opts)
    |> Error.unwrap!()
  end

  # The provider and the options left for the client. A keyword list is split here; any other value is
  # left for the client, which refuses it as invalid_argument (C-OPT-1).
  defp provider_of(fun, opts) do
    if Keyword.keyword?(opts) do
      case Keyword.pop(opts, :provider) do
        {nil, rest} -> {:ok, :viaCep, rest}
        {provider, rest} when provider in [:viaCep, :brasilApi] -> {:ok, provider, rest}
        _other -> {:error, provider_error(fun)}
      end
    else
      {:ok, :viaCep, opts}
    end
  end

  defp provider_error(fun),
    do:
      Error.bad_argument(
        fun,
        "provider",
        "C-OPT-2",
        "#{fun}: provider is not viaCep or brasilApi"
      )

  defp base_url(:viaCep), do: @via_cep
  defp base_url(:brasilApi), do: @brasil_api

  # The CEP without its separators, 8 ASCII digits, or invalid_input before any request. Over 256
  # code points is R1; a symbol is R2, a letter R3, and any other wrong shape R1 (cep.R1 to R3).
  defp cep_key(fun, value) do
    cond do
      Text.over_cap?(value) ->
        {:error, Error.bad_input(fun, "cep", "cep.R1", "#{fun}: cep is over 256 code points")}

      not is_binary(value) or not String.valid?(value) ->
        {:error, Error.bad_input(fun, "cep", "C-NORM-1", "#{fun}: cep is not valid text")}

      true ->
        key =
          value
          |> Text.trim()
          |> String.replace(~r/[.\- ]/, "")

        cond do
          Regex.match?(~r/\A[0-9]{8}\z/, key) ->
            {:ok, key}

          Regex.match?(~r/[^A-Za-z0-9]/, key) ->
            {:error, Error.bad_input(fun, "cep", "cep.R2", "#{fun}: cep has a symbol")}

          Regex.match?(~r/[A-Za-z]/, key) ->
            {:error, Error.bad_input(fun, "cep", "cep.R3", "#{fun}: cep has a letter")}

          true ->
            {:error, Error.bad_input(fun, "cep", "cep.R1", "#{fun}: cep is not 8 digits")}
        end
    end
  end

  defp lookup(:brasilApi, client, fun, key),
    do: Http.record(client, "/api/cep/v2/#{key}", nil, &brasil_address(fun, &1))

  defp lookup(:viaCep, client, fun, key) do
    with {:ok, body} <- Http.get_json(client, "/ws/#{key}/json/") do
      found(fun, body)
    end
  end

  # ViaCEP answers 200 with `erro` set when it does not have the CEP (cep.R26).
  defp found(_fun, %{"erro" => erro}) when erro in ["true", true], do: {:ok, nil}
  defp found(fun, body), do: Http.shaped(fun, fn -> via_address(fun, body) end)

  # cep.R25, BrasilAPI: `state` is the UF.
  defp brasil_address(fun, body) do
    raw = Shape.object(fun, body)

    %Address{
      cep: digits_of(fun, Shape.text(fun, raw, "cep")),
      uf: Shape.text(fun, raw, "state"),
      city: Shape.text(fun, raw, "city"),
      neighborhood: Shape.text(fun, raw, "neighborhood"),
      street: Shape.text(fun, raw, "street")
    }
  end

  # cep.R25, ViaCEP: the first hyphen goes, and the fields have their Portuguese names.
  defp via_address(fun, body) do
    raw = Shape.object(fun, body)
    cep = Shape.text(fun, raw, "cep")

    %Address{
      cep: digits_of(fun, String.replace(cep, "-", "", global: false)),
      uf: Shape.text(fun, raw, "uf"),
      city: Shape.text(fun, raw, "localidade"),
      neighborhood: Shape.text(fun, raw, "bairro"),
      street: Shape.text(fun, raw, "logradouro")
    }
  end

  defp digits_of(fun, value) do
    if Regex.match?(~r/\A[0-9]{8}\z/, value), do: value, else: raise(Shape.mismatch(fun))
  end

  # A city or street once trimmed: at least 3 characters, valid UTF-8 (cep.R13). Else invalid_input.
  # Over 256 code points is invalid_input too, under cep.R13, before the trim (DEC-345).
  defp term_of(fun, field, value) do
    cond do
      Text.over_cap?(value) ->
        {:error,
         Error.bad_input(fun, field, "cep.R13", "#{fun}: #{field} is over 256 code points")}

      not is_binary(value) or not String.valid?(value) ->
        {:error, Error.bad_input(fun, field, "C-NORM-1", "#{fun}: #{field} is not valid text")}

      true ->
        trimmed = Text.trim(value)

        if length(String.codepoints(trimmed)) < 3 do
          {:error,
           Error.bad_input(fun, field, "cep.R13", "#{fun}: #{field} has fewer than 3 characters")}
        else
          {:ok, trimmed}
        end
    end
  end

  defp encode(term), do: URI.encode(term, &URI.char_unreserved?/1)
end
