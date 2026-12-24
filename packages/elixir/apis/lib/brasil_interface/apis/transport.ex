# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Apis.Transport do
  @moduledoc false
  # One try of a GET over :httpc (C-NET-2, C-NET-6): the deadline covers connect, TLS, send and body.
  # The retries are in BrasilInterface.Apis.Http. Nothing here calls a live service.

  alias BrasilInterface.Apis.Error
  alias BrasilInterface.Apis.Http

  # DEC-340: a 2xx or 404 body is read up to this many bytes, and must be UTF-8 (DEC-341).
  @max_body 10 * 1024 * 1024
  # DEC-348: chars the transport refuses in a base URL, and a % not starting an escape.
  @refused ~r/["<>\\^`{|}\[\]]|%(?![0-9A-Fa-f]{2})/

  @doc "One try: the reply with a 2xx, 404 or other status, or the error it ends in (C-ERR-2)."
  @spec request(map(), String.t()) :: {:ok, map()} | {:error, Error.t()}
  # One request, with no retry. `timeout` is the deadline of the whole request, connect and body
  # included (C-NET-2). A 200 or 206 body is streamed, so the 10 MiB limit holds while it is read
  # (DEC-340). httpc holds the body of any other status until it is whole, so for those the deadline
  # is the only bound (the measured memory is in DEC-340).
  def request(client, path) do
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

    deadline = System.monotonic_time(:millisecond) + client.timeout

    case httpc_request(url, headers, options, client.base_url) do
      {:ok, ref} -> await(ref, client, deadline)
      {:error, _reason} -> network(client)
    end
  end

  # httpc sends the reply to this process, in messages (`sync: false`). An IPv6 literal needs its own
  # profile: the default one connects over IPv4 only (DEC-350).
  defp httpc_request(url, headers, options, base_url) do
    profile = if ipv6_literal?(base_url), do: ensure_ipv6_profile(), else: :default

    :httpc.request(
      :get,
      {url, headers},
      options,
      [body_format: :binary, sync: false, stream: {:self, :once}],
      profile
    )
  end

  @ipv6_profile :brasil_interface_ipv6

  defp ipv6_literal?(base_url), do: Regex.match?(~r{\A[^:/]+://\[}, base_url)

  defp ensure_ipv6_profile do
    case :inets.start(:httpc, profile: @ipv6_profile) do
      {:ok, _pid} -> :ok
      {:error, {:already_started, _pid}} -> :ok
    end

    :ok = :httpc.set_options([ipfamily: :inet6], @ipv6_profile)
    @ipv6_profile
  end

  # The reply to the request `ref`. A 200 or 206 body arrives in pieces (`stream_start`), one at a time
  # when asked for (`stream: {:self, :once}`), so the limit is checked while it is read.
  defp await(ref, client, deadline) do
    receive do
      {:http, {^ref, :stream_start, _headers, pid}} ->
        :ok = :httpc.stream_next(pid)
        read(ref, pid, client, deadline, [], 0)

      {:http, {^ref, {{_version, 429, _reason}, headers, _body}}} ->
        {:error, rate_limited(client, retry_after_header(headers))}

      {:http, {^ref, {{_version, status, _reason}, _headers, body}}} ->
        whole(client, status, body)

      {:http, {^ref, {:error, _reason}}} ->
        network(client)
    after
      remaining(deadline) -> expire(ref, client)
    end
  end

  # A body in pieces, up to 10 MiB (DEC-340). The next piece is asked for only after this one is kept,
  # so memory is the limit plus one piece. httpc streams only 200 and 206, both 2xx: the reply says 200.
  defp read(ref, pid, client, deadline, pieces, size) do
    receive do
      {:http, {^ref, :stream, piece}} ->
        size = size + byte_size(piece)

        if size > @max_body do
          cancel(ref)
          {:error, broken(client, "reply body is over 10 MiB")}
        else
          :ok = :httpc.stream_next(pid)
          read(ref, pid, client, deadline, [pieces, piece], size)
        end

      {:http, {^ref, :stream_end, _headers}} ->
        checked(client, 200, IO.iodata_to_binary(pieces))

      {:http, {^ref, {:error, _reason}}} ->
        network(client)
    after
      remaining(deadline) -> expire(ref, client)
    end
  end

  # A reply httpc has whole: a 2xx or 404 body is read (DEC-340, DEC-341), another status is not.
  defp whole(client, status, body) when status in 200..299 or status == 404,
    do: checked(client, status, body)

  defp whole(_client, status, _body), do: {:ok, %{status: status, text: ""}}

  defp checked(client, status, body) do
    cond do
      byte_size(body) > @max_body -> {:error, broken(client, "reply body is over 10 MiB")}
      not String.valid?(body) -> {:error, broken(client, "reply body is not UTF-8")}
      true -> {:ok, %{status: status, text: body}}
    end
  end

  defp remaining(deadline), do: max(deadline - System.monotonic_time(:millisecond), 0)

  # The deadline passed: the request is cancelled, which closes its connection, and its messages go.
  defp expire(ref, client) do
    cancel(ref)
    {:error, Error.new(:timeout, client.function, "#{client.function}: timeout", "C-ERR-2")}
  end

  defp cancel(ref) do
    :ok = :httpc.cancel_request(ref)
    drain(ref)
  end

  defp drain(ref) do
    receive do
      {:http, msg} when elem(msg, 0) == ref -> drain(ref)
    after
      0 -> :ok
    end
  end

  defp network(client),
    do: {:error, Error.new(:network, client.function, "#{client.function}: network", "C-ERR-2")}

  defp rate_limited(client, retry_after),
    do:
      Error.new(:rate_limited, client.function, "#{client.function}: HTTP 429", "C-ERR-2",
        retry_after: retry_after
      )

  defp retry_after_header(headers) do
    case Enum.find(headers, fn {name, _value} -> name == ~c"retry-after" end) do
      {_name, value} ->
        value
        |> to_string()
        |> Http.retry_after()

      nil ->
        nil
    end
  end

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

  defp broken(client, message),
    do: Error.new(:upstream, client.function, "#{client.function}: #{message}", "C-ERR-2")
end
