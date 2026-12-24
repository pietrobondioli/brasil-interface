# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Ibge do
  @moduledoc """
  IBGE localities and CNAE subclasses (ibge.R1 to R12). Each call is a GET to the IBGE API:
  `base_url`, `timeout` (milliseconds) and `user_agent` are the client options (C-NET-5).

  A code IBGE does not know is `nil`, not an error, when the API says so (C-NULL-1).
  """

  alias BrasilInterface.Apis.Error
  alias BrasilInterface.Apis.Http
  alias BrasilInterface.Apis.Shape
  alias BrasilInterface.Apis.Text

  defmodule Region do
    @moduledoc "A region of Brazil (ibge.R3)."
    @enforce_keys [:ibge_code, :code, :name]
    defstruct [:ibge_code, :code, :name]

    @type t :: %__MODULE__{ibge_code: String.t(), code: String.t(), name: String.t()}
  end

  defmodule State do
    @moduledoc "A UF with its region (ibge.R2)."
    @enforce_keys [:ibge_code, :uf, :name, :region]
    defstruct [:ibge_code, :uf, :name, :region]

    @type t :: %__MODULE__{
            ibge_code: String.t(),
            uf: String.t(),
            name: String.t(),
            region: Region.t()
          }
  end

  defmodule Municipality do
    @moduledoc "A municipality by its IBGE code (ibge.R4, R5)."
    @enforce_keys [:ibge_code, :name, :uf]
    defstruct [:ibge_code, :name, :uf]

    @type t :: %__MODULE__{ibge_code: String.t(), name: String.t(), uf: String.t()}
  end

  defmodule CnaeSubclass do
    @moduledoc "A CNAE subclass (ibge.R6)."
    @enforce_keys [:code, :description, :class_code, :observations]
    defstruct [:code, :description, :class_code, :observations]

    @type t :: %__MODULE__{
            code: String.t(),
            description: String.t(),
            class_code: String.t(),
            observations: [String.t()]
          }
  end

  @base_url "https://servicodados.ibge.gov.br"

  @typedoc "A client option, shared by every network function (C-NET-5)."
  @type option :: {:base_url, String.t()} | {:timeout, number()} | {:user_agent, String.t()}

  @doc "The 27 states and their regions, by UF."
  @spec list_states([option()]) :: {:ok, [State.t()]} | {:error, Error.t()}
  def list_states(opts \\ []) do
    fun = "ibge.listStates"

    with {:ok, client} <- Http.client(fun, @base_url, opts),
         {:ok, body} <- Http.get_json(client, "/api/v1/localidades/estados") do
      Http.shaped(fun, fn ->
        body
        |> Shape.list(fun, &state(fun, &1))
        |> Enum.sort_by(& &1.uf)
      end)
    end
  end

  @doc "The five regions, by code."
  @spec list_regions([option()]) :: {:ok, [Region.t()]} | {:error, Error.t()}
  def list_regions(opts \\ []) do
    fun = "ibge.listRegions"

    with {:ok, client} <- Http.client(fun, @base_url, opts),
         {:ok, body} <- Http.get_json(client, "/api/v1/localidades/regioes") do
      Http.shaped(fun, fn ->
        body
        |> Shape.list(fun, &region(fun, &1))
        |> Enum.sort_by(& &1.code)
      end)
    end
  end

  @doc "The municipalities of a UF, by IBGE code."
  @spec list_municipalities(String.t(), [option()]) ::
          {:ok, [Municipality.t()]} | {:error, Error.t()}
  def list_municipalities(uf, opts \\ []) do
    fun = "ibge.listMunicipalities"

    with {:ok, client} <- Http.client(fun, @base_url, opts),
         {:ok, uf} <- Text.uf(fun, uf),
         {:ok, body} <- Http.get_json(client, "/api/v1/localidades/estados/#{uf}/municipios") do
      Http.shaped(fun, fn ->
        body
        |> Shape.list(fun, &municipality(fun, &1))
        |> Enum.sort_by(& &1.ibge_code)
      end)
    end
  end

  @doc "A municipality by its 7-digit IBGE code, or nil when IBGE has none with that code (ibge.R4)."
  @spec get_municipality(String.t(), [option()]) ::
          {:ok, Municipality.t() | nil} | {:error, Error.t()}
  def get_municipality(code, opts \\ []) do
    fun = "ibge.getMunicipality"

    with {:ok, client} <- Http.client(fun, @base_url, opts),
         {:ok, code} <- code_arg(fun, code),
         {:ok, body} <- Http.get_json(client, "/api/v1/localidades/municipios/#{code}") do
      Http.shaped(fun, fn -> one(fun, body, &municipality(fun, &1)) end)
    end
  end

  @doc "A CNAE subclass by its 7-digit code, or nil when IBGE has none with that code (ibge.R6)."
  @spec get_cnae(String.t(), [option()]) ::
          {:ok, CnaeSubclass.t() | nil} | {:error, Error.t()}
  def get_cnae(code, opts \\ []) do
    fun = "ibge.getCnae"

    with {:ok, client} <- Http.client(fun, @base_url, opts),
         {:ok, code} <- code_arg(fun, code),
         {:ok, body} <- Http.get_json(client, "/api/v2/cnae/subclasses/#{code}") do
      Http.shaped(fun, fn -> one(fun, body, &cnae(fun, &1)) end)
    end
  end

  @doc "Like `list_states/1`, raising on error."
  @spec list_states!([option()]) :: [State.t()]
  def list_states!(opts \\ []) do
    opts
    |> list_states()
    |> Error.unwrap!()
  end

  @doc "Like `list_regions/1`, raising on error."
  @spec list_regions!([option()]) :: [Region.t()]
  def list_regions!(opts \\ []) do
    opts
    |> list_regions()
    |> Error.unwrap!()
  end

  @doc "Like `list_municipalities/2`, raising on error."
  @spec list_municipalities!(String.t(), [option()]) :: [Municipality.t()]
  def list_municipalities!(uf, opts \\ []) do
    uf
    |> list_municipalities(opts)
    |> Error.unwrap!()
  end

  @doc "Like `get_municipality/2`, raising on error."
  @spec get_municipality!(String.t(), [option()]) :: Municipality.t() | nil
  def get_municipality!(code, opts \\ []) do
    code
    |> get_municipality(opts)
    |> Error.unwrap!()
  end

  @doc "Like `get_cnae/2`, raising on error."
  @spec get_cnae!(String.t(), [option()]) :: CnaeSubclass.t() | nil
  def get_cnae!(code, opts \\ []) do
    code
    |> get_cnae(opts)
    |> Error.unwrap!()
  end

  # A record, or nil for the empty list the API gives for an unknown code (ibge.R11).
  defp one(_fun, [], _read), do: nil

  defp one(fun, body, read) do
    object = Shape.object(fun, body)
    read.(object)
  end

  defp region(fun, raw) do
    %Region{
      ibge_code: Shape.id(fun, raw, "id"),
      code: Shape.text(fun, raw, "sigla"),
      name: Shape.text(fun, raw, "nome")
    }
  end

  defp state(fun, raw) do
    %State{
      ibge_code: Shape.id(fun, raw, "id"),
      uf: Shape.text(fun, raw, "sigla"),
      name: Shape.text(fun, raw, "nome"),
      region: region(fun, Shape.object(fun, raw["regiao"]))
    }
  end

  # The UF is read under `regiao-imediata`: `microrregiao` is null for some municipalities (ibge.R8).
  defp municipality(fun, raw) do
    intermediate = Shape.nested(fun, raw, "regiao-imediata")
    intermediary = Shape.nested(fun, intermediate, "regiao-intermediaria")
    uf = Shape.nested(fun, intermediary, "UF")

    %Municipality{
      ibge_code: Shape.id(fun, raw, "id"),
      name: Shape.text(fun, raw, "nome"),
      uf: Shape.text(fun, uf, "sigla")
    }
  end

  defp cnae(fun, raw) do
    %CnaeSubclass{
      code: Shape.id(fun, raw, "id"),
      description: Shape.text(fun, raw, "descricao"),
      class_code: Shape.id(fun, Shape.object(fun, raw["classe"]), "id"),
      observations: Shape.texts(fun, raw, "observacoes")
    }
  end

  # A code of seven ASCII digits, or invalid_argument (ibge.R2). Over 256 code points is invalid_argument
  # (ibge.R2), and not text or not UTF-8 is invalid_input, both before any other check (DEC-342, DEC-345).
  defp code_arg(function, value) do
    cond do
      Text.over_cap?(value) ->
        {:error,
         Error.bad_argument(
           function,
           "code",
           "ibge.R2",
           "#{function}: code is over 256 code points"
         )}

      not is_binary(value) or not String.valid?(value) ->
        {:error,
         Error.bad_input(function, "code", "C-NORM-1", "#{function}: code is not valid text")}

      true ->
        code =
          value
          |> Text.trim()
          |> String.replace(" ", "")

        if String.match?(code, ~r/\A[0-9]{7}\z/),
          do: {:ok, code},
          else:
            {:error,
             Error.bad_argument(function, "code", "ibge.R2", "#{function}: code is not 7 digits")}
    end
  end
end
