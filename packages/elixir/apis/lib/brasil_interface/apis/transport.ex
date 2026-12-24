# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Apis.Transport do
  @moduledoc false
  # One try of a GET over Mint (C-NET-2, C-NET-6): HTTP/1.1, passive mode, one connection per request,
  # closed after the reply in every path. One deadline covers DNS, connect, TLS, send and the reading of
  # the reply. The retries are in BrasilInterface.Apis.Http. Nothing here calls a live service.

  alias BrasilInterface.Apis.Error
  alias BrasilInterface.Apis.Http

  # DEC-340: a 2xx or 404 body is read up to this many bytes, and must be UTF-8 (DEC-341).
  @max_body 10 * 1024 * 1024
  # DEC-348: chars the transport refuses in a base URL, and a % not starting an escape.
  @refused ~r/["<>\\^`{|}\[\]]|%(?![0-9A-Fa-f]{2})/

  @doc "One try: the reply with a 2xx, 404 or other status, or the error it ends in (C-ERR-2)."
  @spec request(map(), String.t()) :: {:ok, map()} | {:error, Error.t()}
  def request(client, path) do
    deadline = System.monotonic_time(:millisecond) + client.timeout
    base = wire(client.base_url)
    uri = URI.parse(base)

    case open(uri, deadline) do
      {:ok, conn} ->
        # The connection is closed on every path: the reply, an error, a timeout or a raise.
        try do
          exchange(conn, client, (uri.path || "") <> path, deadline)
        after
          Mint.HTTP.close(conn)
        end

      {:error, reason} ->
        fail(client, reason)
    end
  end

  # The connection for `uri`. For https, the TCP connect (DNS included) gets the time left, and the TLS
  # handshake then gets the time left after it: Mint.HTTP.connect/4 would give the handshake the whole
  # timeout again, so one request could take twice its limit.
  defp open(%URI{scheme: "http"} = uri, deadline) do
    Mint.HTTP.connect(:http, uri.host, uri.port,
      mode: :passive,
      protocols: [:http1],
      transport_opts: [
        timeout: left(deadline),
        send_timeout: left(deadline),
        send_timeout_close: true
      ]
    )
  end

  defp open(%URI{scheme: "https"} = uri, deadline) do
    with {:ok, socket} <- tcp(uri.host, uri.port, deadline) do
      tls(socket, uri.host, uri.port, deadline)
    end
  end

  # The socket of a TCP connect. The timeout covers a name lookup too: :gen_tcp gives the resolver the time left.
  defp tcp(host, port, deadline) do
    {address, family} = address(host)

    :gen_tcp.connect(
      address,
      port,
      [
        family,
        :binary,
        active: false,
        packet: :raw,
        send_timeout: left(deadline),
        send_timeout_close: true
      ],
      left(deadline)
    )
  end

  # The IP of an IPv4 or IPv6 literal, else the host name for the resolver (DEC-350: an IPv6 literal
  # connects over IPv6, a name over IPv4 as before).
  defp address(host) do
    charlist = String.to_charlist(host)

    case :inet.parse_address(charlist) do
      {:ok, {_a, _b, _c, _d} = ip} -> {ip, :inet}
      {:ok, {_a, _b, _c, _d, _e, _f, _g, _h} = ip} -> {ip, :inet6}
      {:error, _reason} -> {String.to_charlist(host), :inet}
    end
  end

  # TLS 1.2 or newer, certificates and host name checked against the operating system's trusted
  # certificates (C-NET-2). Mint.HTTP.upgrade/6 is @doc false in Mint 1.12.1; it starts TLS on the open
  # socket with the time left.
  defp tls(socket, host, port, deadline) do
    opts = [
      mode: :passive,
      protocols: [:http1],
      transport_opts: [
        timeout: left(deadline),
        verify: :verify_peer,
        cacerts: :public_key.cacerts_get(),
        versions: [:"tlsv1.2", :"tlsv1.3"],
        customize_hostname_check: [
          match_fun: :public_key.pkix_verify_hostname_match_fun(:https)
        ]
      ]
    ]

    case Mint.HTTP.upgrade(:http, socket, :https, host, port, opts) do
      {:ok, conn} ->
        {:ok, conn}

      {:error, reason} ->
        :gen_tcp.close(socket)
        {:error, reason}
    end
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
  # {:headers, code} after a final status, {:body, code, pieces, size} for a 2xx or 404 being read.
  # A 1xx is not the answer: the 200 after it is (RFC 9110 15.2).
  defp response({:status, _ref, code}, _client, _state) when code in 100..199,
    do: {:more, :interim}

  defp response({:status, _ref, code}, _client, _state), do: {:more, {:headers, code}}

  defp response({:headers, _ref, _headers}, _client, :interim), do: {:more, :waiting}

  defp response({:headers, _ref, headers}, client, {:headers, 429}),
    do: {:done, {:error, rate_limited(client, headers)}}

  defp response({:headers, _ref, _headers}, _client, {:headers, code})
       when code in 200..299 or code == 404,
       do: {:more, {:body, code, [], 0}}

  defp response({:headers, _ref, _headers}, _client, {:headers, code}),
    do: {:done, {:ok, %{status: code, text: ""}}}

  # Trailers of a chunked body are not read.
  defp response({:headers, _ref, _trailers}, _client, {:body, _code, _pieces, _size} = state),
    do: {:more, state}

  defp response({:data, _ref, piece}, client, {:body, code, pieces, size}) do
    size = size + byte_size(piece)

    if size > @max_body,
      do: {:done, {:error, broken(client, "reply body is over 10 MiB")}},
      else: {:more, {:body, code, [pieces, piece], size}}
  end

  defp response({:done, _ref}, client, {:body, code, pieces, _size}) do
    text = IO.iodata_to_binary(pieces)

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
