# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Options do
  @moduledoc false
  # Keyword options (C-OPT-1, C-OPT-2). A schema lists each option as `{type, default}`, where
  # type is `:boolean`, `:any` (checked by the caller) or the list of allowed atoms. Unknown keys and wrong values are
  # invalid_argument, and a missing option takes its default.

  alias BrasilInterface.Error

  @type schema :: [{atom(), {:boolean | :any | [atom()], term()}}]

  @doc "Return `{:ok, map}` of every option in `schema`, or `{:error, invalid_argument}`."
  @spec take(String.t(), term(), schema()) :: {:ok, map()} | {:error, Error.t()}
  def take(function, opts, schema) do
    if valid_pairs?(opts, schema) do
      {:ok,
       Map.new(schema, fn {key, {_type, default}} -> {key, Keyword.get(opts, key, default)} end)}
    else
      message = "#{function}: options must be known keys with valid values"
      {:error, Error.new(:invalid_argument, function, message)}
    end
  end

  @doc "Like `take/3`, raising the error."
  @spec take!(String.t(), term(), schema()) :: map()
  def take!(function, opts, schema) do
    function
    |> take(opts, schema)
    |> Error.unwrap!()
  end

  defp valid_pairs?(opts, schema) when is_list(opts),
    do: Enum.all?(opts, &valid_pair?(&1, schema))

  defp valid_pairs?(_opts, _schema), do: false

  defp valid_pair?({key, value}, schema) when is_atom(key) do
    case Keyword.fetch(schema, key) do
      {:ok, {:boolean, _default}} -> is_boolean(value)
      {:ok, {:any, _default}} -> true
      {:ok, {allowed, _default}} -> value in allowed
      :error -> false
    end
  end

  defp valid_pair?(_pair, _schema), do: false
end
