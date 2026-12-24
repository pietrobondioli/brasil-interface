defmodule BrasilInterface.Apis.HttpWireTest do
  use ExUnit.Case, async: true

  import BrasilInterface.Apis.WireServer

  alias BrasilInterface.Apis.Error
  alias BrasilInterface.Apis.Http
  alias BrasilInterface.Apis.Transport

  @default "https://api.example.test/"

  test "timeout covers the whole request, body included: a reply stalled after its headers ends at the deadline" do
    parent = self()
    server = spawn(fn -> stalling_server(parent) end)
    assert_receive {:port, port}, 5_000
    {:ok, client} = Http.client("ibge.listStates", "http://127.0.0.1:#{port}", timeout: 300)

    assert {:error, %Error{kind: :timeout}} = Http.get(client, "/x")

    # Each try ends at the deadline, then waits 1 s, then 2 s before the next (C-NET-3).
    assert [first, second, third] = accepted_times()
    assert_in_delta second - first - 1000, 300, 250
    assert_in_delta third - second - 2000, 300, 250
    Process.exit(server, :kill)
  end

  test "a 503 with Retry-After is retried by the client alone: the first try and two retries (C-NET-3)" do
    parent = self()
    server = spawn(fn -> unavailable_server(parent) end)
    assert_receive {:port, port}, 5_000
    {:ok, client} = Http.client("ibge.listStates", "http://127.0.0.1:#{port}", timeout: 5_000)

    assert {:error, %Error{kind: :upstream}} = Http.get(client, "/x")

    # The client waits 1 s and then 2 s, and sends nothing more.
    assert [first, second, third] = accepted_times()
    assert_in_delta second - first, 1000, 250
    assert_in_delta third - second, 2000, 250
    Process.exit(server, :kill)
  end

  test "a Retry-After time that is not a time is no value, and does not crash (C-NET-3)" do
    assert Http.retry_after("Sun, 06 Nov 1994 ::::::::" <> " GMT") == nil
    assert Http.retry_after("Sun, 06 Nov 1994 1:2:3:4:" <> " GMT") == nil
    assert Http.retry_after("Sun Nov  6 ::::::::" <> " 1994") == nil
  end

  test "Retry-After in seconds is capped at 2147483647, and a date beyond it has no value (DEC-343)" do
    assert Http.retry_after("2147483647") == 2_147_483_647
    assert Http.retry_after("2147483648") == nil
    assert Http.retry_after("99999999999999999999") == nil
    assert Http.retry_after("Fri, 31 Dec 9999 23:59:59 GMT") == nil
  end

  test "a refused URL char is percent-encoded in the request target (DEC-348)" do
    {result, targets} = get_from(fn _target -> response("200 OK", "") end, "/a{b|c%zz")

    assert {:ok, _reply} = result
    assert targets == ["/a%7Bb%7Cc%25zz/x"]
  end

  test "the scheme is ASCII letters in any case, with no Unicode case folding (DEC-349)" do
    assert {:ok, _client} = Http.client("ibge.listStates", "HtTpS://api.example.test", [])

    assert {:error, %Error{kind: :invalid_argument}} =
             Http.client("ibge.listStates", "htt\u017Fs://api.example.test", [])
  end

  test "a host with an underscore and an IPv6 literal in brackets are accepted (DEC-350)" do
    assert {:ok, _client} = Http.client("ibge.listStates", "http://my_host.test:8080", [])
    assert {:ok, _client} = Http.client("ibge.listStates", "https://[::1]:8443/api", [])
  end

  test "brackets are only for an IPv6 address, with at most a port after them (DEC-350)" do
    for url <- [
          "http://[abc]:80",
          "http://[::1]x:80",
          "http://[::1",
          "http://a]b:80",
          "http://[::1]:80:90",
          "http://example.com:80:90"
        ] do
      assert {:error, %Error{kind: :invalid_argument, field: "baseUrl"}} =
               Http.client("ibge.listStates", @default, base_url: url)
    end
  end

  test "the request keeps the brackets of an IPv6 host, and brackets in the path are percent-encoded (DEC-350, DEC-348)" do
    assert Transport.wire("http://[::1]:8443/a[b]") == "http://[::1]:8443/a%5Bb%5D"
  end

  # DEC-347: each try is one request on a new connection, so three tries (the client's own retries)
  # make three requests, and Mint never sends a request again.
  test "a connection the server closes with no reply is retried: three requests, no resend (DEC-347)" do
    parent = self()
    server = spawn(fn -> keep_alive_server(parent) end)
    assert_receive {:port, port}, 5_000
    {:ok, client} = Http.client("ibge.listStates", "http://127.0.0.1:#{port}", timeout: 5_000)

    assert {:ok, _reply} = Http.get(client, "/ok")
    assert {:error, %Error{kind: :network}} = Http.get(client, "/silent")

    assert Enum.count(targets(), &(&1 == "/silent")) == 3
    Process.exit(server, :kill)
  end

  test "a baseUrl with user info, a backslash, a dot segment or a bad port is invalid_argument, and never shows the user info" do
    for url <- [
          "https://user:secret@api.example.test",
          "https://api.example.test\\x",
          "https://api.example.test:08080",
          "https://api.example.test:",
          "https://api.example.test:65536",
          "https://api.example.test/a/../b",
          "https://api.example.test/./b",
          "https://api.example.test/%2e%2E/b",
          "https://api.example.test%41"
        ] do
      assert {:error, %Error{kind: :invalid_argument, field: "baseUrl"} = error} =
               Http.client("ibge.listStates", @default, base_url: url)

      refute error.message =~ "user"
      refute error.message =~ "secret"
    end
  end

  test "a Retry-After date has one of the seven weekday names (DEC-344)" do
    assert Http.retry_after("Xyz, 06 Nov 1994 08:49:37 GMT") == nil
    assert Http.retry_after("Xyzday, 06-Nov-94 08:49:37 GMT") == nil
    assert Http.retry_after("Xyz Nov  6 08:49:37 1994") == nil
  end

  test "an IPv6 literal host is reached over IPv6 (DEC-350)" do
    case :gen_tcp.listen(0, [
           :binary,
           :inet6,
           active: false,
           reuseaddr: true,
           ip: {0, 0, 0, 0, 0, 0, 0, 1}
         ]) do
      {:ok, socket} ->
        {:ok, port} = :inet.port(socket)

        spawn(fn ->
          for _call <- 1..2 do
            {:ok, conn} = :gen_tcp.accept(socket)
            {:ok, _request} = :gen_tcp.recv(conn, 0)
            :ok = :gen_tcp.send(conn, response("200 OK", "[]"))
            :gen_tcp.close(conn)
          end
        end)

        {:ok, client} =
          Http.client("ibge.listStates", @default,
            base_url: "http://[::1]:#{port}",
            timeout: 5_000
          )

        # The second call reuses the same route.
        assert {:ok, %{status: 200}} = Http.get(client, "/x")
        assert {:ok, %{status: 200}} = Http.get(client, "/x")
        :gen_tcp.close(socket)

      {:error, _reason} ->
        # This machine has no IPv6 loopback, so there is no socket to reach.
        :ok
    end
  end

  test "an https IPv6 literal is reached over IPv6, so a refused connection is network (DEC-350)" do
    {:ok, client} = Http.client("ibge.listStates", "https://[::1]:1", timeout: 1_000)

    assert {:error, %Error{kind: :network}} = Transport.request(client, "/x")
  end

  test "a request target that Mint refuses is a network error (C-ERR-2)" do
    parent = self()
    server = spawn(fn -> stalling_server(parent) end)
    assert_receive {:port, port}, 5_000
    {:ok, client} = Http.client("ibge.listStates", "http://127.0.0.1:#{port}", timeout: 5_000)

    assert {:error, %Error{kind: :network}} = Transport.request(client, "/a b")
    Process.exit(server, :kill)
  end
end
