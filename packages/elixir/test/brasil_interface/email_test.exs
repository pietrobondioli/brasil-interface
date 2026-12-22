defmodule BrasilInterface.EmailTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Email

  test "valid? follows the WHATWG syntax, with trim and no case rule" do
    assert Email.valid?("pietro@example.com")
    assert Email.valid?("a..b@example.com")
    assert Email.valid?(".a@example.com")
    assert Email.valid?("USER@EXAMPLE.COM")
    assert Email.valid?("user@192.168.0.1")
    assert Email.valid?("user@localhost")
    assert Email.valid?("user@example.com ")
    assert Email.valid?("user@" <> String.duplicate("a", 63) <> ".com")
    refute Email.valid?("user@" <> String.duplicate("a", 64) <> ".com")
    refute Email.valid?("user@-example.com")
    refute Email.valid?("user@example.com.")
    refute Email.valid?("user name@example.com")
    refute Email.valid?("\"a b\"@example.com")
    refute Email.valid?("user@[192.168.0.1]")
    refute Email.valid?("usuário@exemplo.com.br")
    refute Email.valid?("user@@example.com")
  end

  test "the cap counts the raw input, before the trim" do
    assert Email.valid?(String.duplicate("a", 244) <> "@example.com")
    refute Email.valid?(String.duplicate("a", 245) <> "@example.com")
    refute Email.valid?(" " <> String.duplicate("a", 244) <> "@example.com")
  end

  test "a value that is not text, or is empty, gives false and never an error" do
    refute Email.valid?(nil)
    refute Email.valid?(42)
    refute Email.valid?("")
    refute Email.valid?("   ")
    refute Email.valid?(<<255, ?@>>)
  end
end
