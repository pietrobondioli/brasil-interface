defmodule BrasilInterface.EvalTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Eval

  defp respond(map) do
    map
    |> JSON.encode!()
    |> Eval.respond()
  end

  test "returns, errors and crashes follow the protocol" do
    assert respond(%{fn: "cpf.isValid", args: ["52998224725"]}) == %{"returns" => true}

    assert respond(%{fn: "cpf.format", args: ["1"]}) == %{
             "error" => %{"kind" => "invalid_input", "function" => "cpf.format"}
           }

    assert %{"crash" => "unknown function: cpf.nope"} = respond(%{fn: "cpf.nope", args: []})
  end

  test "options map to keyword atoms and enum strings to atoms" do
    assert respond(%{fn: "voterId.isValid", args: ["102345670388"], options: %{mode: "strict"}}) ==
             %{"returns" => true}

    assert respond(%{fn: "voterId.isValid", args: ["x"], options: %{mode: "loose"}}) == %{
             "error" => %{"kind" => "invalid_argument", "function" => "voterId.isValid"}
           }
  end

  test "an option the function does not take is invalid_argument" do
    assert respond(%{fn: "cpf.isValid", args: ["52998224725"], options: %{mode: "strict"}}) == %{
             "error" => %{"kind" => "invalid_argument", "function" => "cpf.isValid"}
           }
  end

  test "a non-option key on a function with options is invalid_argument" do
    assert respond(%{fn: "cpf.format", args: ["52998224725"], options: %{nope: 1}}) == %{
             "error" => %{"kind" => "invalid_argument", "function" => "cpf.format"}
           }
  end

  test "numbers are not values: predicates are false" do
    assert respond(%{fn: "cpf.isValid", args: [52_998_224_725]}) == %{"returns" => false}
  end

  test "a missing args or options key defaults to empty" do
    assert %{"returns" => generated} = Eval.respond(~s({"fn":"cpf.generate"}))
    assert is_binary(generated)
  end

  test "an invalid request is a crash" do
    assert %{"crash" => crash} = Eval.respond("not json")
    assert crash =~ "JSON"
    assert %{"crash" => _crash} = Eval.respond(~s({"args":[]}))
  end

  test "records use lowerCamel JSON keys" do
    assert respond(%{fn: "cpf.getInfo", args: ["00000000191"]}) == %{
             "returns" => %{"fiscalRegion" => "1", "states" => ["DF", "GO", "MS", "MT", "TO"]}
           }
  end
end
