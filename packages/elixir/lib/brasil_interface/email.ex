# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Email do
  @moduledoc """
  E-mail address as text: syntax only, the WHATWG "valid e-mail address" (email.R1 to email.R12).

  No DNS, MX or mailbox check (email.R12). Case is not significant and nothing is lower-cased (email.R7).
  """

  alias BrasilInterface.Normalise

  @doc "Whether `value` is an e-mail address by syntax (email.R1 to email.R12). A bad value gives `false`."
  @spec valid?(String.t()) :: boolean()
  def valid?(value) do
    case Normalise.bounded(value) do
      nil ->
        false

      text ->
        Regex.match?(
          ~r"\A[a-zA-Z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*\z",
          text
        )
    end
  end
end
