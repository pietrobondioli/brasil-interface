defmodule BrasilInterface.ServiceItemTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Registry
  alias BrasilInterface.ServiceItem

  test "valid? accepts the subitems with a wording, with a space inside and at the ends" do
    assert ServiceItem.valid?("1.01")
    assert ServiceItem.valid?("40.01")
    assert ServiceItem.valid?("1.03")
    assert ServiceItem.valid?(" 1.02 ")
    assert ServiceItem.valid?("1. 02")
  end

  test "valid? rejects a vetoed subitem, a leading zero, an item out of range, a wrong shape and a stray character" do
    refute ServiceItem.valid?("3.01")
    refute ServiceItem.valid?("01.01")
    refute ServiceItem.valid?("41.01")
    refute ServiceItem.valid?("1.1")
    refute ServiceItem.valid?("1.0100")
    refute ServiceItem.valid?("1-01")
    refute ServiceItem.valid?("1.0a")
    refute ServiceItem.valid?("１.０１")
    refute ServiceItem.valid?("1.01.")
  end

  test "valid? gives false, not a raise, for a value that is not text or is over 256 code points" do
    refute ServiceItem.valid?(nil)
    refute ServiceItem.valid?("1.01" <> String.duplicate(" ", 253))
  end

  test "get returns the subitem with the wording in force" do
    assert ServiceItem.get("1.01") == %ServiceItem.Info{
             code: "1.01",
             description: "Análise e desenvolvimento de sistemas."
           }

    assert %ServiceItem.Info{description: "Programação."} = ServiceItem.get(" 1.02 ")

    assert %ServiceItem.Info{description: "Processamento, armazenamento ou hospedagem" <> _rest} =
             ServiceItem.get("1.03")
  end

  test "get gives nil for a vetoed subitem, a wrong shape and a value that is not text" do
    assert ServiceItem.get("3.01") == nil
    assert ServiceItem.get("01.01") == nil
    assert ServiceItem.get("41.01") == nil
    assert ServiceItem.get(nil) == nil
  end

  test "registry: serviceItem.isValid and serviceItem.get call their domain" do
    checks = [
      {"serviceItem.isValid", ["1.01"], ServiceItem.valid?("1.01")},
      {"serviceItem.get", ["1.01"], ServiceItem.get("1.01")}
    ]

    for {id, args, expected} <- checks do
      assert {:ok, {call, _params, []}} = Registry.fetch(id)
      assert call.(args, []) == expected, id
    end

    assert Registry.fetch("serviceItem.nope") == :error
  end
end
