defmodule BrasilInterface.ConformanceTest do
  # Every spec case through Eval.respond/1, the handler the eval program uses, judged the way
  # tools/conformance/run.py check() judges it. Property cases stay with the shared runner.
  use ExUnit.Case, async: true

  alias BrasilInterface.Eval

  test "every spec case passes" do
    cases =
      case_files()
      |> Enum.flat_map(fn file ->
        file
        |> read_json()
        |> Map.fetch!("cases")
      end)
      |> Enum.reject(&Map.has_key?(&1["expect"], "property"))

    assert cases != []

    failures =
      Enum.flat_map(cases, fn c ->
        case verdict(c, Eval.respond(request(c))) do
          nil -> []
          reason -> ["#{c["id"]}: #{reason}"]
        end
      end)

    assert failures == []
  end

  defp request(c) do
    options = Map.get(c, "options", %{})
    JSON.encode!(%{"fn" => c["fn"], "args" => c["args"], "options" => options})
  end

  defp verdict(c, got) do
    expect = c["expect"]

    cond do
      Map.has_key?(expect, "error") ->
        want = %{"error" => %{"kind" => expect["error"]["kind"], "function" => c["fn"]}}
        if got == want, do: nil, else: "want #{inspect(want)}, got #{inspect(got)}"

      Map.has_key?(expect, "matches") ->
        if matches?(got, expect["matches"]),
          do: nil,
          else: "#{inspect(got)} !~ /#{expect["matches"]}/"

      true ->
        want = %{"returns" => expect["returns"]}
        if got == want, do: nil, else: "want #{inspect(want)}, got #{inspect(got)}"
    end
  end

  defp matches?(%{"returns" => text}, pattern) when is_binary(text) do
    full = Regex.compile!("\\A(?:" <> pattern <> ")\\z")
    Regex.match?(full, text)
  end

  defp matches?(_got, _pattern), do: false

  defp read_json(path) do
    path
    |> File.read!()
    |> JSON.decode!()
  end

  # Every case file under spec-draft/cases, sorted by name.
  defp case_files do
    dir = cases_dir(__DIR__)

    dir
    |> File.ls!()
    |> Enum.filter(&String.ends_with?(&1, ".json"))
    |> Enum.sort()
    |> Enum.map(&Path.join(dir, &1))
  end

  # The nearest ancestor of this file that has spec-draft/cases.
  defp cases_dir(dir) do
    candidate = Path.join(dir, "spec-draft/cases")

    cond do
      File.dir?(candidate) -> candidate
      Path.dirname(dir) == dir -> raise "spec-draft/cases not found above #{__DIR__}"
      true -> cases_dir(Path.dirname(dir))
    end
  end
end
