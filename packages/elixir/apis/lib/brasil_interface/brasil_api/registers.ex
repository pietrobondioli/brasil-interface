# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.BrasilApi.Registers do
  @moduledoc """
  The company register, bank, Pix participant and `.br` domain records of BrasilAPI (brasilApi.R4,
  R5, R15, R17). Each struct sits next to its reader. A reply outside the shape the rule gives raises
  `upstream` (C-ERR-2), and `Http.shaped/2` gives it back.
  """

  alias BrasilInterface.Apis.Shape

  defmodule CnpjInfo do
    @moduledoc "A company in the CNPJ register (brasilApi.R4). `opened_on` is an ISO date or nil."
    defstruct [:cnpj, :legal_name, :trade_name, :status, :opened_on, :city, :uf, :zip_code]

    @type t :: %__MODULE__{
            cnpj: String.t(),
            legal_name: String.t(),
            trade_name: String.t(),
            status: String.t(),
            opened_on: String.t() | nil,
            city: String.t(),
            uf: String.t(),
            zip_code: String.t()
          }

    # brasilApi.R4
    @spec read(String.t(), map()) :: t()
    def read(fun, body) do
      raw = Shape.object(fun, body)

      %__MODULE__{
        cnpj: Shape.text(fun, raw, "cnpj"),
        legal_name: Shape.text(fun, raw, "razao_social"),
        trade_name: Shape.text(fun, raw, "nome_fantasia"),
        status: Shape.text(fun, raw, "descricao_situacao_cadastral"),
        opened_on: Shape.optional_text(fun, raw, "data_inicio_atividade"),
        city: Shape.text(fun, raw, "municipio"),
        uf: Shape.text(fun, raw, "uf"),
        zip_code: Shape.digits(fun, Shape.text(fun, raw, "cep"), 8)
      }
    end
  end

  defmodule Bank do
    @moduledoc "A bank or payment institution (brasilApi.R5). `code` is nil when it has no COMPE code."
    defstruct [:ispb, :name, :code, :full_name]

    @type t :: %__MODULE__{
            ispb: String.t(),
            name: String.t(),
            code: integer() | nil,
            full_name: String.t()
          }

    # brasilApi.R5
    @spec read(String.t(), map()) :: t()
    def read(fun, raw) do
      %__MODULE__{
        ispb: Shape.text(fun, raw, "ispb"),
        name: Shape.text(fun, raw, "name"),
        code: Shape.optional_int(fun, raw, "code"),
        full_name: Shape.text(fun, raw, "fullName")
      }
    end
  end

  defmodule PixParticipant do
    @moduledoc "An institution that takes part in Pix (brasilApi.R15)."
    defstruct [:ispb, :name, :short_name, :modality, :participation_type, :started_on]

    @type t :: %__MODULE__{
            ispb: String.t(),
            name: String.t(),
            short_name: String.t(),
            modality: String.t(),
            participation_type: String.t(),
            started_on: String.t() | nil
          }

    # brasilApi.R15
    @spec read(String.t(), map()) :: t()
    def read(fun, raw) do
      %__MODULE__{
        ispb: Shape.text(fun, raw, "ispb"),
        name: Shape.text(fun, raw, "nome"),
        short_name: Shape.text(fun, raw, "nome_reduzido"),
        modality: Shape.text(fun, raw, "modalidade_participacao"),
        participation_type: Shape.text(fun, raw, "tipo_participacao"),
        started_on: Shape.optional_text(fun, raw, "inicio_operacao")
      }
    end
  end

  defmodule DomainAvailability do
    @moduledoc "Whether a `.br` domain is free to register (brasilApi.R17). Not RDAP (DEC-66)."
    defstruct [:domain, :available]

    @type t :: %__MODULE__{domain: String.t(), available: boolean()}

    # brasilApi.R17. Only the three statuses the service gives are read.
    @spec read(String.t(), map()) :: t()
    def read(fun, body) do
      raw = Shape.object(fun, body)

      available =
        case Shape.text(fun, raw, "status") do
          "AVAILABLE" -> true
          status when status in ["REGISTERED", "UNAVAILABLE"] -> false
          _other -> raise Shape.mismatch(fun)
        end

      %__MODULE__{domain: Shape.text(fun, raw, "fqdn"), available: available}
    end
  end

  @type cnpj_info :: CnpjInfo.t()
  @type bank :: Bank.t()
  @type pix_participant :: PixParticipant.t()
  @type domain_availability :: DomainAvailability.t()

  defdelegate cnpj_info(fun, body), to: CnpjInfo, as: :read
  defdelegate bank(fun, body), to: Bank, as: :read
  defdelegate pix_participant(fun, body), to: PixParticipant, as: :read
  defdelegate domain_availability(fun, body), to: DomainAvailability, as: :read
end
