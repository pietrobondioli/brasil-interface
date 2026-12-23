# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.BrasilApi.Reply do
  @moduledoc false
  # The records of the BrasilAPI replies: each reader gives the map its rule names (brasilApi.R4 to R20).
  # A reply outside the shape the rule gives raises `upstream` (C-ERR-2), and Http.shaped/2 gives it back.

  alias BrasilInterface.Apis.Shape
  alias BrasilInterface.BrasilApi

  # brasilApi.R4
  @spec cnpj_info(String.t(), map()) :: BrasilApi.cnpj_info()
  def cnpj_info(fun, body) do
    raw = Shape.object(fun, body)

    %{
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

  # brasilApi.R5
  @spec bank(String.t(), map()) :: BrasilApi.bank()
  def bank(fun, raw) do
    %{
      ispb: Shape.text(fun, raw, "ispb"),
      name: Shape.text(fun, raw, "name"),
      code: Shape.optional_int(fun, raw, "code"),
      full_name: Shape.text(fun, raw, "fullName")
    }
  end

  # brasilApi.R7
  @spec ddd_info(String.t(), map()) :: BrasilApi.ddd_info()
  def ddd_info(fun, body) do
    raw = Shape.object(fun, body)
    %{state: Shape.text(fun, raw, "state"), cities: Shape.texts(fun, raw, "cities")}
  end

  # brasilApi.R9
  @spec holiday(String.t(), map()) :: BrasilApi.holiday()
  def holiday(fun, raw) do
    %{
      date: Shape.text(fun, raw, "date"),
      name: Shape.text(fun, raw, "name"),
      category: Shape.text(fun, raw, "type")
    }
  end

  # brasilApi.R10
  @spec fipe_brand(String.t(), map()) :: BrasilApi.fipe_brand()
  def fipe_brand(fun, raw) do
    %{code: Shape.text(fun, raw, "valor"), name: Shape.text(fun, raw, "nome")}
  end

  # brasilApi.R12
  @spec isbn_book(String.t(), map()) :: BrasilApi.isbn_book()
  def isbn_book(fun, body) do
    raw = Shape.object(fun, body)

    %{
      isbn: Shape.digits(fun, Shape.text(fun, raw, "isbn"), 13),
      title: Shape.text(fun, raw, "title"),
      subtitle: Shape.optional_text(fun, raw, "subtitle"),
      authors: Shape.texts(fun, raw, "authors"),
      publisher: Shape.optional_text(fun, raw, "publisher"),
      year: Shape.optional_int(fun, raw, "year")
    }
  end

  # brasilApi.R14, with the dots of the code removed.
  @spec ncm_code(String.t(), map()) :: BrasilApi.ncm_code()
  def ncm_code(fun, body) do
    raw = Shape.object(fun, body)

    %{
      code: Shape.digits(fun, String.replace(Shape.text(fun, raw, "codigo"), ".", ""), 8),
      description: Shape.text(fun, raw, "descricao"),
      start_date: Shape.text(fun, raw, "data_inicio"),
      end_date: Shape.text(fun, raw, "data_fim")
    }
  end

  # brasilApi.R15
  @spec participant(String.t(), map()) :: BrasilApi.pix_participant()
  def participant(fun, raw) do
    %{
      ispb: Shape.text(fun, raw, "ispb"),
      name: Shape.text(fun, raw, "nome"),
      short_name: Shape.text(fun, raw, "nome_reduzido"),
      modality: Shape.text(fun, raw, "modalidade_participacao"),
      participation_type: Shape.text(fun, raw, "tipo_participacao"),
      started_on: Shape.optional_text(fun, raw, "inicio_operacao")
    }
  end

  # brasilApi.R17. Only the three statuses the service gives are read.
  @spec availability(String.t(), map()) :: BrasilApi.domain_availability()
  def availability(fun, body) do
    raw = Shape.object(fun, body)

    available =
      case Shape.text(fun, raw, "status") do
        "AVAILABLE" -> true
        status when status in ["REGISTERED", "UNAVAILABLE"] -> false
        _other -> raise Shape.mismatch(fun)
      end

    %{domain: Shape.text(fun, raw, "fqdn"), available: available}
  end

  # brasilApi.R18
  @spec rate(String.t(), map()) :: BrasilApi.rate()
  def rate(fun, raw) do
    %{name: Shape.text(fun, raw, "nome"), value: Shape.decimal(fun, raw, "valor")}
  end

  # brasilApi.R20
  @spec forecast(String.t(), map()) :: BrasilApi.cptec_forecast()
  def forecast(fun, body) do
    raw = Shape.object(fun, body)
    clima = Map.get(raw, "clima")
    days = Shape.list(clima, fun, &day(fun, &1))

    %{
      city: Shape.text(fun, raw, "cidade"),
      state: Shape.text(fun, raw, "estado"),
      updated_on: Shape.text(fun, raw, "atualizado_em"),
      days: days
    }
  end

  @spec day(String.t(), map()) :: BrasilApi.cptec_day()
  def day(fun, raw) do
    %{
      date: Shape.text(fun, raw, "data"),
      condition: Shape.text(fun, raw, "condicao_desc"),
      min: Shape.optional_int(fun, raw, "min"),
      max: Shape.optional_int(fun, raw, "max")
    }
  end
end
