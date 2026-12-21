# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Eval do
  @moduledoc false
  # Eval program for the shared conformance runner (tools/conformance/PROTOCOL.md).
  #
  # One JSON request per line on stdin, one JSON response per line on stdout. Only
  # BrasilInterface.Error becomes `error`; anything else is `crash` (C-ERR-6).

  alias BrasilInterface.Error
  alias BrasilInterface.Registry

  @doc "Answer every request line on stdin until end of input."
  @spec serve() :: :ok
  def serve do
    :stdio
    |> IO.stream(:line)
    |> Stream.reject(&(String.trim(&1) == ""))
    |> Enum.each(fn line -> IO.write(JSON.encode!(respond(line)) <> "\n") end)
  end

  @doc "One request line in, one response map out."
  @spec respond(String.t()) :: map()
  def respond(line) do
    %{"fn" => id} = request = JSON.decode!(line)

    case Registry.fetch(id) do
      :error -> %{"crash" => "unknown function: #{id}"}
      {:ok, {call, spec}} -> run(id, call, request, spec)
    end
  rescue
    e in Error -> error_reply(e)
    e -> %{"crash" => Exception.format(:error, e, __STACKTRACE__)}
  end

  # C-OPT-1: a key the function does not take is invalid_argument, even when it has no options.
  defp run(id, call, request, spec) do
    opts = options(request, spec)

    if Enum.all?(opts, fn {key, _value} -> is_atom(key) end) do
      args = Map.get(request, "args", [])
      reply(call.(args, opts))
    else
      error_reply(Error.new(:invalid_argument, id, "#{id}: unknown option"))
    end
  end

  defp reply({:ok, value}), do: %{"returns" => to_json(value)}
  defp reply({:error, %Error{} = e}), do: error_reply(e)
  defp reply(value), do: %{"returns" => to_json(value)}

  defp error_reply(%Error{kind: kind, function: function}) do
    %{"error" => %{"kind" => Atom.to_string(kind), "function" => function}}
  end

  # JSON option names and enum strings become the atoms the library takes. An unknown name or
  # value stays a string, and the library rejects it as invalid_argument (C-OPT-1, C-OPT-2).
  defp options(request, spec) do
    for {key, value} <- Map.get(request, "options", %{}), do: option(key, value, spec)
  end

  defp option(key, value, spec) do
    case Enum.find(spec, fn {atom, _type} -> camel(atom) == key end) do
      nil -> {key, value}
      {atom, :boolean} -> {atom, value}
      {atom, allowed} -> {atom, Enum.find(allowed, value, &(Atom.to_string(&1) == value))}
    end
  end

  defp to_json(%_struct{} = struct) do
    struct
    |> Map.from_struct()
    |> to_json()
  end

  defp to_json(map) when is_map(map), do: Map.new(map, fn {k, v} -> {camel(k), to_json(v)} end)
  defp to_json(list) when is_list(list), do: Enum.map(list, &to_json/1)
  defp to_json(value), do: value

  # C-NAME-5: JSON keys are the spec's lowerCamel names.
  defp camel(key) do
    [head | rest] =
      key
      |> Atom.to_string()
      |> String.split("_")

    Enum.join([head | Enum.map(rest, &String.capitalize/1)])
  end
end
