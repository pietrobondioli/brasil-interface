defmodule BrasilInterface.Apis.TransportProcessTest do
  # What a try leaves behind: no message in the caller's mailbox, no link, and no try alive after the call
  # (DEC-370). The servers are local and stall or answer on a timer, so each call ends at its deadline.
  use ExUnit.Case, async: true

  import BrasilInterface.Apis.WireServer

  alias BrasilInterface.Apis.Error
  alias BrasilInterface.Apis.Http
  alias BrasilInterface.Apis.Transport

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
    parent = self()
    server = spawn(fn -> stalled_until_closed(parent) end)
    assert_receive {:port, port}, 5_000
    {:ok, client} = Http.client("ibge.listStates", "http://127.0.0.1:#{port}", timeout: 20_000)

    caller = spawn(fn -> Transport.request(client, "/x") end)
    assert_receive :accepted, 5_000
    assert {:links, [try]} = Process.info(caller, :links)
    try_ref = Process.monitor(try)

    Process.exit(caller, :kill)

    assert_receive {:DOWN, ^try_ref, :process, ^try, :killed}, 5_000
    assert_receive :closed, 5_000
    Process.exit(server, :kill)
  end
end
