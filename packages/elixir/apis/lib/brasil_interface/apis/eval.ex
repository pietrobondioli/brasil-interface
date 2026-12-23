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

  # C-OPT-1: a key the function does not take is invalid_argument, named by its key, even when the
  # function has no options. Options come as a JSON object; anything else is `options`.
  defp run(id, call, request, spec) do
    with {:ok, given} <- object(id, request),
         opts = for({key, value} <- given, do: option(key, value, spec)),
         :ok <- known(id, opts) do
      args = Map.get(request, "args", [])
      reply(call.(args, opts))
    else
      {:error, error} -> error_reply(error)
    end
  end

  defp object(id, request) do
    case Map.get(request, "options", %{}) do
      given when is_map(given) ->
        {:ok, given}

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

  defp error_reply(%Error{} = e) do
    error = %{
      "kind" => Atom.to_string(e.kind),
      "function" => e.function,
      "message" => e.message,
      "rule" => e.rule,
      "field" => e.field
    }

    %{"error" => if(e.retry_after, do: Map.put(error, "retryAfter", e.retry_after), else: error)}
  end

  # JSON option names and enum strings become the atoms the library takes. A time is written in
  # seconds and passed in milliseconds (C-NET-2). An unknown name stays a string: invalid_argument.
  defp option(key, value, spec) do
    case Enum.find(spec, fn {atom, _type} -> camel(atom) == key end) do
      nil -> {key, value}
      {atom, :string} -> {atom, value}
      {atom, :seconds} when is_number(value) -> {atom, round(value * 1000)}
      {atom, :seconds} -> {atom, value}
      {atom, values} -> {atom, enum(values, value)}
    end
  end

  # An enum value becomes the atom of the same text. Any other value stays as it is, and the library
  # refuses it as invalid_argument (C-OPT-2).
  defp enum(values, value), do: Enum.find(values, value, &(Atom.to_string(&1) == value))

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
