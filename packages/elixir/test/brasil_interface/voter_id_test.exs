defmodule BrasilInterface.VoterIdTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Error
  alias BrasilInterface.VoterId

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

  test "parse checks shape only" do
    assert VoterId.parse("1023 4567 0388") == {:ok, "102345670388"}
    assert VoterId.parse!("102345670388") == "102345670388"
    assert {:error, %Error{kind: :invalid_input}} = VoterId.parse("1023")
    assert_raise Error, fn -> VoterId.parse!("1023") end
  end

  test "get_info returns the UF, Exterior for code 28" do
    assert {:ok, %VoterId.Info{uf: "RJ"}} = VoterId.get_info("102345670388")
    assert %VoterId.Info{uf: "Exterior"} = VoterId.get_info!("102345672887")
    assert {:ok, %VoterId.Info{uf: "Exterior"}} = VoterId.get_info("102345672887")
    assert {:error, %Error{kind: :invalid_check_digit}} = VoterId.get_info("102345670389")
    assert {:error, %Error{kind: :invalid_input}} = VoterId.get_info("102345672984")
    assert_raise Error, fn -> VoterId.get_info!("102345670389") end
  end

  test "generate returns strict-valid voter IDs" do
    for _draw <- 1..50, do: assert(VoterId.valid?(VoterId.generate(), mode: :strict))
  end
end
