defmodule BrasilInterface.Apis.HttpTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Apis.Error
  alias BrasilInterface.Apis.Http

  @default "https://api.example.test/"

  test "numbers_as_text keeps each number as its text, and leaves a string alone" do
    assert Http.json(~s({"v": 0.0000001, "w": "1e-3"}), true) == %{
             "v" => %{"\u0001" => "0.0000001"},
             "w" => "1e-3"
           }
  end

  test "an unclosed string is copied whole, in linear time" do
    unclosed = "\"" <> String.duplicate("\\\"", 100_000)
    assert Http.numbers_as_text(unclosed) == unclosed
  end

  test "Retry-After as seconds" do
    assert Http.retry_after("120") == 120
    assert Http.retry_after("0") == 0
  end

  test "Retry-After as an HTTP date in the future counts the seconds left" do
    date = future_date(60)
    assert Http.retry_after(date) in 58..60
  end

  test "Retry-After as an HTTP date in the past is 0" do
    assert Http.retry_after("Sun, 06 Nov 1994 08:49:37 GMT") == 0
  end

  test "Retry-After in neither form, or absent, gives no value" do
    assert Http.retry_after("soon") == nil
    assert Http.retry_after("Sun, 06 Xyz 1994 08:49:37 GMT") == nil
    assert Http.retry_after("Sun, 31 Feb 2024 08:49:37 GMT") == nil
    assert Http.retry_after("Sun, 06 Nov 1994 25:49:37 GMT") == nil
    assert Http.retry_after(nil) == nil
  end

  test "Retry-After takes the three HTTP date forms, and spaces and tabs around it" do
    assert Http.retry_after("Sunday, 06-Nov-94 08:49:37 GMT") == 0
    assert Http.retry_after("Sun Nov  6 08:49:37 1994") == 0
    assert Http.retry_after(" \t120\t ") == 120
    assert Http.retry_after(" Sun, 06 Nov 1994 08:49:37 GMT\t") == 0
  end

  test "a two-digit year is in this century, or the last one when that is over 50 years ahead" do
    assert Http.retry_after("Sunday, 06-Nov-50 08:49:37 GMT") > 0
    assert Http.retry_after("Sunday, 06-Nov-99 08:49:37 GMT") == 0
  end

  test "the default client has the default base URL, timeout and User-Agent, without a final slash" do
    assert {:ok, client} = Http.client("ibge.listStates", @default, [])
    assert client.base_url == "https://api.example.test"
    assert client.timeout == 10_000
    assert client.user_agent == "brasil-interface/0.1.0"
  end

  test "client options replace the defaults, and a very long timeout is clamped" do
    opts = [base_url: "http://127.0.0.1:9/", timeout: 1, user_agent: "x"]
    assert {:ok, client} = Http.client("ibge.listStates", @default, opts)
    assert {client.base_url, client.timeout, client.user_agent} == {"http://127.0.0.1:9", 1, "x"}

    assert {:ok, %{timeout: 2_147_483_647}} =
             Http.client("ibge.listStates", @default, timeout: 10_000_000_000_000)

    assert {:ok, %{timeout: 10_000}} = Http.client("ibge.listStates", @default, timeout: nil)
  end

  test "a bad client option is invalid_argument before any request" do
    for opts <- [
          [nope: 1],
          [timeout: 0],
          [timeout: -1],
          [timeout: 1.5],
          [base_url: 3],
          [user_agent: 3]
        ] do
      assert {:error, %Error{kind: :invalid_argument, function: "ibge.listStates"}} =
               Http.client("ibge.listStates", @default, opts)
    end
  end

  test "a baseUrl that is not an absolute http or https URL is invalid_argument before any request" do
    for url <- [
          "",
          "api.example.test",
          "/relative",
          "ftp://api.example.test",
          "https://",
          "https:host",
          "https:///host",
          "https://api.example.test?",
          "https://api.example.test#",
          "https://api.example.test/v1?x=1",
          "https://api.example.test:0"
        ] do
      assert {:error, %Error{kind: :invalid_argument}} =
               Http.client("ibge.listStates", @default, base_url: url)
    end
  end

  test "an absolute http or https baseUrl is accepted, without its final slash" do
    assert {:ok, %{base_url: "https://api.example.test/v1"}} =
             Http.client("ibge.listStates", @default, base_url: "https://api.example.test/v1/")
  end

  test "shaped gives the value, or the shape error it raises" do
    assert Http.shaped("f", fn -> 1 end) == {:ok, 1}

    assert {:error, %Error{kind: :upstream}} =
             Http.shaped("f", fn -> raise Error.new(:upstream, "f", "f: shape", "C-ERR-2") end)
  end

  test "json gives nil for text that is not JSON" do
    assert Http.json(~s({"a":1})) == %{"a" => 1}
    assert Http.json("not json") == nil
  end

  # A server that accepts every connection, sends the headers of a 200 reply, then stalls the body.
  defp stalling_server(parent) do
    {:ok, socket} =
      :gen_tcp.listen(0, [:binary, active: false, reuseaddr: true, ip: {127, 0, 0, 1}])

    {:ok, port} = :inet.port(socket)
    send(parent, {:port, port})
    stall_accept(socket, parent)
  end

  defp stall_accept(socket, parent) do
    {:ok, conn} = :gen_tcp.accept(socket)
    send(parent, {:accepted, System.monotonic_time(:millisecond)})

    handler =
      spawn(fn ->
        receive do
          :own -> stall(conn)
        end
      end)

    :ok = :gen_tcp.controlling_process(conn, handler)
    send(handler, :own)
    stall_accept(socket, parent)
  end

  defp stall(conn) do
    {:ok, _request} = :gen_tcp.recv(conn, 0)

    :ok =
      :gen_tcp.send(conn, "HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Length: 100\r\n\r\n[")

    Process.sleep(30_000)
  end

  defp accepted_times do
    receive do
      {:accepted, at} -> [at | accepted_times()]
    after
      100 -> []
    end
  end

  defp future_date(seconds) do
    {{y, m, d}, {hh, mm, ss}} =
      :calendar.gregorian_seconds_to_datetime(
        :calendar.datetime_to_gregorian_seconds(:calendar.universal_time()) + seconds
      )

    weekday = :calendar.day_of_the_week(y, m, d)
    day = Enum.at(~w(Mon Tue Wed Thu Fri Sat Sun), weekday - 1)
    month = Enum.at(~w(Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec), m - 1)

    text =
      :io_lib.format("~s, ~2..0B ~s ~4..0B ~2..0B:~2..0B:~2..0B GMT", [
        day,
        d,
        month,
        y,
        hh,
        mm,
        ss
      ])

    List.to_string(text)
  end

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

    # httpc would resend at once on its own; the client waits 1 s and then 2 s, and nothing more.
    assert [first, second, third] = accepted_times()
    assert_in_delta second - first, 1000, 250
    assert_in_delta third - second, 2000, 250
    Process.exit(server, :kill)
  end

  # A server that answers every connection with 503 and Retry-After: 0, and reports each accept.
  defp unavailable_server(parent) do
    {:ok, socket} =
      :gen_tcp.listen(0, [:binary, active: false, reuseaddr: true, ip: {127, 0, 0, 1}])

    {:ok, port} = :inet.port(socket)
    send(parent, {:port, port})
    unavailable_accept(socket, parent)
  end

  defp unavailable_accept(socket, parent) do
    {:ok, conn} = :gen_tcp.accept(socket)
    send(parent, {:accepted, System.monotonic_time(:millisecond)})
    {:ok, _request} = :gen_tcp.recv(conn, 0)

    :ok =
      :gen_tcp.send(
        conn,
        "HTTP/1.1 503 Service Unavailable\r\nRetry-After: 0\r\nContent-Length: 0\r\nConnection: close\r\n\r\n"
      )

    :ok = :gen_tcp.close(conn)
    unavailable_accept(socket, parent)
  end
end
