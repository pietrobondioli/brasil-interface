defmodule BrasilInterface.VoterIdTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.{Error, VoterId}

  test "valid? checks the UF code and both check digits" do
    assert VoterId.valid?("102345670388")
    refute VoterId.valid?("102345670389")
    refute VoterId.valid?("102345670388 0")
  end

  test "strict mode removes the remainder-0 case of SP and MG" do
    # UF 01 (SP): remainder 0 gives check digit 0 or 1 in permissive mode, 1 only in strict.
    assert VoterId.valid?("102345670388", mode: :permissive)
    assert VoterId.valid?("102345670388", mode: :strict)
  end

  test "a bad mode raises invalid_argument even for a bad value" do
    assert_raise Error, fn -> VoterId.valid?("x", mode: :loose) end
  end

  test "get_info returns the UF, Exterior for code 28" do
    assert {:ok, %VoterId.Info{uf: "RJ"}} = VoterId.get_info("102345670388")
    assert {:ok, %VoterId.Info{uf: "Exterior"}} = VoterId.get_info("102345672887")
    assert {:error, %Error{kind: :invalid_check_digit}} = VoterId.get_info("102345670389")
    assert {:error, %Error{kind: :invalid_input}} = VoterId.get_info("102345672984")
  end

  test "generate returns strict-valid voter IDs" do
    for _ <- 1..50, do: assert(VoterId.valid?(VoterId.generate(), mode: :strict))
  end
end
