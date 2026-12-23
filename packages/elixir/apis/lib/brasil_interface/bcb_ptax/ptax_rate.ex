# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.BcbPtax.PtaxRate do
  @moduledoc "The closing PTAX rate of one currency on one day (bcbPtax.R4). `buy` and `sell` are decimal text."

  alias BrasilInterface.Apis.Shape

  defstruct [:date, :currency, :buy, :sell]

  @type t :: %__MODULE__{
          date: String.t(),
          currency: String.t(),
          buy: String.t(),
          sell: String.t()
        }

  @closing "Fechamento PTAX"

  # The rate from the reply, or nil when there is no closing bulletin (R5).
  @spec from_reply(String.t(), term(), String.t(), String.t()) :: t() | nil
  def from_reply(fun, body, code, date) do
    case closing(fun, body) do
      nil ->
        nil

      row ->
        %__MODULE__{
          date: date,
          currency: code,
          buy: Shape.decimal(fun, row, "cotacaoCompra"),
          sell: Shape.decimal(fun, row, "cotacaoVenda")
        }
    end
  end

  # The closing bulletin with the latest dataHoraCotacao, by text (R4). Every row needs both
  # texts. The first of equal times wins.
  defp closing(fun, body) do
    rows =
      fun
      |> Shape.object(body)
      |> Map.get("value")
      |> Shape.list(fun, & &1)

    tagged =
      for row <- rows,
          do: {Shape.text(fun, row, "tipoBoletim"), Shape.text(fun, row, "dataHoraCotacao"), row}

    case for({bulletin, time, row} <- tagged, bulletin == @closing, do: {time, row}) do
      [] ->
        nil

      closings ->
        {_time, row} = Enum.max_by(closings, &elem(&1, 0))
        row
    end
  end
end
