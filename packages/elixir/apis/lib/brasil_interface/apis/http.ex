# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Apis.Http do
  @moduledoc false
  # The GET client of every network function (C-NET-2 to C-NET-6): :httpc with redirects off,
  # at most two retries on network, timeout, 502, 503 and 504 (1 s, then 2 s), and Retry-After
  # read on 429. Nothing here calls a live service: the tests point `base_url` at a replay.

  alias BrasilInterface.Apis.Error
  alias BrasilInterface.Apis.RetryAfter

  @version "0.1.0"
  @default_timeout 10_000
  # Longer timers are clamped: the timer of :httpc is a 32-bit count on some releases.
  @longest 2_147_483_647
  @waits [1000, 2000]
  @retry_status [502, 503, 504]
  # DEC-340: a 2xx or 404 body is read up to this many bytes, and must be UTF-8 (DEC-341).
  @max_body 10 * 1024 * 1024
  # DEC-348: chars the transport refuses in a base URL, and a % not starting an escape.
  @refused ~r/["<>\\^`{|}\[\]]|%(?![0-9A-Fa-f]{2})/
  @declared [:base_url, :timeout, :user_agent]

  @typedoc "A client option, shared by every network function (C-NET-5)."
  @type option :: {:base_url, String.t()} | {:timeout, number()} | {:user_agent, String.t()}

  @doc "The client of a call: its options checked, `base_url` without a final `/` (C-NET-2, C-NET-5)."
  @spec client(String.t(), String.t(), [option()]) ::
          {:ok, map()} | {:error, Error.t()}
  def client(function, default_url, opts) do
    if Keyword.keyword?(opts),
      do: build_client(function, default_url, opts),
      else: bad(function, "options", "C-OPT-1", "options must be a keyword list")
  end

  defp build_client(function, default_url, opts) do
    base_url = Keyword.get(opts, :base_url, default_url)
    user_agent = Keyword.get(opts, :user_agent, "brasil-interface/#{@version}")
    timeout = Keyword.get(opts, :timeout, @default_timeout)

    case problem(opts, base_url, user_agent, timeout) do
      nil ->
        {:ok,
         %{
           function: function,
           base_url: Regex.replace(~r{/\z}, base_url, ""),
           timeout: min(timeout, @longest),
           user_agent: user_agent
         }}

      {field, rule, message} ->
        bad(function, field, rule, message)
    end
  end

  # The field that is wrong in the client options and why, or nil when none is (C-NET-2, C-NET-5).
  defp problem(opts, base_url, user_agent, timeout) do
    case Enum.find(opts, fn {key, _value} -> key not in @declared end) do
      {key, _value} -> {to_string(key), "C-OPT-1", "unknown option"}
      nil -> value_problem(base_url, user_agent, timeout)
    end
  end

  defp value_problem(base_url, user_agent, timeout) do
    cond do
      not (is_binary(base_url) and absolute_url?(base_url)) ->
        {"baseUrl", "C-NET-2", "baseUrl must be an absolute http or https URL"}

      # Printable ASCII and not only spaces: a line break could start another header.
      not (is_binary(user_agent) and Regex.match?(~r/\A *[!-~][ -~]*\z/, user_agent)) ->
        {"userAgent", "C-NET-2", "userAgent must be printable ASCII"}

      not (is_integer(timeout) and timeout > 0) ->
        {"timeout", "C-NET-2", "timeout must be a whole number of milliseconds above 0"}

      true ->
        nil
    end
  end

  # C-NET-2 (DEC-97): an absolute http or https URL with a host and no query or fragment, read by
  # the platform's URI parser. The path goes at the end, so a `?` or `#` would swallow it.
  defp absolute_url?(url) do
    %URI{scheme: scheme, host: host, port: port} = URI.parse(url)

    Regex.match?(~r/\A[!-~]+\z/, url) and not String.contains?(url, ["?", "#"]) and
      scheme in ["http", "https"] and is_binary(host) and host != "" and port in 1..65_535
  end

  @doc "Runs `parse`, whose shape errors are raised, and gives its value or the error."
  @spec shaped(String.t(), (-> term())) :: {:ok, term()} | {:error, Error.t()}
  def shaped(_function, parse) do
    {:ok, parse.()}
  rescue
    error in Error -> {:error, error}
  end

  @doc "The JSON of a reply body, or nil when it is not JSON: no reply shape accepts nil. `keep_numbers` reads each number as its text."
  @spec json(String.t(), boolean()) :: term()
  def json(text, keep_numbers \\ false) do
    text = if keep_numbers, do: numbers_as_text(text), else: text

    case JSON.decode(text) do
      {:ok, value} -> value
      {:error, _reason} -> nil
    end
  end

  # A string, or a JSON number. A string is matched first, so a number inside one is not a token. The closing
  # quote is optional: an unclosed string then takes the rest of the body, so matching never restarts inside it.
  defp json_token, do: ~r/"(?:[^"\\]|\\.)*"?|-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?/

  @doc ~S"""
  The body with each JSON number written as {"\u0001": "<its text>"}, so the decoder keeps the digits of 0.0000001
  and of 1e-3 (brasilApi.R18). Only an object with that key is a number; a string never is.
  """
  @spec numbers_as_text(String.t()) :: String.t()
  def numbers_as_text(text) do
    Regex.replace(json_token(), text, fn
      "\"" <> _rest = token -> token
      token -> ~s({"\\u0001":"#{token}"})
    end)
  end

  @typedoc "The field and rule of a 400 the service sends for the caller's value (brasilApi.R2)."
  @type refusal :: {String.t(), String.t()} | nil

  @doc """
  GET with the retries of C-NET-3. Gives a 2xx or 404 reply, and an error for anything else. A 400
  is `invalid_input` when `refusal` names its field and rule, else `upstream`.
  """
  @spec get(map(), String.t(), refusal()) :: {:ok, map()} | {:error, Error.t()}
  def get(client, path, refusal \\ nil), do: send_get(client, path, refusal, 0)

  defp send_get(client, path, refusal, attempt) do
    result = request(client, path)
    outcome(result, client, path, refusal, attempt)
  end

  defp outcome({:ok, %{status: status} = reply}, _client, _path, _refusal, _attempt)
       when status in 200..299 or status == 404,
       do: {:ok, reply}

  defp outcome({:ok, %{status: 400}}, client, _path, {field, rule}, _attempt),
    do:
      {:error,
       Error.bad_input(client.function, field, rule, "#{client.function}: refused by the service")}

  defp outcome({:ok, %{status: status}}, client, path, refusal, attempt)
       when status in @retry_status,
       do: retry(client, path, refusal, attempt, upstream(client, status))

  defp outcome({:ok, %{status: status}}, client, _path, _refusal, _attempt),
    do: {:error, upstream(client, status)}

  defp outcome({:error, %Error{kind: kind} = error}, client, path, refusal, attempt)
       when kind in [:network, :timeout],
       do: retry(client, path, refusal, attempt, error)

  defp outcome({:error, error}, _client, _path, _refusal, _attempt), do: {:error, error}

  @doc "The JSON of a 2xx reply. A 404 is not_found under `not_found_rule`. `keep_numbers` reads each number as its text (see numbers_as_text)."
  @spec get_json(map(), String.t(), refusal(), boolean(), String.t()) ::
          {:ok, term()} | {:error, Error.t()}
  def get_json(client, path, refusal \\ nil, keep_numbers \\ false, not_found_rule \\ "C-ERR-2") do
    with {:ok, reply} <- get(client, path, refusal) do
      if reply.status == 404,
        do:
          {:error,
           Error.new(:not_found, client.function, "#{client.function}: HTTP 404", not_found_rule)},
        else: {:ok, json(reply.text, keep_numbers)}
    end
  end

  @doc "The record of a 2xx reply, read by `read` from its JSON; nil for a 404, which means none (C-NULL-1)."
  @spec record(map(), String.t(), refusal(), (term() -> term())) ::
          {:ok, term() | nil} | {:error, Error.t()}
  def record(client, path, refusal, read) do
    case get(client, path, refusal) do
      {:ok, %{status: 404}} ->
        {:ok, nil}

      {:ok, reply} ->
        body = json(reply.text)
        shaped(client.function, fn -> read.(body) end)

      {:error, _error} = error ->
        error
    end
  end

  @doc """
  Seconds a Retry-After header asks for: a count of seconds, or an HTTP date (0 when it is past).
  Spaces and tabs around it are not part of it. Text in neither form, or no header, gives nil
  (C-NET-3).
  """
  @spec retry_after(String.t() | nil) :: non_neg_integer() | nil
  def retry_after(nil), do: nil

  def retry_after(header) do
    text = Regex.replace(~r/\A[ \t]+|(?<![ \t])[ \t]+\z/, header, "")

    if Regex.match?(~r/\A[0-9]+\z/, text) do
      text
      |> String.to_integer()
      |> RetryAfter.within()
    else
      RetryAfter.seconds(text)
    end
  end

  # One request, with no retry. `timeout` is the deadline of the whole request, connect and body
  # included (C-NET-2). A 429 is rate_limited, with the Retry-After it carried.
  defp request(client, path) do
    url = String.to_charlist(wire(client.base_url) <> path)

    # httpc resends a GET that a kept-alive connection lost without a reply (DEC-347). A connection
    # per request stops that, so each try is one request and the client's retries are the only ones.
    headers = [
      {~c"accept", ~c"application/json"},
      {~c"connection", ~c"close"},
      {~c"user-agent", String.to_charlist(client.user_agent)}
    ]

    # httpc resends a 503 that has Retry-After by itself (autoretry defaults to infinity). C-NET-3
    # allows only the client's own retries, so the option is off.
    options = [
      autoredirect: false,
      autoretry: 0,
      ssl: [
        verify: :verify_peer,
        cacerts: :public_key.cacerts_get(),
        customize_hostname_check: [match_fun: :public_key.pkix_verify_hostname_match_fun(:https)]
      ]
    ]

    task =
      Task.async(fn -> :httpc.request(:get, {url, headers}, options, body_format: :binary) end)

    case Task.yield(task, client.timeout) || Task.shutdown(task, :brutal_kill) do
      nil ->
        {:error, Error.new(:timeout, client.function, "#{client.function}: timeout", "C-ERR-2")}

      {:ok, result} ->
        reply(result, client)
    end
  end

  defp reply({:ok, {{_version, 429, _reason}, reply_headers, _body}}, client) do
    {:error,
     Error.new(:rate_limited, client.function, "#{client.function}: HTTP 429", "C-ERR-2",
       retry_after: retry_after_header(reply_headers)
     )}
  end

  # DEC-340, DEC-341: a 2xx or 404 body is read, up to 10 MiB and as UTF-8. Another status is not read.
  defp reply({:ok, {{_version, status, _reason}, _headers, body}}, client)
       when status in 200..299 or status == 404 do
    cond do
      byte_size(body) > @max_body -> {:error, broken(client, "reply body is over 10 MiB")}
      not String.valid?(body) -> {:error, broken(client, "reply body is not UTF-8")}
      true -> {:ok, %{status: status, text: body}}
    end
  end

  defp reply({:ok, {{_version, status, _reason}, _headers, _body}}, _client),
    do: {:ok, %{status: status, text: ""}}

  defp reply({:error, _reason}, client),
    do: {:error, Error.new(:network, client.function, "#{client.function}: network", "C-ERR-2")}

  defp retry_after_header(headers) do
    case Enum.find(headers, fn {name, _value} -> name == ~c"retry-after" end) do
      {_name, value} ->
        value
        |> to_string()
        |> retry_after()

      nil ->
        nil
    end
  end

  defp retry(client, path, refusal, attempt, failure) do
    if attempt < length(@waits) do
      wait = Enum.at(@waits, attempt)
      Process.sleep(wait)
      send_get(client, path, refusal, attempt + 1)
    else
      {:error, failure}
    end
  end

  defp upstream(client, status),
    do: Error.new(:upstream, client.function, "#{client.function}: HTTP #{status}", "C-ERR-2")

  defp broken(client, message),
    do: Error.new(:upstream, client.function, "#{client.function}: #{message}", "C-ERR-2")

  # DEC-348: a char the transport refuses is percent-encoded, in the base URL as it is sent. The brackets of an
  # IPv6 literal in the host stay (DEC-350); httpc refuses brackets anywhere else.
  @doc false
  @spec wire(String.t()) :: String.t()
  def wire(url) do
    [_all, scheme, host, rest] = Regex.run(~r{\A([^:/]+://)(\[[^\]]*\]|[^/]*)(.*)\z}s, url)
    scheme <> host_text(host) <> encode(rest)
  end

  defp host_text("[" <> _rest = literal), do: literal
  defp host_text(host), do: encode(host)

  defp encode(text), do: Regex.replace(@refused, text, &:uri_string.quote/1)

  defp bad(function, field, rule, message),
    do: {:error, Error.bad_argument(function, field, rule, "#{function}: #{message}")}
end
