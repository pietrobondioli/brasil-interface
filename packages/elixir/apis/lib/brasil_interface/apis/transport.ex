# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Apis.Transport do
  @moduledoc false
  # One try of a GET over Mint (C-NET-2, C-NET-6): HTTP/1.1, passive mode, one connection per request,
  # closed after the reply in every path. One deadline covers DNS, connect, TLS, send and the reading of
  # the reply. The try runs in a process of its own, which the caller kills at the deadline (DEC-370).
  # The retries are in BrasilInterface.Apis.Http. Nothing here calls a live service.

  alias BrasilInterface.Apis.Error
  alias BrasilInterface.Apis.Http

  # DEC-340: a 2xx or 404 body is read up to this many bytes, and must be UTF-8 (DEC-341).
  @max_body 10 * 1024 * 1024
  # DEC-370: the kernel receive buffer of a connection. Without a limit one read can hand Mint a few MB of a
  # chunked body, and each of its chunks becomes a response term (100 bytes or more): 243 MiB for 1 MB in
  # 1-byte chunks. With this limit a read holds about 128 KiB, and the same body peaks at 7 to 14 MiB.
  @recbuf 65_536
  # DEC-348: chars the transport refuses in a base URL, and a % not starting an escape.
  @refused ~r/["<>\\^`{|}\[\]]|%(?![0-9A-Fa-f]{2})/

  @doc "One try: the reply with a 2xx, 404 or other status, or the error it ends in (C-ERR-2)."
  @spec request(map(), String.t()) :: {:ok, map()} | {:error, Error.t()}
  def request(client, path) do
    deadline = System.monotonic_time(:millisecond) + client.timeout
    caller = self()
    ref = make_ref()

    # The caller traps exits during the call. The try is linked to it, so it dies with the caller, and a
    # crash in the try reaches the caller as a message, never as the caller's own exit.
    trapping = Process.flag(:trap_exit, true)
    pid = spawn_link(fn -> send(caller, {ref, attempt(client, path, deadline)}) end)
    reply = await(pid, ref, client, deadline)
    Process.flag(:trap_exit, trapping)
    reply
  end

  # The reply of the try, or the end of it without one: at the deadline the try is killed, and a crash
  # leaves no reply, which is network. Either way the try has exited when this returns.
  defp await(pid, ref, client, deadline) do
    receive do
      {^ref, reply} ->
        stop(pid, ref)
        reply

      {:EXIT, ^pid, _reason} ->
        {:error, network(client)}
    after
      left(deadline) ->
        stop(pid, ref)
        {:error, timeout(client)}
    end
  end

  # A kill is no crash, so the log stays quiet. The exit is awaited, so the socket is closed by then, and a
  # reply the try sent before it died is in the mailbox, where it is taken out.
  defp stop(pid, ref) do
    Process.exit(pid, :kill)

    receive do
      {:EXIT, ^pid, _reason} -> :ok
    end

    receive do
      {^ref, _reply} -> :ok
    after
      0 -> :ok
    end
  end

  # The try: the connection, the request and the reply. The connection is closed on every path (C-NET-2).
  # A crash is not rescued, so a bug shows in the log, and the caller gets network (see request/2).
  defp attempt(client, path, deadline) do
    uri =
      client.base_url
      |> wire()
      |> URI.parse()

    case connect(uri, deadline) do
      {:ok, conn} ->
        try do
          exchange(conn, client, (uri.path || "") <> path, deadline)
        after
          Mint.HTTP.close(conn)
        end

      {:error, reason} ->
        fail(client, reason)
    end
  end

  # The connection to `uri`. The time left is the timeout of the connect and of the TLS handshake; the name
  # lookup has no timeout of its own, and the caller's kill ends it (request/2). The trusted certificates
  # are the operating system's (C-NET-2): when that store cannot be loaded, no socket is opened.
  defp connect(%URI{scheme: "http"} = uri, deadline) do
    Mint.HTTP.connect(
      :http,
      uri.host,
      uri.port,
      options(timeout: left(deadline), recbuf: @recbuf)
    )
  end

  defp connect(%URI{scheme: "https"} = uri, deadline) do
    case trusted_certificates() do
      {:ok, cacerts} ->
        tls = [
          timeout: left(deadline),
          recbuf: @recbuf,
          verify: :verify_peer,
          cacerts: cacerts,
          versions: [:"tlsv1.2", :"tlsv1.3"]
        ]

        Mint.HTTP.connect(:https, uri.host, uri.port, options(tls))

      :error ->
        {:error, :no_ca_store}
    end
  end

  defp options(transport_opts),
    do: [mode: :passive, protocols: [:http1], transport_opts: transport_opts]

  # The operating system's trusted certificates. OTP raises {failed_load_cacerts, reason} when it has none.
  defp trusted_certificates do
    {:ok, :public_key.cacerts_get()}
  catch
    :error, {:failed_load_cacerts, _reason} -> :error
  end

  # Sends the GET and reads the reply: the status decides once its headers are in, and only a 2xx or
  # 404 body is read (DEC-340). Returns the reply, or the error it ends in.
  defp exchange(conn, client, target, deadline) do
    headers = [
      {"accept", "application/json"},
      {"connection", "close"},
      {"user-agent", client.user_agent}
    ]

    case Mint.HTTP.request(conn, "GET", target, headers, nil) do
      {:ok, conn, _ref} -> read(conn, client, deadline, :waiting)
      {:error, _conn, reason} -> fail(client, reason)
    end
  end

  # Reads until the reply is decided. A timeout is checked before each read, so a reply that drips in
  # ends at the deadline, not one read after it.
  defp read(conn, client, deadline, state) do
    case left(deadline) do
      0 ->
        fail(client, :timeout)

      ms ->
        result = Mint.HTTP.recv(conn, 0, ms)
        received(result, client, deadline, state)
    end
  end

  # What a read gave. An error ends the reply only if the responses it came with do not finish it.
  defp received({:ok, conn, responses}, client, deadline, state) do
    case take(responses, client, state) do
      {:more, state} -> read(conn, client, deadline, state)
      {:done, reply} -> reply
    end
  end

  defp received({:error, _conn, reason, responses}, client, _deadline, state) do
    case take(responses, client, state) do
      {:more, _state} -> fail(client, reason)
      {:done, reply} -> reply
    end
  end

  defp take([], _client, state), do: {:more, state}

  defp take([response | rest], client, state) do
    case response(response, client, state) do
      {:more, state} -> take(rest, client, state)
      {:done, reply} -> {:done, reply}
    end
  end

  # The states: :waiting for a status line, :interim after a 1xx (its headers follow and are ignored),
  # {:headers, code} after a final status, {:body, code, text} for a 2xx or 404 being read, where text is
  # the bytes so far as one growing binary (DEC-340).
  # A 1xx is not the answer: the 200 after it is (RFC 9110 15.2). A 101 is the answer: it switches the
  # protocol, so its status is final, and it is upstream.
  defp response({:status, _ref, code}, _client, _state) when code in 100..199 and code != 101,
    do: {:more, :interim}

  defp response({:status, _ref, code}, _client, _state), do: {:more, {:headers, code}}

  defp response({:headers, _ref, _headers}, _client, :interim), do: {:more, :waiting}

  defp response({:headers, _ref, headers}, client, {:headers, 429}),
    do: {:done, {:error, rate_limited(client, headers)}}

  defp response({:headers, _ref, _headers}, _client, {:headers, code})
       when code in 200..299 or code == 404,
       do: {:more, {:body, code, ""}}

  defp response({:headers, _ref, _headers}, _client, {:headers, code}),
    do: {:done, {:ok, %{status: code, text: ""}}}

  # Trailers of a chunked body are not read.
  defp response({:headers, _ref, _trailers}, _client, {:body, _code, _text} = state),
    do: {:more, state}

  defp response({:data, _ref, piece}, client, {:body, code, text}) do
    if byte_size(text) + byte_size(piece) > @max_body,
      do: {:done, {:error, broken(client, "reply body is over 10 MiB")}},
      else: {:more, {:body, code, text <> piece}}
  end

  defp response({:done, _ref}, client, {:body, code, text}) do
    if String.valid?(text),
      do: {:done, {:ok, %{status: code, text: text}}},
      else: {:done, {:error, broken(client, "reply body is not UTF-8")}}
  end

  # The request failed inside the reply (a 1xx that HTTP/1.0 frames with Transfer-Encoding, RFC 9112 6.1).
  defp response({:error, _ref, reason}, client, _state), do: {:done, fail(client, reason)}

  defp left(deadline), do: max(deadline - System.monotonic_time(:millisecond), 0)

  defp fail(client, reason) do
    if timed_out?(reason), do: {:error, timeout(client)}, else: {:error, network(client)}
  end

  defp timed_out?(:timeout), do: true
  defp timed_out?(%{reason: :timeout}), do: true
  defp timed_out?(_reason), do: false

  # A 429 gives its wait in the Retry-After header when there is exactly one (DEC-343).
  defp rate_limited(client, headers) do
    retry_after =
      case for({name, value} <- headers, String.downcase(name) == "retry-after", do: value) do
        [value] -> Http.retry_after(value)
        _several_or_none -> nil
      end

    Error.new(:rate_limited, client.function, "#{client.function}: HTTP 429", "C-ERR-2",
      retry_after: retry_after
    )
  end

  defp timeout(client),
    do: Error.new(:timeout, client.function, "#{client.function}: timeout", "C-ERR-2")

  defp network(client),
    do: Error.new(:network, client.function, "#{client.function}: network", "C-ERR-2")

  defp broken(client, message),
    do: Error.new(:upstream, client.function, "#{client.function}: #{message}", "C-ERR-2")

  # DEC-348: a char the transport refuses is percent-encoded, in the base URL as it is sent. The brackets of an
  # IPv6 literal in the host stay (DEC-350); the path is sent as it is, with its own encoding.
  @doc false
  @spec wire(String.t()) :: String.t()
  def wire(url) do
    [_all, scheme, host, rest] = Regex.run(~r{\A([^:/]+://)(\[[^\]]*\]|[^/]*)(.*)\z}s, url)
    scheme <> host_text(host) <> encode(rest)
  end

  defp host_text("[" <> _rest = literal), do: literal
  defp host_text(host), do: encode(host)

  defp encode(text), do: Regex.replace(@refused, text, &:uri_string.quote/1)
end
