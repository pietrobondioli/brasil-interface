# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Apis.Http do
  @moduledoc false
  # The GET client of every network function (C-NET-2 to C-NET-6): :httpc with redirects off,
  # at most two retries on network, timeout, 502, 503 and 504 (1 s, then 2 s), and Retry-After
  # read on 429. Nothing here calls a live service: the tests point `base_url` at a replay.

  alias BrasilInterface.Apis.Error

  @version "0.1.0"
  @default_timeout 10_000
  # Longer timers are clamped: the timer of :httpc is a 32-bit count on some releases.
  @longest 2_147_483_647
  @waits [1000, 2000]
  @retry_status [502, 503, 504]
  @declared [:base_url, :timeout, :user_agent]

  @doc "The client of a call: its options checked, `base_url` without a final `/` (C-NET-2, C-NET-5)."
  @spec client(String.t(), String.t(), keyword()) :: {:ok, map()} | {:error, Error.t()}
  def client(function, default_url, opts) do
    if keyword?(opts),
      do: build_client(function, default_url, opts),
      else: bad(function, "options must be a keyword list")
  end

  defp keyword?(opts),
    do: is_list(opts) and Enum.all?(opts, &match?({key, _} when is_atom(key), &1))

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

      message ->
        bad(function, message)
    end
  end

  # What is wrong with the client options, or nil when nothing is (C-NET-2, C-NET-5, DEC-97).
  defp problem(opts, base_url, user_agent, timeout) do
    cond do
      Enum.any?(opts, fn {key, _value} -> key not in @declared end) ->
        "unknown option"

      not (is_binary(base_url) and is_binary(user_agent)) ->
        "baseUrl and userAgent must be strings"

      not absolute_url?(base_url) ->
        "baseUrl must be an absolute http or https URL"

      # Printable ASCII and not only spaces: a line break could start another header.
      not Regex.match?(~r/\A *[!-~][ -~]*\z/, user_agent) ->
        "userAgent must be printable ASCII"

      not (is_integer(timeout) and timeout > 0) ->
        "timeout must be a whole number of milliseconds above 0"

      true ->
        nil
    end
  end

  # C-NET-2 (DEC-97): an absolute http or https URL with a host, read by the platform's URI parser.
  defp absolute_url?(url) do
    %URI{scheme: scheme, host: host, port: port} = URI.parse(url)

    Regex.match?(~r/\A[!-~]+\z/, url) and scheme in ["http", "https"] and is_binary(host) and
      host != "" and port in 1..65_535
  end

  @doc "Runs `parse`, whose shape errors are raised, and gives its value or the error."
  @spec shaped(String.t(), (-> term())) :: {:ok, term()} | {:error, Error.t()}
  def shaped(_function, parse) do
    {:ok, parse.()}
  rescue
    error in Error -> {:error, error}
  end

  @doc "The JSON of a reply body, or nil when it is not JSON: no reply shape accepts nil."
  @spec json(String.t()) :: term()
  def json(text) do
    case JSON.decode(text) do
      {:ok, value} -> value
      {:error, _reason} -> nil
    end
  end

  @doc "GET with the retries of C-NET-3. Gives a 2xx or 404 reply, and an error for anything else."
  @spec get(map(), String.t(), non_neg_integer()) :: {:ok, map()} | {:error, Error.t()}
  def get(client, path, attempt \\ 0) do
    result = request(client, path)
    outcome(result, client, path, attempt)
  end

  defp outcome({:ok, %{status: status} = reply}, _client, _path, _attempt)
       when status in 200..299 or status == 404,
       do: {:ok, reply}

  defp outcome({:ok, %{status: status}}, client, path, attempt) when status in @retry_status,
    do: retry(client, path, attempt, upstream(client, status))

  defp outcome({:ok, %{status: status}}, client, _path, _attempt),
    do: {:error, upstream(client, status)}

  defp outcome({:error, %Error{kind: kind} = error}, client, path, attempt)
       when kind in [:network, :timeout],
       do: retry(client, path, attempt, error)

  defp outcome({:error, error}, _client, _path, _attempt), do: {:error, error}

  @doc "The JSON of a 2xx reply. A 404 is not_found."
  @spec get_json(map(), String.t()) :: {:ok, term()} | {:error, Error.t()}
  def get_json(client, path) do
    with {:ok, reply} <- get(client, path) do
      if reply.status == 404,
        do: {:error, Error.new(:not_found, client.function, "#{client.function}: HTTP 404")},
        else: {:ok, json(reply.text)}
    end
  end

  @doc """
  Seconds a Retry-After header asks for: a count of seconds, or an HTTP date (0 when it is past).
  Text in neither form, or no header, gives nil (C-NET-3).
  """
  @spec retry_after(String.t() | nil) :: non_neg_integer() | nil
  def retry_after(nil), do: nil

  def retry_after(header) do
    cond do
      Regex.match?(~r/\A[0-9]+\z/, header) ->
        String.to_integer(header)

      Regex.match?(
        ~r/\A[A-Z][a-z]{2}, [0-9]{2} [A-Z][a-z]{2} [0-9]{4} [0-9]{2}:[0-9]{2}:[0-9]{2} GMT\z/,
        header
      ) ->
        http_date_wait(header)

      true ->
        nil
    end
  end

  defp http_date_wait(header) do
    charlist = String.to_charlist(header)

    case :httpd_util.convert_request_date(charlist) do
      {date, _time} = datetime ->
        if :calendar.valid_date(date), do: seconds_from_now(datetime), else: nil

      :bad_date ->
        nil
    end
  end

  defp seconds_from_now(datetime) do
    now = :calendar.datetime_to_gregorian_seconds(:calendar.universal_time())
    max(0, :calendar.datetime_to_gregorian_seconds(datetime) - now)
  end

  # One request, with no retry. `timeout` is the deadline of the whole request, connect and body
  # included (C-NET-2). A 429 is rate_limited, with the Retry-After it carried.
  defp request(client, path) do
    url = String.to_charlist(client.base_url <> path)

    headers = [
      {~c"accept", ~c"application/json"},
      {~c"user-agent", String.to_charlist(client.user_agent)}
    ]

    options = [
      autoredirect: false,
      ssl: [
        verify: :verify_peer,
        cacerts: :public_key.cacerts_get(),
        customize_hostname_check: [match_fun: :public_key.pkix_verify_hostname_match_fun(:https)]
      ]
    ]

    task =
      Task.async(fn -> :httpc.request(:get, {url, headers}, options, body_format: :binary) end)

    case Task.yield(task, client.timeout) || Task.shutdown(task, :brutal_kill) do
      nil -> {:error, Error.new(:timeout, client.function, "#{client.function}: timeout")}
      {:ok, result} -> reply(result, client)
    end
  end

  defp reply({:ok, {{_version, 429, _reason}, reply_headers, _body}}, client) do
    {:error,
     Error.new(:rate_limited, client.function, "#{client.function}: HTTP 429",
       retry_after: retry_after_header(reply_headers)
     )}
  end

  defp reply({:ok, {{_version, status, _reason}, _headers, body}}, _client),
    do: {:ok, %{status: status, text: body}}

  defp reply({:error, _reason}, client),
    do: {:error, Error.new(:network, client.function, "#{client.function}: network")}

  defp retry_after_header(headers) do
    case List.keyfind(headers, ~c"retry-after", 0) do
      {_name, value} ->
        value
        |> List.to_string()
        |> retry_after()

      nil ->
        nil
    end
  end

  defp retry(client, path, attempt, failure) do
    if attempt < length(@waits) do
      wait = Enum.at(@waits, attempt)
      Process.sleep(wait)
      get(client, path, attempt + 1)
    else
      {:error, failure}
    end
  end

  defp upstream(client, status),
    do: Error.new(:upstream, client.function, "#{client.function}: HTTP #{status}")

  defp bad(function, message),
    do: {:error, Error.new(:invalid_argument, function, "#{function}: #{message}")}
end
