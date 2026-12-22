# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Error do
  @moduledoc """
  The one error type of the package (C-ERR-3, C-ERR-4).

  `kind` is one of the closed set in C-ERR-1, `function` is the spec id (`"cpf.format"`),
  and `message` is English free text. `rule` is the spec rule that failed (C-ERR-3, `"cpf.R1"`).
  `field` names the argument, option or record field that is wrong, and is always set for
  `invalid_argument` (use `bad_argument/4`). Functions that can fail return `{:error, error}`;
  their `!` twins raise it.
  """

  @type kind ::
          :invalid_input | :invalid_check_digit | :invalid_argument | :unsupported | :out_of_range

  @type t :: %__MODULE__{
          kind: kind(),
          function: String.t(),
          message: String.t(),
          rule: String.t() | nil,
          field: String.t() | nil
        }

  defexception [:kind, :function, :message, rule: nil, field: nil]

  @doc false
  @spec new(kind(), String.t(), String.t(), String.t()) :: t()
  def new(kind, function, message, rule) when kind != :invalid_argument,
    do: %__MODULE__{kind: kind, function: function, message: message, rule: rule}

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
  # The error clause raises, so the spec names only the success tuple (dialyzer, underspecs).
  @spec unwrap!({:ok, value}) :: value when value: term()
  def unwrap!({:ok, value}), do: value
  def unwrap!({:error, %__MODULE__{} = error}), do: raise(error)
end
