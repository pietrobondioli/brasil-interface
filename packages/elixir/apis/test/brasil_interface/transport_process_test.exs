defmodule BrasilInterface.Apis.TransportProcessTest do
  # What a call leaves behind (DEC-370): no message in the caller's mailbox, no monitor it did not have, and no
  # try or watcher alive once the call has returned. A caller that is killed, shut down, or linked to a crash
  # ends at once, and its try ends with it. Not async: the leftover check looks at every process, so no other
  # test runs beside it.
  use ExUnit.Case, async: false

  import BrasilInterface.Apis.WireServer

  alias BrasilInterface.Apis.Error
  alias BrasilInterface.Apis.Http
  alias BrasilInterface.Apis.Transport

  # The VM starts its name resolver helpers on the first lookup, and keeps them. A first call that starts them
  # would look like a process left behind, so one call to a refused port starts them here.
  setup_all do
    {:ok, refused} = Http.client("ibge.listStates", "http://127.0.0.1:1", timeout: 1_000)
    assert {:error, %Error{kind: :network}} = Transport.request(refused, "/x")
    :ok
  end

  test "a reply that comes around the deadline leaves no message in the caller, whichever side wins" do
    for delay <- 40..60 do
      parent = self()
      server = spawn(fn -> answer_after(parent, delay) end)
      assert_receive {:port, port}, 5_000
      {:ok, client} = Http.client("ibge.listStates", "http://127.0.0.1:#{port}", timeout: 50)

      links = Process.info(self(), :links)
      Transport.request(client, "/x")

      assert {:messages, []} = Process.info(self(), :messages)
      assert Process.info(self(), :links) == links
      Process.exit(server, :kill)
    end
  end

  test "a caller that traps exits gets no exit message after a reply, a timeout or an error" do
    Process.flag(:trap_exit, true)
    parent = self()
    links = Process.info(self(), :links)

    answering = spawn(fn -> answer_after(parent, 0) end)
    assert_receive {:port, answer_port}, 5_000

    {:ok, ok_client} =
      Http.client("ibge.listStates", "http://127.0.0.1:#{answer_port}", timeout: 5_000)

    assert {:ok, %{status: 200}} = Transport.request(ok_client, "/x")

    stalled = spawn(fn -> dripping(parent) end)
    assert_receive {:port, stall_port}, 5_000

    {:ok, slow_client} =
      Http.client("ibge.listStates", "http://127.0.0.1:#{stall_port}", timeout: 100)

    assert {:error, %Error{kind: :timeout}} = Transport.request(slow_client, "/x")

    {:ok, refused} = Http.client("ibge.listStates", "http://127.0.0.1:1", timeout: 1_000)
    assert {:error, %Error{kind: :network}} = Transport.request(refused, "/x")

    assert {:messages, []} = Process.info(self(), :messages)
    assert Process.info(self(), :links) == links
    Process.exit(answering, :kill)
    Process.exit(stalled, :kill)
  end

  test "a try that times out closes its connection" do
    parent = self()
    server = spawn(fn -> stalled_until_closed(parent) end)
    assert_receive {:port, port}, 5_000
    {:ok, client} = Http.client("ibge.listStates", "http://127.0.0.1:#{port}", timeout: 200)

    assert {:error, %Error{kind: :timeout}} = Transport.request(client, "/x")
    assert_receive :closed, 5_000
    Process.exit(server, :kill)
  end

  test "a caller killed during a call takes its try with it, and the connection closes" do
    {server, client} = stalled_client(20_000)
    before = MapSet.new(Process.list())

    caller = spawn(fn -> Transport.request(client, "/x") end)
    caller_ref = Process.monitor(caller)
    assert_receive :accepted, 5_000

    Process.exit(caller, :kill)

    assert_receive {:DOWN, ^caller_ref, :process, ^caller, :killed}, 1_000
    assert_receive :closed, 1_000
    assert settled(before) == []
    Process.exit(server, :kill)
  end

  test "a caller that gets :shutdown during a call ends at once, and its connection closes" do
    {server, client} = stalled_client(20_000)
    before = MapSet.new(Process.list())

    caller = spawn(fn -> Transport.request(client, "/x") end)
    caller_ref = Process.monitor(caller)
    assert_receive :accepted, 5_000

    Process.exit(caller, :shutdown)

    assert_receive {:DOWN, ^caller_ref, :process, ^caller, :shutdown}, 1_000
    assert_receive :closed, 1_000
    assert settled(before) == []
    Process.exit(server, :kill)
  end

  test "a caller linked to a process that crashes ends at once, and its connection closes" do
    {server, client} = stalled_client(20_000)
    before = MapSet.new(Process.list())

    # A crash reaches a link as an exit signal. The crasher does not trap exits, so it dies with :boom.
    crasher = spawn(fn -> Process.sleep(60_000) end)

    caller =
      spawn(fn ->
        Process.link(crasher)
        Transport.request(client, "/x")
      end)

    caller_ref = Process.monitor(caller)
    assert_receive :accepted, 5_000

    Process.exit(crasher, :boom)

    assert_receive {:DOWN, ^caller_ref, :process, ^caller, :boom}, 1_000
    assert_receive :closed, 1_000
    assert settled(before) == []
    Process.exit(server, :kill)
  end

  test "Task.shutdown does not wait for a call in progress" do
    {server, client} = stalled_client(20_000)
    before = MapSet.new(Process.list())

    task = Task.async(fn -> Transport.request(client, "/x") end)
    assert_receive :accepted, 5_000

    started = System.monotonic_time(:millisecond)
    Task.shutdown(task)

    assert System.monotonic_time(:millisecond) - started < 1_000
    assert_receive :closed, 1_000
    assert settled(before) == []
    Process.exit(server, :kill)
  end

  test "a caller killed at any moment of a call leaves no try or watcher behind" do
    # The kill lands before, during or after the try starts its watcher, and before or after the connect.
    # A monitor on a process that is already dead fires at once, so no order leaves a try running.
    for delay <- [0, 0, 1, 1, 2, 3, 5, 8, 13] do
      parent = self()
      server = spawn(fn -> closed_after_accept(parent) end)
      assert_receive {:port, port}, 5_000
      {:ok, client} = Http.client("ibge.listStates", "http://127.0.0.1:#{port}", timeout: 20_000)
      before = MapSet.new(Process.list())

      caller = spawn(fn -> Transport.request(client, "/x") end)
      Process.sleep(delay)
      Process.exit(caller, :kill)

      assert settled(before) == []
      Process.exit(server, :kill)
    end
  end

  test "after each kind of call no try, watcher, monitor or message is left" do
    parent = self()

    for {server_fun, timeout, expected} <- [
          {fn -> answer_after(parent, 0) end, 5_000, :ok},
          {fn -> dripping(parent) end, 100, :timeout}
        ] do
      server = spawn(server_fun)
      assert_receive {:port, port}, 5_000
      {:ok, client} = Http.client("ibge.listStates", "http://127.0.0.1:#{port}", timeout: timeout)
      before = MapSet.new(Process.list())
      monitors = Process.info(self(), :monitors)

      assert kind(Transport.request(client, "/x")) == expected
      assert settled(before) == []
      assert Process.info(self(), :monitors) == monitors
      assert {:messages, []} = Process.info(self(), :messages)
      Process.exit(server, :kill)
    end

    {:ok, refused} = Http.client("ibge.listStates", "http://127.0.0.1:1", timeout: 1_000)
    before = MapSet.new(Process.list())
    monitors = Process.info(self(), :monitors)

    assert kind(Transport.request(refused, "/x")) == :network
    assert settled(before) == []
    assert Process.info(self(), :monitors) == monitors
    assert {:messages, []} = Process.info(self(), :messages)
  end

  # A server that accepts one connection and reads its request, but never answers. It reports :accepted once
  # the request is in, and :closed once the client has closed the connection.
  defp stalled_client(timeout) do
    parent = self()
    server = spawn(fn -> stalled_until_closed(parent) end)
    assert_receive {:port, port}, 5_000
    {:ok, client} = Http.client("ibge.listStates", "http://127.0.0.1:#{port}", timeout: timeout)
    {server, client}
  end

  # The processes alive now that were not alive at `before`. A try or watcher left behind shows up here. The
  # check waits a moment, since a watcher ends a moment after the try it watches.
  defp settled(before, tries \\ 100) do
    case for(pid <- Process.list(), not MapSet.member?(before, pid), Process.alive?(pid), do: pid) do
      [] ->
        []

      left when tries == 0 ->
        left

      _left ->
        Process.sleep(10)
        settled(before, tries - 1)
    end
  end
end
