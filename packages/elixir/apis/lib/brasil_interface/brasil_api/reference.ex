# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.BrasilApi.Reference do
  @moduledoc """
  The reference records of BrasilAPI: areas, holidays, FIPE brands, rates, books, NCM codes and CPTEC
  forecasts (brasilApi.R7, R9, R10, R12, R14, R18, R20). Each struct sits next to its reader. A reply
  outside the shape the rule gives raises `upstream` (C-ERR-2), and `Http.shaped/2` gives it back.
  """

  alias BrasilInterface.Apis.Shape

  defmodule DddInfo do
    @moduledoc "The state and the cities of an area code (brasilApi.R7)."
    defstruct [:state, :cities]

    @type t :: %__MODULE__{state: String.t(), cities: [String.t()]}

    # brasilApi.R7
    @spec read(String.t(), map()) :: t()
    def read(fun, body) do
      raw = Shape.object(fun, body)
      %__MODULE__{state: Shape.text(fun, raw, "state"), cities: Shape.texts(fun, raw, "cities")}
    end
  end

  defmodule Holiday do
    @moduledoc "A national holiday (brasilApi.R9)."
    defstruct [:date, :name, :category]

    @type t :: %__MODULE__{date: String.t(), name: String.t(), category: String.t()}

    # brasilApi.R9
    @spec read(String.t(), map()) :: t()
    def read(fun, raw) do
      %__MODULE__{
        date: Shape.text(fun, raw, "date"),
        name: Shape.text(fun, raw, "name"),
        category: Shape.text(fun, raw, "type")
      }
    end
  end

  defmodule FipeBrand do
    @moduledoc "A car brand of the FIPE table (brasilApi.R10)."
    defstruct [:code, :name]

    @type t :: %__MODULE__{code: String.t(), name: String.t()}

    # brasilApi.R10
    @spec read(String.t(), map()) :: t()
    def read(fun, raw) do
      %__MODULE__{code: Shape.text(fun, raw, "valor"), name: Shape.text(fun, raw, "nome")}
    end
  end

  defmodule Rate do
    @moduledoc "A reference rate or index (brasilApi.R18). `value` is decimal text, e.g. `\"13.75\"`."
    defstruct [:name, :value]

    @type t :: %__MODULE__{name: String.t(), value: String.t()}

    # brasilApi.R18
    @spec read(String.t(), map()) :: t()
    def read(fun, raw) do
      %__MODULE__{name: Shape.text(fun, raw, "nome"), value: Shape.decimal(fun, raw, "valor")}
    end
  end

  defmodule IsbnBook do
    @moduledoc "A book, by its ISBN-13 (brasilApi.R12)."
    defstruct [:isbn, :title, :subtitle, :authors, :publisher, :year]

    @type t :: %__MODULE__{
            isbn: String.t(),
            title: String.t(),
            subtitle: String.t() | nil,
            authors: [String.t()],
            publisher: String.t() | nil,
            year: integer() | nil
          }

    # brasilApi.R12
    @spec read(String.t(), map()) :: t()
    def read(fun, body) do
      raw = Shape.object(fun, body)

      %__MODULE__{
        isbn: Shape.digits(fun, Shape.text(fun, raw, "isbn"), 13),
        title: Shape.text(fun, raw, "title"),
        subtitle: Shape.optional_text(fun, raw, "subtitle"),
        authors: Shape.texts(fun, raw, "authors"),
        publisher: Shape.optional_text(fun, raw, "publisher"),
        year: Shape.optional_int(fun, raw, "year")
      }
    end
  end

  defmodule NcmCode do
    @moduledoc "An NCM code, with its validity (brasilApi.R14). `end_date` is 9999-12-31 when it has no end."
    defstruct [:code, :description, :start_date, :end_date]

    @type t :: %__MODULE__{
            code: String.t(),
            description: String.t(),
            start_date: String.t(),
            end_date: String.t()
          }

    # brasilApi.R14, with the dots of the code removed.
    @spec read(String.t(), map()) :: t()
    def read(fun, body) do
      raw = Shape.object(fun, body)

      %__MODULE__{
        code: Shape.digits(fun, String.replace(Shape.text(fun, raw, "codigo"), ".", ""), 8),
        description: Shape.text(fun, raw, "descricao"),
        start_date: Shape.text(fun, raw, "data_inicio"),
        end_date: Shape.text(fun, raw, "data_fim")
      }
    end
  end

  defmodule CptecDay do
    @moduledoc "One day of a CPTEC forecast (brasilApi.R20)."
    defstruct [:date, :condition, :min, :max]

    @type t :: %__MODULE__{
            date: String.t(),
            condition: String.t(),
            min: integer() | nil,
            max: integer() | nil
          }

    # brasilApi.R20
    @spec read(String.t(), map()) :: t()
    def read(fun, raw) do
      %__MODULE__{
        date: Shape.text(fun, raw, "data"),
        condition: Shape.text(fun, raw, "condicao_desc"),
        min: Shape.optional_int(fun, raw, "min"),
        max: Shape.optional_int(fun, raw, "max")
      }
    end
  end

  defmodule CptecForecast do
    @moduledoc "The forecast of a CPTEC city (brasilApi.R20). `days` are in the order of the reply."
    defstruct [:city, :state, :updated_on, :days]

    @type t :: %__MODULE__{
            city: String.t(),
            state: String.t(),
            updated_on: String.t(),
            days: [CptecDay.t()]
          }

    # brasilApi.R20
    @spec read(String.t(), map()) :: t()
    def read(fun, body) do
      raw = Shape.object(fun, body)
      days = Shape.list(raw["clima"], fun, &CptecDay.read(fun, &1))

      %__MODULE__{
        city: Shape.text(fun, raw, "cidade"),
        state: Shape.text(fun, raw, "estado"),
        updated_on: Shape.text(fun, raw, "atualizado_em"),
        days: days
      }
    end
  end

  @type ddd_info :: DddInfo.t()
  @type holiday :: Holiday.t()
  @type fipe_brand :: FipeBrand.t()
  @type rate :: Rate.t()
  @type isbn_book :: IsbnBook.t()
  @type ncm_code :: NcmCode.t()
  @type cptec_day :: CptecDay.t()
  @type cptec_forecast :: CptecForecast.t()

  defdelegate ddd_info(fun, body), to: DddInfo, as: :read
  defdelegate holiday(fun, body), to: Holiday, as: :read
  defdelegate fipe_brand(fun, body), to: FipeBrand, as: :read
  defdelegate rate(fun, body), to: Rate, as: :read
  defdelegate isbn_book(fun, body), to: IsbnBook, as: :read
  defdelegate ncm_code(fun, body), to: NcmCode, as: :read
  defdelegate cptec_forecast(fun, body), to: CptecForecast, as: :read
end
