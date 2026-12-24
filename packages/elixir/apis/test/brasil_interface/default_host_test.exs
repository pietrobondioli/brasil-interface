defmodule BrasilInterface.Apis.DefaultHostTest do
  # Without options, the calls go to the public hosts (the_default_host_is_the_public_one). The resolver
  # reads the hosts file only, which has none of them, so no lookup reaches the network and each call
  # fails at once with network. A trace of the lookups gives the host names the calls asked for.
  # Not async: the resolver setting and the trace are global.
  use ExUnit.Case, async: false

  alias BrasilInterface.Apis.Error
  alias BrasilInterface.BcbFocus
  alias BrasilInterface.BcbPtax
  alias BrasilInterface.BcbSgs
  alias BrasilInterface.BrasilApi
  alias BrasilInterface.Cep
  alias BrasilInterface.Ibge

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

    {results, hosts} = asked(calls, 8)

    assert Enum.all?(results, &match?({:error, %Error{kind: :network}}, &1))
    assert MapSet.new(hosts) == MapSet.new(["api.bcb.gov.br", "servicodados.ibge.gov.br"])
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
      fn -> BrasilApi.cnpj("00000000000191") end,
      fn -> BrasilApi.ddd("11") end,
      fn -> Cep.get_address_info("01001000") end,
      fn -> Cep.get_address_info("01001000", provider: :brasilApi) end,
      fn -> Cep.get_info_by_address("SP", "São Paulo", "Paulista") end
    ]

    {results, hosts} = asked(calls, 8)

    assert Enum.all?(results, &match?({:error, %Error{kind: :network}}, &1))
    assert MapSet.new(hosts) == MapSet.new(["brasilapi.com.br", "viacep.com.br"])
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

    {results, hosts} = asked(calls, 6)

    assert Enum.all?(results, &match?({:error, %Error{kind: :network}}, &1))
    assert MapSet.new(hosts) == MapSet.new(["api.bcb.gov.br", "olinda.bcb.gov.br"])
  end

  # A raising twin gives its error as a value, so the calls can run side by side.
  defp bang(call) do
    call.()
  rescue
    error in Error -> {:error, error}
  end

  # The calls, run side by side, with their results and the host names of the lookups they made.
  defp asked(calls, max_concurrency) do
    previous = :inet_db.res_option(:lookup)
    {:module, :inet_hosts} = Code.ensure_loaded(:inet_hosts)
    :ok = :inet_db.set_lookup([:file])
    :erlang.trace_pattern({:inet_hosts, :gethostbyname, 2}, true, [:global])
    :erlang.trace(:all, true, [:call, :set_on_spawn])

    try do
      results =
        calls
        |> Task.async_stream(fn call -> call.() end,
          max_concurrency: max_concurrency,
          timeout: :infinity
        )
        |> Enum.map(fn {:ok, result} -> result end)

      {results, lookups()}
    after
      :erlang.trace(:all, false, [:call, :set_on_spawn])
      :erlang.trace_pattern({:inet_hosts, :gethostbyname, 2}, false, [:global])
      :ok = :inet_db.set_lookup(previous)
    end
  end

  defp lookups do
    receive do
      {:trace, _pid, :call, {:inet_hosts, :gethostbyname, [name, _type]}} ->
        [List.to_string(name) | lookups()]
    after
      500 -> []
    end
  end
end
