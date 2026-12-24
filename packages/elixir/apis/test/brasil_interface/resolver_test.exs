defmodule BrasilInterface.Apis.ResolverTest do
  # A name lookup that never answers ends at the deadline (DEC-370). The only nameserver is a local UDP socket
  # that takes each query and never replies: the system's resolv.conf is replaced by an empty one, so no query
  # leaves the machine. The resolver settings are shared by the whole VM, so this module is not async, and it
  # puts them back.
  use ExUnit.Case, async: false

  alias BrasilInterface.Apis.Error
  alias BrasilInterface.Apis.Http
  alias BrasilInterface.Apis.Transport

  @loopback {127, 0, 0, 1}

  test "a name lookup that never answers ends at the deadline, as timeout" do
    {:ok, silent} = :gen_udp.open(0, [:binary, active: false, ip: @loopback])
    {:ok, {_ip, port}} = :inet.sockname(silent)
    lookup = :inet_db.res_option(:lookup)
    resolv_conf = :inet_db.res_option(:resolv_conf)

    empty =
      Path.join(
        System.tmp_dir!(),
        "brasil-interface-empty-resolv-#{System.unique_integer([:positive])}"
      )

    File.write!(empty, "")

    on_exit(fn ->
      :inet_db.del_ns(@loopback, port)
      :inet_db.set_resolv_conf(resolv_conf)
      :inet_db.set_lookup(lookup)
      :gen_udp.close(silent)
      File.rm(empty)
    end)

    empty
    |> String.to_charlist()
    |> :inet_db.set_resolv_conf()

    :ok = :inet_db.ins_ns(@loopback, port)
    :inet_db.set_lookup([:dns])

    {:ok, client} = Http.client("ibge.listStates", "http://never-answers.test", timeout: 300)

    links = Process.info(self(), :links)
    started = System.monotonic_time(:millisecond)
    assert {:error, %Error{kind: :timeout}} = Transport.request(client, "/x")
    assert System.monotonic_time(:millisecond) - started < 1_000
    assert Process.info(self(), :links) == links
  end
end
