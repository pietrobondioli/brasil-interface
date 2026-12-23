# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Options do
  @moduledoc false
  # Keyword options (C-OPT-1, C-OPT-2). A schema lists each option as `{type, default}`, where
  # type is `:boolean`, `:any` (checked by the caller) or the list of allowed atoms. Unknown keys
  # and wrong values are invalid_argument. nil means not given, for the options and for each value
  # (DEC-334).

  alias BrasilInterface.Error
  alias BrasilInterface.Wire

  @type schema :: [{atom(), {:boolean | :any | [atom()], term()}}]

  @doc "Return `{:ok, map}` of every option in `schema`, or `{:error, invalid_argument}`."
  @spec take(String.t(), term(), schema()) :: {:ok, map()} | {:error, Error.t()}
  def take(function, opts, schema) do
    opts = opts || []

    case problem(opts, schema) do
      nil ->
        {:ok, Map.new(schema, fn {key, {_type, default}} -> {key, given(opts, key, default)} end)}

      {field, rule} ->
        message = "#{function}: options must be known keys with valid values"
        {:error, Error.bad_argument(function, field, rule, message)}
    end
  end

  @doc "Like `take/3`, raising the error."
  @spec take!(String.t(), term(), schema()) :: map()
  def take!(function, opts, schema) do
    function
    |> take(opts, schema)
    |> Error.unwrap!()
  end

  # The field that is wrong in `opts` and its rule, or nil when it is a keyword list of known keys
  # with valid values. Anything that is not a keyword list is `options` (a map, a string, an improper list).
  defp problem(opts, schema) do
    if Keyword.keyword?(opts),
      do: Enum.find_value(opts, &bad_pair(&1, schema)),
      else: {"options", "C-OPT-1"}
  end

  defp bad_pair({key, value}, schema) do
    case Keyword.fetch(schema, key) do
      {:ok, {type, default}} ->
        if valid?(value, type, default), do: nil, else: {Wire.camel(key), "C-OPT-2"}

      :error ->
        {Atom.to_string(key), "C-OPT-1"}
    end
  end

  defp given(opts, key, default) do
    case Keyword.get(opts, key) do
      nil -> default
      value -> value
    end
  end

  defp valid?(nil, _type, _default), do: true
  defp valid?(_value, :any, _default), do: true
  defp valid?(value, :boolean, _default), do: is_boolean(value)
  defp valid?(value, allowed, _default), do: value in allowed
end
