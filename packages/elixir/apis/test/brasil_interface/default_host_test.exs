defmodule BrasilInterface.Apis.DefaultHostTest do
  # Without options, the six calls go to the public hosts (the_default_host_is_the_public_one). The
  # https proxy of :httpc is a local socket that refuses every CONNECT and records its host, so no
  # test reaches a live host. Not async: :httpc options are global.
  use ExUnit.Case, async: false

  alias BrasilInterface.Apis.Error
  alias BrasilInterface.BcbFocus
  alias BrasilInterface.BcbPtax
  alias BrasilInterface.BcbSgs
  alias BrasilInterface.BrasilApi
  alias BrasilInterface.Cep
  alias BrasilInterface.Ibge

  setup do
    parent = self()
    proxy = spawn(fn -> listen(parent) end)
    assert_receive {:port, port}, 5_000

    :ok = :httpc.set_options(https_proxy: {{~c"127.0.0.1", port}, []})

    # Restarting the default profile puts its options back to the defaults, which set_options
    # cannot do for https_proxy.
    on_exit(fn ->
      :ok = :inets.stop(:httpc, :default)
      {:ok, _pid} = :inets.start(:httpc, profile: :default)
      Process.exit(proxy, :kill)
    end)
  end

  test "without options, the six calls go to the public hosts and to no other" do
    calls = [
      fn -> Ibge.list_states() end,
      fn -> Ibge.list_regions() end,
      fn -> bang(&Ibge.list_states!/0) end,
      fn -> bang(&Ibge.list_regions!/0) end,
      fn -> Ibge.list_municipalities("RO") end,
      fn -> Ibge.get_municipality("1100023") end,
      fn -> Ibge.get_cnae("4711301") end,
      fn -> BcbSgs.get_series(11, "2020-01-01", "2020-01-02") end
    ]

    results =
      calls
      |> Task.async_stream(fn call -> call.() end, max_concurrency: 8, timeout: :infinity)
      |> Enum.map(fn {:ok, result} -> result end)

    assert Enum.all?(results, &match?({:error, %Error{kind: :network}}, &1))

    hosts = connected_hosts()
    unique = Enum.uniq(hosts)
    assert Enum.sort(unique) == ["api.bcb.gov.br", "servicodados.ibge.gov.br"]
  end

  test "without options, the BrasilAPI and CEP calls go to their public hosts and to no other" do
    calls = [
      fn -> BrasilApi.banks() end,
      fn -> BrasilApi.fipe() end,
      fn -> BrasilApi.pix_participants() end,
      fn -> BrasilApi.rates() end,
      fn -> bang(&BrasilApi.banks!/0) end,
      fn -> bang(&BrasilApi.fipe!/0) end,
      fn -> bang(&BrasilApi.pix_participants!/0) end,
      fn -> bang(&BrasilApi.rates!/0) end,
      fn -> BrasilApi.cnpj("00344163000191") end,
      fn -> BrasilApi.ddd("11") end,
      fn -> Cep.get_address_info("01001000") end,
      fn -> Cep.get_address_info("01001000", provider: :brasilApi) end,
      fn -> Cep.get_info_by_address("SP", "São Paulo", "Paulista") end
    ]

    results =
      calls
      |> Task.async_stream(fn call -> call.() end, max_concurrency: 8, timeout: :infinity)
      |> Enum.map(fn {:ok, result} -> result end)

    assert Enum.all?(results, &match?({:error, %Error{kind: :network}}, &1))
    unique = Enum.uniq(connected_hosts())
    assert Enum.sort(unique) == ["brasilapi.com.br", "viacep.com.br"]
  end

  test "without options, the PTAX, Focus and Selic calls go to their public hosts and to no other" do
    calls = [
      fn -> BcbPtax.get_rate("USD", "2024-03-15") end,
      fn -> BcbFocus.get_expectations("IPCA") end,
      fn -> BcbSgs.selic("2020-01-01", "2020-01-02") end,
      fn -> bang(fn -> BcbPtax.get_rate!("USD", "2024-03-15") end) end,
      fn -> bang(fn -> BcbFocus.get_expectations!("IPCA") end) end,
      fn -> bang(fn -> BcbSgs.selic!("2020-01-01", "2020-01-02") end) end
    ]

    results =
      calls
      |> Task.async_stream(fn call -> call.() end, max_concurrency: 6, timeout: :infinity)
      |> Enum.map(fn {:ok, result} -> result end)

    assert Enum.all?(results, &match?({:error, %Error{kind: :network}}, &1))
    unique = Enum.uniq(connected_hosts())
    assert Enum.sort(unique) == ["api.bcb.gov.br", "olinda.bcb.gov.br"]
  end

  # A raising twin gives its error as a value, so the calls can run side by side.
  defp bang(call) do
    call.()
  rescue
    error in Error -> {:error, error}
  end

  # The proxy: answers each CONNECT with 403 Forbidden and reports the host it was asked for.
  defp listen(parent) do
    {:ok, socket} =
      :gen_tcp.listen(0, [:binary, active: false, reuseaddr: true, ip: {127, 0, 0, 1}])

    {:ok, port} = :inet.port(socket)
    send(parent, {:port, port})
    refuse_loop(socket, parent)
  end

  defp refuse_loop(socket, parent) do
    {:ok, conn} = :gen_tcp.accept(socket)
    {:ok, request} = :gen_tcp.recv(conn, 0, 5_000)
    ["CONNECT", target | _rest] = String.split(request, " ", parts: 3)
    [host | _port] = String.split(target, ":")
    send(parent, {:connect, host})
    :ok = :gen_tcp.send(conn, "HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n")
    :ok = :gen_tcp.close(conn)
    refuse_loop(socket, parent)
  end

  defp connected_hosts do
    receive do
      {:connect, host} -> [host | connected_hosts()]
    after
      500 -> []
    end
  end
end
