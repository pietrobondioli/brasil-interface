# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Cst do
  @moduledoc """
  ICMS CST: an origin digit from Table A (0 to 8) followed by a Table B code in force (cst.R1 to cst.R5).

  Spaces are removed anywhere (cst.R2, C-NORM-3). The codes revoked by the law are not in Table B.
  """

  alias BrasilInterface.Normalise

  @shape ~r/\A[0-8](?:00|02|10|15|20|30|40|41|50|51|53|60|61|70|90)\z/

  @doc "Whether `value` is an ICMS CST in force (cst.R5). A bad value gives `false`, never a raise."
  @spec valid?(String.t()) :: boolean()
  def valid?(value) do
    case Normalise.canonical("cst.isValid", value, " ", @shape, "cst.R5") do
      {:ok, _s} -> true
      {:error, _error} -> false
    end
  end
end
