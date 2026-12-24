defmodule BrasilInterface.Apis.BodyMemoryTest do
  # The memory of a call with a big body (DEC-340, DEC-370). The peak is the highest :erlang.memory(:total)
  # seen while the call runs, sampled about every millisecond, minus the memory before the call. The bounds are
  # generous: the measured peaks are in DEC-340 and DEC-370. Not async: the memory of the VM is shared.
  use ExUnit.Case, async: false

  import BrasilInterface.Apis.WireServer

  alias BrasilInterface.Apis.Http
  alias BrasilInterface.Apis.Transport

  @mib 1024 * 1024

  test "a 1 MB body in 1-byte chunks is read whole, and its peak memory stays under 48 MiB (DEC-370)" do
    body = String.duplicate("1\r\na\r\n", @mib) <> "0\r\n\r\n"
    wire = "HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\nConnection: close\r\n\r\n" <> body

    {{result, _targets}, peak} = peak_during(fn -> get_from(fn _target -> wire end) end)

    assert {:ok, %{text: text}} = result
    assert byte_size(text) == @mib
    assert peak < 48 * @mib
  end

  test "an endless 200 is cut at 32 MiB, and its peak memory stays under 96 MiB (DEC-340)" do
    parent = self()
    head = "HTTP/1.1 200 OK\r\nContent-Length: 1000000000000\r\nConnection: close\r\n\r\n"
    server = spawn(fn -> endless_server(parent, head, 0) end)
    assert_receive {:port, port}, 5_000
    {:ok, client} = Http.client("ibge.listStates", "http://127.0.0.1:#{port}", timeout: 20_000)

    {result, peak} = peak_during(fn -> Transport.request(client, "/x") end)

    assert {:error, %{kind: :upstream}} = result

    # 3 times the cap: a CI runner measured 69 MiB at the cut, and a body that is not cut grows past this at once.
    assert peak < 96 * @mib
    Process.exit(server, :kill)
  end

  # Runs fun, and gives its value with the peak memory above the memory before it.
  defp peak_during(fun) do
    :erlang.garbage_collect()
    before = :erlang.memory(:total)
    parent = self()
    sampler = spawn(fn -> sample(parent, before) end)
    value = fun.()
    send(sampler, :stop)

    receive do
      {:peak, peak} -> {value, peak - before}
    end
  end

  defp sample(parent, peak) do
    receive do
      :stop -> send(parent, {:peak, peak})
    after
      0 ->
        Process.sleep(1)
        sample(parent, max(peak, :erlang.memory(:total)))
    end
  end
end
