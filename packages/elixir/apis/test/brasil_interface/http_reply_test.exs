defmodule BrasilInterface.Apis.HttpReplyTest do
  # The replies a hostile local server sends: a body that never ends, a stalled or cut body, 1xx
  # replies, two replies in one packet, a drip, a caller that is killed (DEC-340, DEC-341, C-NET-2).
  use ExUnit.Case, async: true

  import BrasilInterface.Apis.WireServer

  alias BrasilInterface.Apis.Error
  alias BrasilInterface.Apis.Http
  alias BrasilInterface.Apis.Transport

  @limit 32 * 1024 * 1024

  test "a 2xx body over 32 MiB is upstream, with no retry (DEC-340)" do
    body = String.duplicate("a", @limit + 1)
    {result, targets} = get_from(fn _target -> response("200 OK", body) end)

    assert kind(result) == :upstream
    assert length(targets) == 1
  end

  test "a valid 11 MiB reply is read in full (DEC-340)" do
    body = "[\"" <> String.duplicate("a", 11 * 1024 * 1024 - 4) <> "\"]"
    {result, targets} = get_from(fn _target -> response("200 OK", body) end)

    assert size_of(result) == byte_size(body)
    assert length(targets) == 1
  end

  test "a 2xx body of exactly 32 MiB is read (DEC-340)" do
    body = String.duplicate("a", @limit)
    {result, _targets} = get_from(fn _target -> response("200 OK", body) end)

    assert size_of(result) == @limit
  end

  test "a 404 body over 32 MiB is upstream, not not_found, and is not retried (DEC-340)" do
    body = String.duplicate("a", @limit + 1)
    {result, targets} = get_from(fn _target -> response("404 Not Found", body) end)

    assert kind(result) == :upstream
    assert length(targets) == 1
  end

  test "a 2xx body that is not valid UTF-8 is upstream, with no retry (DEC-341)" do
    {result, targets} = get_from(fn _target -> response("200 OK", <<0xFF, 0xFE>>) end)

    assert kind(result) == :upstream
    assert length(targets) == 1
  end

  test "a 404 body that is not valid UTF-8 is upstream (DEC-341)" do
    {result, targets} = get_from(fn _target -> response("404 Not Found", <<0xFF>>) end)

    assert kind(result) == :upstream
    assert length(targets) == 1
  end

  test "a body cut short, or a chunked body without its last chunk, is a network error after two retries" do
    short = "HTTP/1.1 200 OK\r\nContent-Length: 100\r\nConnection: close\r\n\r\n[]"

    chunked =
      "HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\nConnection: close\r\n\r\n2\r\n[]\r\n"

    for reply <- [short, chunked] do
      {result, targets} = get_from(fn _target -> reply end)
      assert kind(result) == :network
      assert length(targets) == 3
    end
  end

  test "a byte order mark is kept, so the body is not JSON (DEC-341)" do
    {result, targets} =
      get_from(fn _target -> response("200 OK", <<0xEF, 0xBB, 0xBF>> <> "[]") end)

    assert {:ok, %{text: text}} = result
    assert Http.json(text) == nil
    assert length(targets) == 1
  end

  test "a 2xx body that never ends is cut off at 32 MiB, and its connection is closed (DEC-340)" do
    parent = self()
    head = "HTTP/1.1 200 OK\r\nContent-Length: 1000000000000\r\nConnection: close\r\n\r\n"
    server = spawn(fn -> endless_server(parent, head, 0) end)
    assert_receive {:port, port}, 5_000
    {:ok, client} = Http.client("ibge.listStates", "http://127.0.0.1:#{port}", timeout: 20_000)

    assert {:error, %Error{kind: :upstream}} = Http.get(client, "/x")
    assert_receive :closed, 5_000
    Process.exit(server, :kill)
  end

  test "a 429 body that never ends is rate_limited at its headers: one request, and the connection is closed (DEC-340)" do
    parent = self()

    head =
      "HTTP/1.1 429 Too Many Requests\r\nContent-Length: 1000000000000\r\nConnection: close\r\n\r\n"

    server = spawn(fn -> endless_server(parent, head, 20) end)
    assert_receive {:port, port}, 5_000
    {:ok, client} = Http.client("ibge.listStates", "http://127.0.0.1:#{port}", timeout: 20_000)

    assert {:error, %Error{kind: :rate_limited, retry_after: nil}} = Http.get(client, "/x")
    assert_receive :closed, 5_000
    Process.exit(server, :kill)
  end

  test "a 500 body that never ends is upstream at its headers: one request, and the connection is closed (DEC-340)" do
    parent = self()

    head =
      "HTTP/1.1 500 Internal Server Error\r\nContent-Length: 1000000000000\r\nConnection: close\r\n\r\n"

    server = spawn(fn -> endless_server(parent, head, 0) end)
    assert_receive {:port, port}, 5_000
    {:ok, client} = Http.client("ibge.listStates", "http://127.0.0.1:#{port}", timeout: 20_000)

    assert {:error, %Error{kind: :upstream}} = Http.get(client, "/x")
    assert_receive :closed, 5_000
    Process.exit(server, :kill)
  end

  test "a 429 gives its Retry-After wait when there is one header, and none when there are two (DEC-343)" do
    reply = fn headers ->
      "HTTP/1.1 429 Too Many Requests\r\n" <>
        headers <> "Content-Length: 0\r\nConnection: close\r\n\r\n"
    end

    {one, _targets} = get_from(fn _target -> reply.("Retry-After: 7\r\n") end)
    assert {:error, %Error{kind: :rate_limited, retry_after: 7}} = one

    {two, _targets} = get_from(fn _target -> reply.("Retry-After: 5\r\nRetry-After: 9\r\n") end)
    assert {:error, %Error{kind: :rate_limited, retry_after: nil}} = two
  end

  test "a 101 reply is upstream, with no retry: it switches the protocol, so it is the answer (RFC 9110 15.2.2)" do
    reply =
      "HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n\r\nbytes"

    {result, targets} = get_from(fn _target -> reply end)

    assert kind(result) == :upstream
    assert length(targets) == 1
  end

  test "a 1xx before the 200 is not the answer: the 200 is read (RFC 9110 15.2)" do
    reply =
      "HTTP/1.1 103 Early Hints\r\nLink: </a>; rel=preload\r\n\r\n" <>
        response("200 OK", "[]")

    {result, targets} = get_from(fn _target -> reply end)

    assert {:ok, %{status: 200, text: "[]"}} = result
    assert length(targets) == 1
  end

  test "two replies in one packet give the first, and the second is not read" do
    reply = response("200 OK", "[]") <> response("500 Internal Server Error", "")
    {result, targets} = get_from(fn _target -> reply end)

    assert {:ok, %{status: 200, text: "[]"}} = result
    assert length(targets) == 1
  end

  test "bytes after a keep-alive reply do not change the reply (junk after the body)" do
    reply = "HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\n[]" <> "junk\r\n\r\n"
    {result, _targets} = get_from(fn _target -> reply end)

    assert {:ok, %{status: 200, text: "[]"}} = result
  end

  test "a chunked body with trailers is read, and the trailers are not part of it" do
    reply =
      "HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\nConnection: close\r\n\r\n" <>
        "2\r\n[]\r\n0\r\nX-Trailer: 1\r\n\r\n"

    {result, _targets} = get_from(fn _target -> reply end)

    assert {:ok, %{status: 200, text: "[]"}} = result
  end

  test "a 1xx in an HTTP/1.0 reply with Transfer-Encoding is a network error (RFC 9112 6.1)" do
    {result, targets} =
      get_from(fn _target -> "HTTP/1.0 103 Early Hints\r\nTransfer-Encoding: chunked\r\n\r\n" end)

    assert kind(result) == :network
    assert length(targets) == 3
  end

  test "a reply that drips in ends at the deadline, not one read after it (C-NET-2)" do
    parent = self()
    server = spawn(fn -> dripping(parent) end)
    assert_receive {:port, port}, 5_000
    {:ok, client} = Http.client("ibge.listStates", "http://127.0.0.1:#{port}", timeout: 300)

    started = System.monotonic_time(:millisecond)
    assert {:error, %Error{kind: :timeout}} = Transport.request(client, "/x")
    assert System.monotonic_time(:millisecond) - started < 800
    assert {:messages, []} = Process.info(self(), :messages)
    Process.exit(server, :kill)
  end

  test "a caller that is killed closes its connection (C-NET-2)" do
    parent = self()
    server = spawn(fn -> stalled_until_closed(parent) end)
    assert_receive {:port, port}, 5_000
    {:ok, client} = Http.client("ibge.listStates", "http://127.0.0.1:#{port}", timeout: 20_000)

    caller = spawn(fn -> Transport.request(client, "/x") end)
    assert_receive :accepted, 5_000
    Process.exit(caller, :kill)
    assert_receive :closed, 5_000
    Process.exit(server, :kill)
  end

  test "the connection is closed after a reply that the server keeps open (C-NET-2)" do
    parent = self()
    server = spawn(fn -> held_open(parent) end)
    assert_receive {:port, port}, 5_000
    {:ok, client} = Http.client("ibge.listStates", "http://127.0.0.1:#{port}", timeout: 5_000)

    assert {:ok, %{status: 200, text: "[]"}} = Transport.request(client, "/x")
    assert_receive :client_closed, 5_000
    Process.exit(server, :kill)
  end

  test "a connection that is refused is a network error, with no reply (C-ERR-2)" do
    client = %{function: "x.y", base_url: "http://127.0.0.1:1", timeout: 1_000, user_agent: "x"}

    assert {:error, %Error{kind: :network}} = Transport.request(client, "/x")
  end

  test "a reply still coming when the deadline passes ends there, even with its bytes already in (C-NET-2)" do
    parent = self()
    server = spawn(fn -> interim_flood(parent, 50_000) end)
    assert_receive {:port, port}, 5_000
    {:ok, client} = Http.client("ibge.listStates", "http://127.0.0.1:#{port}", timeout: 5)

    assert {:error, %Error{kind: :timeout}} = Transport.request(client, "/x")
    Process.exit(server, :kill)
  end

  # Sends `count` interim 103 replies in one packet and no final reply, then waits until the client closes.
  defp interim_flood(parent, count) do
    {:ok, socket} =
      :gen_tcp.listen(0, [:binary, active: false, reuseaddr: true, ip: {127, 0, 0, 1}])

    {:ok, port} = :inet.port(socket)
    send(parent, {:port, port})
    {:ok, conn} = :gen_tcp.accept(socket)
    {:ok, _request} = :gen_tcp.recv(conn, 0)
    :ok = :gen_tcp.send(conn, String.duplicate("HTTP/1.1 103 Early Hints\r\n\r\n", count))
    _closed = :gen_tcp.recv(conn, 0)
  end
end
