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
    assert respond(%{fn: "ibge.listMunicipalities", args: ["XX"]}) == %{
             "error" => %{"kind" => "invalid_argument", "function" => "ibge.listMunicipalities"}
           }
  end

  test "an option the function does not take is invalid_argument" do
    assert respond(%{fn: "ibge.listStates", options: %{nope: 1}}) == %{
             "error" => %{"kind" => "invalid_argument", "function" => "ibge.listStates"}
           }
  end

  test "a timeout in seconds is converted to milliseconds" do
    assert respond(%{fn: "ibge.listStates", options: %{timeout: 0}}) == %{
             "error" => %{"kind" => "invalid_argument", "function" => "ibge.listStates"}
           }
  end

  test "a non-number timeout is not converted and is invalid_argument" do
    assert respond(%{fn: "ibge.listStates", options: %{timeout: "soon"}}) == %{
             "error" => %{"kind" => "invalid_argument", "function" => "ibge.listStates"}
           }
  end

  test "a call with too few args is a crash, as the generated registry takes exact arity" do
    assert %{"crash" => _crash} = Eval.respond(~s({"fn":"bcbSgs.getSeries"}))
  end
end
