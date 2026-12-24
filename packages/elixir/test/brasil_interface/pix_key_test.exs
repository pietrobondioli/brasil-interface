defmodule BrasilInterface.PixKeyTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Error
  alias BrasilInterface.PixKey

  test "a phone needs a known DDD" do
    assert PixKey.valid?("+5511987654321")
    assert_rule("pixKey.R2", "+5501987654321")
    assert_rule("pixKey.R2", "+5511887654321")
  end

  test "an e-mail needs exactly one @ with a part on each side" do
    assert PixKey.valid?("pix@example.com")
    assert_rule("pixKey.R9", "a@b@c")
    assert_rule("pixKey.R9", "@example.com")
    assert_rule("pixKey.R9", "pix@")
  end

  test "an e-mail is printable ASCII of at most 77 characters" do
    assert PixKey.valid?("pix@" <> String.duplicate("a", 67) <> ".com")
    assert_rule("pixKey.R3", "pi x@example.com")
    assert_rule("pixKey.R3", "pix@" <> String.duplicate("a", 70) <> ".com")
    assert_rule("pixKey.R3", "pí@example.com")
  end

  test "a CPF needs both check digits and no repeated digit" do
    assert PixKey.valid?("17286809725")
    assert_rule("pixKey.R4", "17286809726")
    assert_rule("pixKey.R4", "91642478735")
    assert_rule("pixKey.R4", "11111111111")
  end

  test "a CNPJ needs both check digits" do
    assert PixKey.valid?("82694276000181")
    assert_rule("pixKey.R5", "82694276000182")
    assert_rule("pixKey.R5", "82694276000191")
  end

  test "a random key is a lower case UUID" do
    assert PixKey.valid?("123e4567-e89b-12d3-a456-426614174000")
    upper = "123E4567-E89B-12D3-A456-426614174000"
    short = "123e4567-e89b-12d3-a456-42661417400z"
    assert_rule("pixKey.R6", upper)
    assert_rule("pixKey.R6", short)
  end

  test "other lengths, missing values and long values have rule one" do
    assert_rule("pixKey.R1", "abc")
    assert_rule("pixKey.R1", nil)
    assert_rule("pixKey.R1", String.duplicate("a", 257))
  end

  test "get_info returns the type of a valid key" do
    assert {:ok, %PixKey.Info{type: "phone"}} = PixKey.get_info("+5511987654321")
    assert {:ok, %PixKey.Info{type: "email"}} = PixKey.get_info("pix@example.com")
    assert {:ok, %PixKey.Info{type: "cpf"}} = PixKey.get_info("17286809725")
    assert {:ok, %PixKey.Info{type: "cnpj"}} = PixKey.get_info("82694276000181")

    assert {:ok, %PixKey.Info{type: "random"}} =
             PixKey.get_info("123e4567-e89b-12d3-a456-426614174000")
  end

  test "get_info names the function and the rule of an invalid key" do
    assert {:error, %Error{kind: :invalid_input, function: "pixKey.getInfo", rule: "pixKey.R1"}} =
             PixKey.get_info("abc")
  end

  defp assert_rule(rule, value) do
    refute PixKey.valid?(value)
    assert {:error, %Error{rule: ^rule}} = PixKey.get_info(value)
  end
end
