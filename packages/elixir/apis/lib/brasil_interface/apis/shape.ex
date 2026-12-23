# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Apis.Shape do
  @moduledoc false
  # Reads a reply body in the shape the rules give. A value of another shape raises `upstream`
  # (C-ERR-2), and `BrasilInterface.Apis.Http.shaped/2` turns the raise into the result.

  alias BrasilInterface.Apis.Error

  @max_safe 9_007_199_254_740_991

  @doc "The error of a reply body outside the shape the rules give (ibge.R12, bcbSgs.R5)."
  @spec mismatch(String.t()) :: Error.t()
  def mismatch(function),
    do: Error.new(:upstream, function, "#{function}: the reply has an unknown shape", "C-ERR-2")

  @doc "Each item of a list, read by `read` (a 1-arity function over one object). Pipes into it."
  @spec list(term(), String.t(), (map() -> term())) :: [term()]
  def list(body, function, read) when is_list(body),
    do: Enum.map(body, &read.(object(function, &1)))

  def list(_body, function, _read), do: raise(mismatch(function))

  @doc "The value when it is an object."
  @spec object(String.t(), term()) :: map()
  def object(_function, value) when is_map(value), do: value
  def object(function, _value), do: raise(mismatch(function))

  @doc "The object under `key`, or a shape error."
  @spec nested(String.t(), map(), String.t()) :: map()
  def nested(function, map, key), do: object(function, Map.get(map, key))

  @doc "The text under `key`, or a shape error."
  @spec text(String.t(), map(), String.t()) :: String.t()
  def text(function, map, key) do
    case Map.get(map, key) do
      value when is_binary(value) -> value
      _other -> raise mismatch(function)
    end
  end

  @doc "The text when it has exactly `count` ASCII digits, or a shape error (brasilApi.R4, R12, R14)."
  @spec digits(String.t(), String.t(), pos_integer()) :: String.t()
  def digits(function, value, count) do
    if Regex.match?(~r/\A[0-9]+\z/, value) and byte_size(value) == count,
      do: value,
      else: raise(mismatch(function))
  end

  # The value under `key`: a key the reply does not send is a shape error (C-ERR-2).
  defp present(function, map, key) do
    case Map.fetch(map, key) do
      {:ok, value} -> value
      :error -> raise mismatch(function)
    end
  end

  @doc "The `id` under `key`, as text: the API writes it as a number or as text."
  @spec id(String.t(), map(), String.t()) :: String.t()
  def id(function, map, key) do
    case Map.get(map, key) do
      value when is_integer(value) and abs(value) <= @max_safe -> Integer.to_string(value)
      value when is_binary(value) -> value
      _other -> raise mismatch(function)
    end
  end

  @doc "The text under `key`, or nil when the reply sends null. A key the reply does not send is a shape error."
  @spec optional_text(String.t(), map(), String.t()) :: String.t() | nil
  def optional_text(function, map, key) do
    if present(function, map, key) == nil, do: nil, else: text(function, map, key)
  end

  @doc "The whole number under `key`, or nil when the reply sends null."
  @spec optional_int(String.t(), map(), String.t()) :: integer() | nil
  def optional_int(function, map, key) do
    case present(function, map, key) do
      nil -> nil
      value when is_integer(value) -> value
      _other -> raise mismatch(function)
    end
  end

  @doc "The JSON number under `key` as short decimal text, with no exponent: `13.75`, and `13` for `13.0` (brasilApi.R18)."
  @spec decimal(String.t(), map(), String.t()) :: String.t()
  def decimal(function, map, key) do
    text =
      case Map.get(map, key) do
        %{"\u0001" => text} = number when map_size(number) == 1 and is_binary(text) -> text
        _other -> ""
      end

    unless Regex.match?(~r/\A-?[0-9]+(?:\.[0-9]+)?\z/, text), do: raise(mismatch(function))

    if String.contains?(text, ".") do
      text
      |> String.trim_trailing("0")
      |> String.trim_trailing(".")
    else
      text
    end
  end

  @doc "The texts of the list under `key`."
  @spec texts(String.t(), map(), String.t()) :: [String.t()]
  def texts(function, map, key) do
    case Map.get(map, key) do
      values when is_list(values) ->
        Enum.map(values, fn
          value when is_binary(value) -> value
          _other -> raise mismatch(function)
        end)

      _other ->
        raise mismatch(function)
    end
  end
end
