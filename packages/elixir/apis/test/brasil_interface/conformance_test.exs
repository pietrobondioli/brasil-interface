defmodule BrasilInterface.Apis.ConformanceTest do
  # Every network case through Eval.respond/1, the handler the eval program uses, against the replay
  # server (tools/replay/server.py) started as a subprocess. Judged the way tools/conformance/run.py
  # judges it: a Retry-After date may be read a moment late, and the replay must see every request.
  use ExUnit.Case, async: true

  alias BrasilInterface.Apis.Eval
  alias BrasilInterface.Apis.Transport

  # cep.apis: the apis half of the split cep domain (DEC-3). The replay file keeps the plain name.
  @stems %{
    "spec/cases" => ["bcbFocus", "bcbPtax", "bcbSgs", "brasilApi", "cep.apis", "ibge"],
    "tools/replay/cases" => ["bcbFocus", "bcbPtax", "bcbSgs", "brasilApi", "cep", "ibge"]
  }

  test "every network case passes against the replay server" do
    root = Path.expand("../../../../..", __DIR__)
    cases = Enum.flat_map(@stems, fn {dir, stems} -> cases_in(Path.join(root, dir), stems) end)
    assert cases != []

    {port, number} = start_replay(root)
    replay = "http://127.0.0.1:#{number}"

    failures =
      cases
      |> Task.async_stream(&check(&1, replay), max_concurrency: 16, timeout: :infinity)
      |> Enum.flat_map(fn {:ok, failure} -> List.wrap(failure) end)

    Port.close(port)
    assert failures == []
  end

  defp cases_in(dir, stems) do
    stems
    |> Enum.map(&Path.join(dir, &1 <> ".json"))
    |> Enum.filter(&File.exists?/1)
    |> Enum.flat_map(fn file ->
      file
      |> File.read!()
      |> JSON.decode!()
      |> Map.fetch!("cases")
    end)
  end

  defp start_replay(root) do
    python = System.find_executable("python3")

    port =
      Port.open({:spawn_executable, python}, [
        :binary,
        {:args, ["-I", Path.join(root, "tools/replay/server.py")]},
        {:line, 1024}
      ])

    receive do
      {^port, {:data, {:eol, "LISTENING " <> number}}} ->
        number = String.trim(number)
        {port, String.to_integer(number)}
    after
      10_000 -> raise "the replay server did not start"
    end
  end

  # The `sem-requisicao` fixture makes no request: a case with its own baseUrl keeps it, and is
  # not checked against the replay. Every other case is replayed (C-NET-2, DEC-97).
  defp check(c, replay) do
    [domain | _rest] = String.split(c["fn"], ".")
    key = "#{c["id"]}/#{domain}/#{c["fixture"]}"
    given = Map.get(c, "options", %{})
    own? = c["fixture"] == "sem-requisicao" and Map.has_key?(given, "baseUrl")
    base = to_string(given["baseUrl"])
    slash = if String.ends_with?(base, "/"), do: "/", else: ""
    options = if own?, do: given, else: Map.put(given, "baseUrl", "#{replay}/#{key}#{slash}")
    request = JSON.encode!(%{"fn" => c["fn"], "args" => c["args"], "options" => options})
    got = Eval.respond(request)
    unmet = if own?, do: "", else: get(replay, "/_check/#{key}")

    cond do
      not verdict?(c, got) -> "#{c["id"]}: want #{inspect(c["expect"])}, got #{inspect(got)}"
      unmet != "" -> "#{c["id"]}: replay says #{unmet}"
      true -> nil
    end
  end

  defp verdict?(c, got) do
    expect = c["expect"]

    if Map.has_key?(expect, "error"),
      do: error?(expect["error"], got, c["fn"]),
      else: got == %{"returns" => expect["returns"]}
  end

  defp error?(want, %{"error" => got}, function) do
    got["kind"] == want["kind"] and got["function"] == function and five_fields?(got) and
      retry_after?(want, got)
  end

  defp error?(_want, _got, _function), do: false

  # C-ERR-3: every field is there, the message is not empty, and an invalid_argument names its field.
  defp five_fields?(got) do
    is_binary(got["message"]) and got["message"] != "" and Map.has_key?(got, "rule") and
      Map.has_key?(got, "field") and
      (got["kind"] != "invalid_argument" or is_binary(got["field"]))
  end

  # A Retry-After count may differ by the slack the runner allows (2 seconds).
  defp retry_after?(want, got) do
    retry = Map.get(want, "retryAfter")
    seen = Map.get(got, "retryAfter")

    if is_integer(retry),
      do: is_integer(seen) and abs(seen - retry) <= 2,
      else: retry == seen or not Map.has_key?(want, "retryAfter")
  end

  defp get(replay, path) do
    client = %{
      function: "conformance",
      base_url: replay,
      timeout: 10_000,
      user_agent: "brasil-interface-conformance"
    }

    {:ok, %{text: body}} = Transport.request(client, path)
    body
  end
end
