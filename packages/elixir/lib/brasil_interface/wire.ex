# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Wire do
  @moduledoc false
  # Builds a record from a JSON object: lowerCamel keys are the struct's fields (C-OPT-1, C-ERR-3).

  alias BrasilInterface.Error

  @doc "The struct `module` with the fields of `map`; a key it does not have is invalid_argument."
  @spec record(String.t(), module(), term(), String.t()) :: struct()
  def record(function, module, map, _param) when is_map(map) do
    known =
      module
      |> struct()
      |> Map.from_struct()
      |> Map.keys()
      |> Map.new(&{camel(&1), &1})

    Enum.reduce(map, struct(module), fn {key, value}, acc ->
      case Map.fetch(known, key) do
        {:ok, field} ->
          Map.put(acc, field, value)

        :error ->
          raise Error.bad_argument(function, key, "C-OPT-1", "#{function}: unknown field #{key}")
      end
    end)
  end

  def record(function, _module, _value, param) do
    raise Error.bad_argument(
            function,
            param,
            "C-OPT-1",
            "#{function}: #{param} must be an object"
          )
  end

  @doc "C-NAME-5: the JSON name of a snake_case field."
  @spec camel(atom()) :: String.t()
  def camel(key) do
    [head | rest] =
      key
      |> Atom.to_string()
      |> String.split("_")

    Enum.join([head | Enum.map(rest, &String.capitalize/1)])
  end
end
