# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Apis.Error do
  @moduledoc """
  The one error type of the package (C-ERR-4). `kind` is one of the closed set in C-ERR-1 and
  C-ERR-2, `function` is the spec id, e.g. `ibge.listStates`, and `field` names the argument,
  option or record field that is wrong (set for `invalid_argument`; use `bad_argument/4`).
  `rule` is the spec rule that failed (C-ERR-3). `retry_after` is in seconds, and is set on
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
          rule: String.t() | nil,
          field: String.t() | nil,
          retry_after: non_neg_integer() | nil
        }

  defexception [:kind, :function, :message, rule: nil, field: nil, retry_after: nil]

  @typedoc "An option of new: `retry_after` is the seconds a rate_limited reply asked to wait."
  @type option :: {:retry_after, non_neg_integer() | nil}

  @doc false
  @spec new(kind(), String.t(), String.t(), String.t(), [option()]) :: t()
  def new(kind, function, message, rule, opts \\ []) when kind != :invalid_argument,
    do: %__MODULE__{
      kind: kind,
      function: function,
      message: message,
      rule: rule,
      retry_after: Keyword.get(opts, :retry_after)
    }

  @doc false
  # The error for a bad argument, option or record field: `field` is its spec name (C-ERR-3).
  @spec bad_argument(String.t(), String.t(), String.t(), String.t()) :: t()
  def bad_argument(function, field, rule, message),
    do: %__MODULE__{
      kind: :invalid_argument,
      function: function,
      message: message,
      rule: rule,
      field: field
    }

  @doc false
  # The error for a value the rules or the service refuse: `field` is its spec name (C-ERR-3).
  @spec bad_input(String.t(), String.t(), String.t(), String.t()) :: t()
  def bad_input(function, field, rule, message),
    do: %__MODULE__{
      kind: :invalid_input,
      function: function,
      message: message,
      rule: rule,
      field: field
    }

  @doc false
  # The error clause raises, so the spec names only the success tuple (dialyzer, underspecs).
  @spec unwrap!({:ok, value}) :: value when value: term()
  def unwrap!({:ok, value}), do: value
  def unwrap!({:error, %__MODULE__{} = error}), do: raise(error)
end
