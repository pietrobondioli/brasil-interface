defmodule BrasilInterface.Apis.TransportLogTest do
  # The log of a try (DEC-370). A try killed at the deadline writes no crash report. A crash inside a try is
  # logged by the runtime, and the caller gets network. Not async: capture_log must see only this test's
  # messages.
  use ExUnit.Case, async: false

  import ExUnit.CaptureLog
  import BrasilInterface.Apis.WireServer

  alias BrasilInterface.Apis.Error
  alias BrasilInterface.Apis.Http
  alias BrasilInterface.Apis.Transport

  test "a try killed at the deadline writes no crash report" do
    parent = self()
    server = spawn(fn -> stalling_server(parent) end)
    assert_receive {:port, port}, 5_000
    {:ok, client} = Http.client("ibge.listStates", "http://127.0.0.1:#{port}", timeout: 200)

    {result, log} = with_log(fn -> Transport.request(client, "/x") end)

    assert {:error, %Error{kind: :timeout}} = result
    assert log == ""
    Process.exit(server, :kill)
  end

  test "a crash inside a try is logged, the caller gets network, and the connection closes" do
    parent = self()
    server = spawn(fn -> closed_after_accept(parent) end)
    assert_receive {:port, port}, 5_000
    {:ok, client} = Http.client("ibge.listStates", "http://127.0.0.1:#{port}", timeout: 5_000)

    # A path that is not text raises in the try, after the connection is open. The runtime logs the crash
    # as the try exits, so the capture waits a moment for that message.
    {result, log} =
      with_log(fn ->
        result = Transport.request(client, 123)
        Process.sleep(50)
        result
      end)

    assert {:error, %Error{kind: :network}} = result
    assert log =~ "ArgumentError"
    assert_receive :closed, 5_000
    Process.exit(server, :kill)
  end
end
