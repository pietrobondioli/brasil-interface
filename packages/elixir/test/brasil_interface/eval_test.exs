defmodule BrasilInterface.EvalTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Eval

  defp respond(map) do
    map
    |> JSON.encode!()
    |> Eval.respond()
  end

  test "returns, errors and crashes follow the protocol" do
    assert respond(%{fn: "cpf.isValid", args: ["17286809725"]}) == %{"returns" => true}

    assert %{
             "error" => %{"kind" => "invalid_input", "function" => "cpf.format"}
           } = respond(%{fn: "cpf.format", args: ["1"]})

    assert %{"crash" => "unknown function: cpf.nope"} = respond(%{fn: "cpf.nope", args: []})
  end

  test "options map to keyword atoms and enum strings to atoms" do
    assert respond(%{fn: "voterId.isValid", args: ["102345670388"], options: %{mode: "strict"}}) ==
             %{"returns" => true}

    assert %{
             "error" => %{"kind" => "invalid_argument", "function" => "voterId.isValid"}
           } = respond(%{fn: "voterId.isValid", args: ["x"], options: %{mode: "loose"}})
  end

  test "an option the function does not take is invalid_argument" do
    assert respond(%{fn: "cpf.isValid", args: ["17286809725"], options: %{mode: "strict"}}) == %{
             "error" => %{
               "kind" => "invalid_argument",
               "function" => "cpf.isValid",
               "message" => "cpf.isValid: unknown option mode",
               "rule" => "C-OPT-1",
               "field" => "mode"
             }
           }
  end

  test "an error reply has the five fields, and an invalid argument names the key that is wrong" do
    assert %{"error" => error} = respond(%{fn: "cpf.format", args: ["1"]})
    assert %{"kind" => "invalid_input", "rule" => "cpf.R1", "field" => nil} = error
    assert error["message"] =~ "cpf.format"

    assert %{"error" => %{"field" => "obfuscate"}} =
             respond(%{fn: "cpf.format", args: ["17286809725"], options: %{obfuscate: "yes"}})

    assert %{"error" => %{"field" => "options"}} =
             respond(%{fn: "cpf.format", args: ["17286809725"], options: "obfuscate"})
  end

  test "a record argument that is not an object names its parameter" do
    assert %{"error" => %{"kind" => "invalid_argument", "field" => "fields"}} =
             respond(%{fn: "pixCode.build", args: [1]})

    assert %{"error" => %{"kind" => "invalid_argument", "field" => "ammount"}} =
             respond(%{fn: "pixCode.build", args: [%{"ammount" => "1"}]})
  end

  test "a non-option key on a function with options is invalid_argument" do
    assert %{
             "error" => %{"kind" => "invalid_argument", "function" => "cpf.format"}
           } = respond(%{fn: "cpf.format", args: ["17286809725"], options: %{nope: 1}})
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

  test "a null options object is no options, and a whole float is its integer (DEC-334, DEC-336)" do
    assert respond(%{fn: "cpf.isValid", args: ["17286809725"], options: nil}) == %{
             "returns" => true
           }

    assert respond(%{fn: "cpf.isValid", args: [2.0]}) == %{"returns" => false}
    assert respond(%{fn: "cpf.isValid", args: [1.5]}) == %{"returns" => false}
  end

  test "records use lowerCamel JSON keys" do
    assert respond(%{fn: "cpf.getInfo", args: ["00000000191"]}) == %{
             "returns" => %{"fiscalRegion" => "1", "states" => ["DF", "GO", "MS", "MT", "TO"]}
           }
  end

  test "more arguments than the function takes are refused" do
    assert respond(%{fn: "cpf.isValid", args: ["17286809725", "x"]}) == %{
             "refused" => "cpf.isValid takes 1 arguments, got 2"
           }
  end
end
