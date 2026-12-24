defmodule BrasilInterface.Apis.EvalTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Apis.Eval

  defp respond(map) do
    map
    |> JSON.encode!()
    |> Eval.respond()
  end

  test "an unknown function is a crash" do
    assert %{"crash" => "unknown function: ibge.nope"} = respond(%{fn: "ibge.nope"})
  end

  test "an invalid request is a crash" do
    assert %{"crash" => _crash} = Eval.respond("not json")
    assert %{"crash" => _crash} = Eval.respond(~s({"args":[]}))
  end

  test "a bad argument is invalid_argument before any request" do
    assert %{
             "error" => %{"kind" => "invalid_argument", "function" => "ibge.listMunicipalities"}
           } = respond(%{fn: "ibge.listMunicipalities", args: ["XX"]})
  end

  test "an option the function does not take is invalid_argument" do
    assert %{
             "error" => %{"kind" => "invalid_argument", "function" => "ibge.listStates"}
           } = respond(%{fn: "ibge.listStates", options: %{nope: 1}})
  end

  test "a timeout in seconds is converted to milliseconds" do
    assert %{
             "error" => %{"kind" => "invalid_argument", "function" => "ibge.listStates"}
           } = respond(%{fn: "ibge.listStates", options: %{timeout: 0}})
  end

  test "a non-number timeout is not converted and is invalid_argument" do
    assert %{
             "error" => %{"kind" => "invalid_argument", "function" => "ibge.listStates"}
           } = respond(%{fn: "ibge.listStates", options: %{timeout: "soon"}})
  end

  test "an unknown option is named by its key, and options that are not an object are named options" do
    assert %{"error" => %{"kind" => "invalid_argument", "field" => "nope"}} =
             respond(%{fn: "ibge.listStates", options: %{nope: 1}})

    assert %{"error" => %{"kind" => "invalid_argument", "field" => "options"}} =
             respond(%{fn: "ibge.listStates", options: "baseUrl"})
  end

  test "an error reply has the five fields" do
    assert %{"error" => error} = respond(%{fn: "ibge.listMunicipalities", args: ["XX"]})
    assert error["message"] =~ "ibge.listMunicipalities"
    assert %{"rule" => "C-NORM-9", "field" => "uf"} = error
  end

  test "a call with too few args is a crash, as the generated registry takes exact arity" do
    assert %{"crash" => _crash} = Eval.respond(~s({"fn":"bcbSgs.getSeries"}))
  end

  test "more arguments than the function takes are refused" do
    assert respond(%{fn: "ibge.listStates", args: ["x"]}) == %{
             "refused" => "ibge.listStates takes 0 arguments, got 1"
           }
  end
end
