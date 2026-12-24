# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Eval do
  @moduledoc false
  # Eval program for the shared conformance runner (tools/conformance/PROTOCOL.md).
  #
  # One JSON request per line on stdin, one JSON response per line on stdout. Only
  # BrasilInterface.Error becomes `error`; anything else is `crash` (C-ERR-6).

  alias BrasilInterface.Error
  alias BrasilInterface.Registry
  alias BrasilInterface.Wire

  @doc "Answer every request line on stdin until end of input."
  @spec serve() :: :ok
  def serve do
    :stdio
    |> IO.stream(:line)
    |> Enum.each(fn line ->
      if String.trim(line) != "", do: IO.write(JSON.encode!(respond(line)) <> "\n")
    end)
  end

  @doc "One request line in, one response map out."
  @spec respond(String.t()) :: map()
  def respond(line) do
    %{"fn" => id} = request = JSON.decode!(line)

    case Registry.fetch(id) do
      :error -> %{"crash" => "unknown function: #{id}"}
      {:ok, {call, params, spec}} -> run(id, call, params, request, spec)
    end
  rescue
    e in Error -> error_reply(e)
    e -> %{"crash" => Exception.format(:error, e, __STACKTRACE__)}
  end

  # C-OPT-1: a key the function does not take is invalid_argument, named by its key, even when the
  # function has no options. Options come as a JSON object; anything else is `options`.
  defp run(id, call, params, request, spec) do
    args = Map.get(request, "args", [])

    with :ok <- count(id, args, params),
         {:ok, given} <- object(id, request),
         opts = for({key, value} <- given, do: option(key, value, spec)),
         :ok <- known(id, opts) do
      values = whole(args)
      reply(call.(values, opts))
    else
      {:error, error} -> error_reply(error)
      {:refused, text} -> %{"refused" => text}
    end
  end

  # More arguments than the function takes: the request cannot be sent (PROTOCOL.md).
  defp count(id, args, params) when length(args) > params,
    do: {:refused, "#{id} takes #{params} arguments, got #{length(args)}"}

  defp count(_id, _args, _params), do: :ok

  # DEC-336: a whole number written as a float (2.0, 1e20) becomes the integer, saturated to the int64
  # range, so the library's own rule answers. Other values are left as they are.
  defp whole(value) when is_float(value) do
    if value == trunc(value),
      do:
        value
        |> trunc()
        |> min(9_223_372_036_854_775_807)
        |> max(-9_223_372_036_854_775_808),
      else: value
  end

  defp whole(value) when is_list(value), do: Enum.map(value, &whole/1)

  defp whole(value) when is_map(value),
    do: Map.new(value, fn {key, item} -> {key, whole(item)} end)

  defp whole(value), do: value

  defp object(id, request) do
    case Map.get(request, "options") do
      nil ->
        {:ok, %{}}

      given when is_map(given) ->
        {:ok, whole(given)}

      _other ->
        {:error, Error.bad_argument(id, "options", "C-OPT-1", "#{id}: options must be an object")}
    end
  end

  defp known(id, opts) do
    case Enum.find(opts, fn {key, _value} -> not is_atom(key) end) do
      nil ->
        :ok

      {key, _value} ->
        {:error, Error.bad_argument(id, key, "C-OPT-1", "#{id}: unknown option #{key}")}
    end
  end

  defp reply({:ok, value}), do: %{"returns" => to_json(value)}
  defp reply({:error, %Error{} = e}), do: error_reply(e)
  defp reply(value), do: %{"returns" => to_json(value)}

  defp error_reply(%Error{} = e) do
    %{
      "error" => %{
        "kind" => Atom.to_string(e.kind),
        "function" => e.function,
        "message" => e.message,
        "rule" => e.rule,
        "field" => e.field
      }
    }
  end

  # JSON option names and enum strings become the atoms the library takes. An unknown name or
  # value stays as sent, and the library rejects it as invalid_argument (C-OPT-1, C-OPT-2).
  defp option(key, value, spec) do
    case Enum.find(spec, fn {atom, _type} -> Wire.camel(atom) == key end) do
      nil -> {key, value}
      {atom, type} when type in [:boolean, :string] -> {atom, value}
      {atom, allowed} -> {atom, Enum.find(allowed, value, &(Atom.to_string(&1) == value))}
    end
  end

  defp to_json(%_struct{} = struct) do
    struct
    |> Map.from_struct()
    |> to_json()
  end

  defp to_json(map) when is_map(map),
    do: Map.new(map, fn {k, v} -> {Wire.camel(k), to_json(v)} end)

  defp to_json(list) when is_list(list), do: Enum.map(list, &to_json/1)
  defp to_json(value), do: value
end
