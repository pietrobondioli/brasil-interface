# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Apis.Error do
  @moduledoc """
  The one error type of the package (C-ERR-4). `kind` is one of the closed set in C-ERR-2 and
  `function` is the spec id, e.g. `ibge.listStates`. `retry_after` is in seconds, and is set on
  `rate_limited` only when the API said when.
  """

  @type kind ::
          :network
          | :timeout
          | :not_found
          | :rate_limited
          | :auth
          | :upstream
          | :invalid_argument
          | :invalid_input

  @type t :: %__MODULE__{
          kind: kind(),
          function: String.t(),
          message: String.t(),
          retry_after: non_neg_integer() | nil
        }

  defexception [:kind, :function, :message, retry_after: nil]

  @doc false
  @spec new(kind(), String.t(), String.t(), keyword()) :: t()
  def new(kind, function, message, opts \\ []),
    do: %__MODULE__{
      kind: kind,
      function: function,
      message: message,
      retry_after: Keyword.get(opts, :retry_after)
    }

  @doc false
  # The error clause raises, so the spec names only the success tuple (dialyzer, underspecs).
  @spec unwrap!({:ok, value}) :: value when value: term()
  def unwrap!({:ok, value}), do: value
  def unwrap!({:error, %__MODULE__{} = error}), do: raise(error)
end
