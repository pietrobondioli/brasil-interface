# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Apis.Eval do
  @moduledoc false
  # Eval program for the shared conformance runner (tools/conformance/PROTOCOL.md).
  #
  # One JSON request per line on stdin, one JSON response per line on stdout. Only
  # BrasilInterface.Apis.Error becomes `error`; anything else is `crash` (C-ERR-6).

  alias BrasilInterface.Apis.Error
  alias BrasilInterface.Apis.Registry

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

  defp error_reply(%Error{kind: kind, function: function, retry_after: retry_after}) do
    error = %{"kind" => Atom.to_string(kind), "function" => function}
    %{"error" => if(retry_after, do: Map.put(error, "retryAfter", retry_after), else: error)}
  end

  # JSON option names and enum strings become the atoms the library takes. A time is written in
  # seconds and passed in milliseconds (C-NET-2). An unknown name stays a string: invalid_argument.
  defp options(request, spec) do
    for {key, value} <- Map.get(request, "options", %{}), do: option(key, value, spec)
  end

  defp option(key, value, spec) do
    case Enum.find(spec, fn {atom, _type} -> camel(atom) == key end) do
      nil -> {key, value}
      {atom, :string} -> {atom, value}
      {atom, :seconds} when is_number(value) -> {atom, round(value * 1000)}
      {atom, :seconds} -> {atom, value}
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
