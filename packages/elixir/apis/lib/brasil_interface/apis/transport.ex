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
  @max_body 32 * 1024 * 1024
  # DEC-370: the kernel receive buffer of a connection (Linux doubles it). It sets the TCP window, so an 11 MiB
  # body on a 100 ms link takes 5 s with 160 KiB and 13 s with 64 KiB. It also caps the response terms one read
  # makes: without a limit 1 MB in 1-byte chunks peaks at 147 MiB, and at 160 KiB about 26 MiB.
  @recbuf 163_840
  # DEC-348: chars the transport refuses in a base URL, and a % not starting an escape.
  @refused ~r/["<>\\^`{|}\[\]]|%(?![0-9A-Fa-f]{2})/

  @doc "One try: the reply with a 2xx, 404 or other status, or the error it ends in (C-ERR-2)."
  @spec request(map(), String.t()) :: {:ok, map()} | {:error, Error.t()}
  def request(client, path) do
    deadline = System.monotonic_time(:millisecond) + client.timeout
    caller = self()
    ref = make_ref()

    # The try is not linked to the caller, and the caller traps no exits. The try starts its watcher first
    # (watch/1), which ends the try when the caller ends.
    {pid, mref} =
      spawn_monitor(fn ->
        watch(caller)
        send(caller, {ref, attempt(client, path)})
      end)

    outcome = await(pid, mref, deadline)
    collect(ref, client, outcome)
  end

  # Waits for the try to exit. At the deadline the try is killed, and its exit is awaited, so the socket is
  # closed when this returns. A kill is no crash: the log stays quiet.
  defp await(pid, mref, deadline) do
    receive do
      {:DOWN, ^mref, :process, ^pid, _reason} ->
        :exited
    after
      left(deadline) ->
        Process.exit(pid, :kill)

        receive do
          {:DOWN, ^mref, :process, ^pid, _reason} -> :timed_out
        end
    end
  end

  # The watcher ends the try when the caller ends, for any reason: a kill, a :shutdown, or a crash of a process
  # the caller is linked to. It also ends with the try, so no watcher outlives a call. A monitor on a process
  # that is already dead fires at once, so a caller that died before the watcher started is caught too.
  defp watch(caller) do
    try_pid = self()

    spawn(fn ->
      caller_ref = Process.monitor(caller)
      try_ref = Process.monitor(try_pid)

      receive do
        {:DOWN, ^caller_ref, :process, _caller, _reason} -> Process.exit(try_pid, :kill)
        {:DOWN, ^try_ref, :process, _try, _reason} -> :ok
      end
    end)
  end

  # A try sends its reply before it exits, and signals from one process keep their order, so the reply is in
  # the mailbox when the exit is seen. A reply that came just before the kill is taken, not dropped.
  defp collect(ref, client, outcome) do
    receive do
      {^ref, reply} -> reply
    after
      0 -> no_reply(client, outcome)
    end
  end

  defp no_reply(client, :timed_out), do: {:error, timeout(client)}
  defp no_reply(client, :exited), do: {:error, network(client)}

  # The try: the connection, the request and the reply. It has no timeout of its own: the caller's kill at the
  # deadline ends every step, the name lookup included (request/2). The connection is closed on every path
  # (C-NET-2). A crash is not rescued, so a bug shows in the log, and the caller gets network.
  defp attempt(client, path) do
    uri =
      client.base_url
      |> wire()
      |> URI.parse()

    case connect(uri) do
      {:ok, conn} ->
        try do
          exchange(conn, client, (uri.path || "") <> path)
        after
          Mint.HTTP.close(conn)
        end

      {:error, _reason} ->
        {:error, network(client)}
    end
  end

  # The connection to `uri`. The trusted certificates are the operating system's (C-NET-2): when that store
  # cannot be loaded, no socket is opened.
  defp connect(%URI{scheme: "http"} = uri),
    do: Mint.HTTP.connect(:http, uri.host, uri.port, options([]))

  defp connect(%URI{scheme: "https"} = uri) do
    case trusted_certificates() do
      {:ok, cacerts} ->
        tls = [verify: :verify_peer, cacerts: cacerts, versions: [:"tlsv1.2", :"tlsv1.3"]]
        Mint.HTTP.connect(:https, uri.host, uri.port, options(tls))

      :error ->
        {:error, :no_ca_store}
    end
  end

  # Mint's own timeouts are 30 s by default, so they are off: the caller's kill at the deadline is the only
  # one. The receive buffer is limited (DEC-370).
  defp options(transport_opts) do
    [
      mode: :passive,
      protocols: [:http1],
      transport_opts:
        [timeout: :infinity, send_timeout: :infinity, recbuf: @recbuf] ++ transport_opts
    ]
  end

  # The operating system's trusted certificates. OTP raises {failed_load_cacerts, reason} when it has none.
  defp trusted_certificates do
    {:ok, :public_key.cacerts_get()}
  catch
    :error, {:failed_load_cacerts, _reason} -> :error
  end

  # Sends the GET and reads the reply: the status decides once its headers are in, and only a 2xx or
  # 404 body is read (DEC-340). Returns the reply, or the error it ends in.
  defp exchange(conn, client, target) do
    headers = [
      {"accept", "application/json"},
      {"connection", "close"},
      {"user-agent", client.user_agent}
    ]

    case Mint.HTTP.request(conn, "GET", target, headers, nil) do
      {:ok, conn, _ref} -> read(conn, client, :waiting)
      {:error, _conn, _reason} -> {:error, network(client)}
    end
  end

  # Reads until the reply is decided. A read has no timeout of its own: the caller's kill ends it.
  defp read(conn, client, state) do
    conn
    |> Mint.HTTP.recv(0, :infinity)
    |> received(client, state)
  end

  defp received({:ok, conn, responses}, client, state) do
    case take(responses, client, state) do
      {:more, state} -> read(conn, client, state)
      {:done, reply} -> reply
    end
  end

  # An error ends the reply only if the responses it came with do not finish it.
  defp received({:error, _conn, _reason, responses}, client, state) do
    case take(responses, client, state) do
      {:more, _state} -> {:error, network(client)}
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
      do: {:done, {:error, broken(client, "reply body is over 32 MiB")}},
      else: {:more, {:body, code, text <> piece}}
  end

  defp response({:done, _ref}, client, {:body, code, text}) do
    if String.valid?(text),
      do: {:done, {:ok, %{status: code, text: text}}},
      else: {:done, {:error, broken(client, "reply body is not UTF-8")}}
  end

  # The request failed inside the reply (a 1xx that HTTP/1.0 frames with Transfer-Encoding, RFC 9112 6.1).
  defp response({:error, _ref, _reason}, client, _state),
    do: {:done, {:error, network(client)}}

  defp left(deadline), do: max(deadline - System.monotonic_time(:millisecond), 0)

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
