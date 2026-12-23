defmodule BrasilInterface.ClassTribTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.ClassTrib

  test "valid? accepts the six digits, with spaces at any place and at the ends" do
    assert ClassTrib.valid?("000001")
    assert ClassTrib.valid?(" 410999 ")
    assert ClassTrib.valid?("41 0999")
    assert ClassTrib.valid?("000006")
  end

  test "valid? rejects a code not on the page, a wrong length, a hyphen, a dot, a letter and an empty value" do
    refute ClassTrib.valid?("000007")
    refute ClassTrib.valid?("999999")
    refute ClassTrib.valid?("000-001")
    refute ClassTrib.valid?("000.001")
    refute ClassTrib.valid?("00001")
    refute ClassTrib.valid?("0000é1")
    refute ClassTrib.valid?("")
    refute ClassTrib.valid?(nil)
  end

  test "get returns the record of a code, with its CST" do
    assert ClassTrib.get("550029") == %ClassTrib.Info{
             code: "550029",
             description: "Zona de Processamento de Exportação",
             cst: "550",
             valid_from: "2026-01-01",
             valid_until: nil
           }

    assert %ClassTrib.Info{code: "410999", cst: "410"} = ClassTrib.get("41 0999")
  end

  test "get keeps an ended code, with its end date" do
    assert ClassTrib.valid?("220001")

    assert %ClassTrib.Info{valid_from: "2025-05-05", valid_until: "2026-01-01"} =
             ClassTrib.get("220001")
  end

  test "get gives nil for an unknown code, a malformed key and a value that is not text" do
    assert ClassTrib.get("000007") == nil
    assert ClassTrib.get("000-001") == nil
    long = String.duplicate("0", 257)
    assert ClassTrib.get(long) == nil
    assert ClassTrib.get(nil) == nil
  end
end
