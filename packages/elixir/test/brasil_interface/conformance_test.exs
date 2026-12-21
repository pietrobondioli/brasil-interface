defmodule BrasilInterface.ConformanceTest do
  # Every spec case through Eval.respond/1, the handler the eval program uses, judged the way
  # tools/conformance/run.py check() judges it. Property cases stay with the shared runner.
  use ExUnit.Case, async: true

  alias BrasilInterface.Eval

  test "every core spec case passes" do
    cases =
      case_files()
      |> Enum.filter(&(read_json(&1)["package"] == "core"))
      |> Enum.flat_map(&read_json(&1)["cases"])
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
        if error?(got, expect["error"]["kind"], c["fn"]),
          do: nil,
          else: "want error #{expect["error"]["kind"]}, got #{inspect(got)}"

      Map.has_key?(expect, "matches") ->
        if matches?(got, expect["matches"]),
          do: nil,
          else: "#{inspect(got)} !~ /#{expect["matches"]}/"

      true ->
        want = %{"returns" => expect["returns"]}
        if got == want, do: nil, else: "want #{inspect(want)}, got #{inspect(got)}"
    end
  end

  # C-ERR-3: the kind and function are the case's, every field is there, and the message is not empty.
  defp error?(%{"error" => error}, kind, function) do
    error["kind"] == kind and error["function"] == function and error["message"] not in [nil, ""] and
      Map.has_key?(error, "rule") and Map.has_key?(error, "field") and
      (kind != "invalid_argument" or is_binary(error["field"]))
  end

  defp error?(_got, _kind, _function), do: false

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

  # Every case file under spec/cases, sorted by name. The repo root is four levels above this file.
  defp case_files do
    dir = Path.expand("../../../../spec/cases", __DIR__)

    dir
    |> File.ls!()
    |> Enum.filter(&String.ends_with?(&1, ".json"))
    |> Enum.sort()
    |> Enum.map(&Path.join(dir, &1))
  end
end
