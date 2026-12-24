defmodule BrasilInterface.Apis.WireServer do
  # Local servers and helpers for the wire tests. Each one listens on a free port of 127.0.0.1,
  # and no test reaches the network. test_helper.exs loads this file, so it is not compiled into the
  # package and is not counted in its coverage.
  import ExUnit.Assertions

  alias BrasilInterface.Apis.Error
  alias BrasilInterface.Apis.Http

  # A server that accepts every connection, sends the headers of a 200 reply, then stalls the body.
  @spec stalling_server(pid()) :: no_return()
  def stalling_server(parent) do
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

  # A client that closes before it sends a request (a refused target) ends the handler quietly.
  defp stall(conn) do
    case :gen_tcp.recv(conn, 0) do
      {:ok, _request} ->
        :ok =
          :gen_tcp.send(
            conn,
            "HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Length: 100\r\n\r\n["
          )

        Process.sleep(30_000)

      {:error, _reason} ->
        :ok
    end
  end

  @spec accepted_times() :: [integer()]
  def accepted_times do
    receive do
      {:accepted, at} -> [at | accepted_times()]
    after
      100 -> []
    end
  end

  # A server that answers every connection with 503 and Retry-After: 0, and reports each accept.
  @spec unavailable_server(pid()) :: no_return()
  def unavailable_server(parent) do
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

  # Accepts each connection, reads its request, sends `head`, then sends a body that does not end.
  # `pause` is in milliseconds between the 64 KiB pieces. Reports :closed when a send fails.
  @spec endless_server(pid(), binary(), non_neg_integer()) :: no_return()
  def endless_server(parent, head, pause) do
    {:ok, socket} =
      :gen_tcp.listen(0, [:binary, active: false, reuseaddr: true, ip: {127, 0, 0, 1}])

    {:ok, port} = :inet.port(socket)
    send(parent, {:port, port})
    endless_accept(socket, parent, head, pause)
  end

  defp endless_accept(socket, parent, head, pause) do
    {:ok, conn} = :gen_tcp.accept(socket)
    {:ok, _request} = :gen_tcp.recv(conn, 0)
    :ok = :gen_tcp.send(conn, head)
    flood(conn, pause)
    send(parent, :closed)
    endless_accept(socket, parent, head, pause)
  end

  defp flood(conn, pause) do
    case :gen_tcp.send(conn, String.duplicate("a", 65_536)) do
      :ok ->
        if pause > 0, do: Process.sleep(pause)
        flood(conn, pause)

      {:error, _reason} ->
        :ok
    end
  end

  @spec response(String.t(), binary()) :: binary()
  def response(status_line, body) do
    "HTTP/1.1 #{status_line}\r\nContent-Length: #{byte_size(body)}\r\nConnection: close\r\n\r\n" <>
      body
  end

  # One GET to a fresh server that answers each request with `respond.(target)`. Gives the reply
  # and the request targets the server saw, so a test can count the tries.
  @spec get_from((String.t() -> binary()), String.t(), String.t()) :: {term(), [String.t()]}
  def get_from(respond, suffix \\ "", path \\ "/x") do
    parent = self()
    server = spawn(fn -> server(parent, respond) end)
    assert_receive {:port, port}, 5_000

    {:ok, client} =
      Http.client("ibge.listStates", "http://127.0.0.1:#{port}#{suffix}", timeout: 20_000)

    result = Http.get(client, path)
    Process.exit(server, :kill)
    {result, targets()}
  end

  defp server(parent, respond) do
    {:ok, socket} =
      :gen_tcp.listen(0, [:binary, active: false, reuseaddr: true, ip: {127, 0, 0, 1}])

    {:ok, port} = :inet.port(socket)
    send(parent, {:port, port})
    answer_each(socket, parent, respond)
  end

  defp answer_each(socket, parent, respond) do
    {:ok, conn} = :gen_tcp.accept(socket)
    {:ok, request} = :gen_tcp.recv(conn, 0)
    [_request_line, target] = Regex.run(~r/\AGET (\S+) /, request)
    send(parent, {:target, target})
    _sent = :gen_tcp.send(conn, respond.(target))
    :gen_tcp.close(conn)
    answer_each(socket, parent, respond)
  end

  # Accepts each connection in its own process. "/silent" is read and the connection closed with no
  # reply; any other path gets an empty 200 that keeps the connection open for the next request.
  @spec keep_alive_server(pid()) :: no_return()
  def keep_alive_server(parent) do
    {:ok, socket} =
      :gen_tcp.listen(0, [:binary, active: false, reuseaddr: true, ip: {127, 0, 0, 1}])

    {:ok, port} = :inet.port(socket)
    send(parent, {:port, port})
    keep_alive_accept(socket, parent)
  end

  defp keep_alive_accept(socket, parent) do
    {:ok, conn} = :gen_tcp.accept(socket)

    handler =
      spawn(fn ->
        receive do
          :own -> keep_alive_serve(conn, parent)
        end
      end)

    :ok = :gen_tcp.controlling_process(conn, handler)
    send(handler, :own)
    keep_alive_accept(socket, parent)
  end

  defp keep_alive_serve(conn, parent) do
    case :gen_tcp.recv(conn, 0, 5_000) do
      {:ok, request} ->
        [_request_line, target] = Regex.run(~r/\AGET (\S+) /, request)
        send(parent, {:target, target})

        if target == "/silent" do
          :gen_tcp.close(conn)
        else
          _sent = :gen_tcp.send(conn, "HTTP/1.1 200 OK\r\nContent-Length: 0\r\n\r\n")
          keep_alive_serve(conn, parent)
        end

      {:error, _reason} ->
        :gen_tcp.close(conn)
    end
  end

  # A 200 whose body never ends, sent one byte every 50 ms.
  @spec dripping(pid()) :: term()
  def dripping(parent) do
    {:ok, socket} =
      :gen_tcp.listen(0, [:binary, active: false, reuseaddr: true, ip: {127, 0, 0, 1}])

    {:ok, port} = :inet.port(socket)
    send(parent, {:port, port})
    {:ok, conn} = :gen_tcp.accept(socket)
    {:ok, _request} = :gen_tcp.recv(conn, 0)
    :ok = :gen_tcp.send(conn, "HTTP/1.1 200 OK\r\nContent-Length: 1000\r\n\r\n")
    drip(conn)
  end

  defp drip(conn) do
    case :gen_tcp.send(conn, "[") do
      :ok ->
        Process.sleep(50)
        drip(conn)

      {:error, _reason} ->
        :ok
    end
  end

  # A reply that stops after its headers, and reports when the client has closed the connection.
  @spec stalled_until_closed(pid()) :: term()
  def stalled_until_closed(parent) do
    {:ok, socket} =
      :gen_tcp.listen(0, [:binary, active: false, reuseaddr: true, ip: {127, 0, 0, 1}])

    {:ok, port} = :inet.port(socket)
    send(parent, {:port, port})
    {:ok, conn} = :gen_tcp.accept(socket)
    {:ok, _request} = :gen_tcp.recv(conn, 0)
    send(parent, :accepted)
    :ok = :gen_tcp.send(conn, "HTTP/1.1 200 OK\r\nContent-Length: 100\r\n\r\n[")
    _closed = :gen_tcp.recv(conn, 0)
    send(parent, :closed)
  end

  # A reply that does not close the connection, which the client must close itself.
  @spec held_open(pid()) :: term()
  def held_open(parent) do
    {:ok, socket} =
      :gen_tcp.listen(0, [:binary, active: false, reuseaddr: true, ip: {127, 0, 0, 1}])

    {:ok, port} = :inet.port(socket)
    send(parent, {:port, port})
    {:ok, conn} = :gen_tcp.accept(socket)
    {:ok, _request} = :gen_tcp.recv(conn, 0)
    :ok = :gen_tcp.send(conn, "HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\n[]")
    _closed = :gen_tcp.recv(conn, 0, 5_000)
    send(parent, :client_closed)
  end

  # Accepts one connection, whatever it sends, and reports :closed once the client has closed it.
  @spec closed_after_accept(pid()) :: term()
  def closed_after_accept(parent) do
    {:ok, socket} =
      :gen_tcp.listen(0, [:binary, active: false, reuseaddr: true, ip: {127, 0, 0, 1}])

    {:ok, port} = :inet.port(socket)
    send(parent, {:port, port})
    {:ok, conn} = :gen_tcp.accept(socket)
    drain_until_closed(conn)
    send(parent, :closed)
  end

  defp drain_until_closed(conn) do
    case :gen_tcp.recv(conn, 0) do
      {:ok, _bytes} -> drain_until_closed(conn)
      {:error, _reason} -> :ok
    end
  end

  # Accepts one connection, reads its request, waits `ms`, then sends an empty 200 and closes.
  @spec answer_after(pid(), non_neg_integer()) :: term()
  def answer_after(parent, ms) do
    {:ok, socket} =
      :gen_tcp.listen(0, [:binary, active: false, reuseaddr: true, ip: {127, 0, 0, 1}])

    {:ok, port} = :inet.port(socket)
    send(parent, {:port, port})
    {:ok, conn} = :gen_tcp.accept(socket)
    {:ok, _request} = :gen_tcp.recv(conn, 0)
    Process.sleep(ms)
    _sent = :gen_tcp.send(conn, response("200 OK", "[]"))
    :gen_tcp.close(conn)
  end

  @spec targets() :: [String.t()]
  def targets do
    receive do
      {:target, target} -> [target | targets()]
    after
      100 -> []
    end
  end

  @spec kind(term()) :: atom()
  def kind({:ok, _reply}), do: :ok
  def kind({:error, %Error{kind: kind}}), do: kind

  @spec size_of(term()) :: non_neg_integer() | nil
  def size_of({:ok, %{text: text}}), do: byte_size(text)
  def size_of(_result), do: nil
end
