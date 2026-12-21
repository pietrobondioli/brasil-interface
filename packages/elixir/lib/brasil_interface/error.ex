# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Error do
  @moduledoc """
  The one error type of the package (C-ERR-3, C-ERR-4).

  `kind` is one of the closed set in C-ERR-1, `function` is the spec id (`"cpf.format"`),
  and `message` is English free text. Functions that can fail return `{:error, error}`;
  their `!` twins raise it.
  """

  @type kind ::
          :invalid_input | :invalid_check_digit | :invalid_argument | :unsupported | :out_of_range

  @type t :: %__MODULE__{kind: kind(), function: String.t(), message: String.t()}

  defexception [:kind, :function, :message]

  @doc false
  @spec new(kind(), String.t(), String.t()) :: t()
  def new(kind, function, message),
    do: %__MODULE__{kind: kind, function: function, message: message}

  @doc false
  # The error clause raises, so the spec names only the success tuple (dialyzer, underspecs).
  @spec unwrap!({:ok, value}) :: value when value: term()
  def unwrap!({:ok, value}), do: value
  def unwrap!({:error, %__MODULE__{} = error}), do: raise(error)
end
