defmodule BrasilInterface.RegistryNewTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Bank
  alias BrasilInterface.Cid10
  alias BrasilInterface.Cns
  alias BrasilInterface.Gtin
  alias BrasilInterface.Iban
  alias BrasilInterface.Isbn
  alias BrasilInterface.Registry

  test "registry: bank, cid10, cns, gtin, iban and isbn call their domain" do
    valid = "BR1800360305000010009795493C1"

    checks = [
      {"bank.getByCode", ["001"], Bank.get_by_code("001")},
      {"bank.getByIspb", ["00000000"], Bank.get_by_ispb("00000000")},
      {"bank.list", [], Bank.list()},
      {"cid10.isValid", ["A00.0"], Cid10.valid?("A00.0")},
      {"cid10.format", ["A000"], Cid10.format("A000")},
      {"cid10.parse", ["A00.0"], Cid10.parse("A00.0")},
      {"cid10.get", ["A00.0"], Cid10.get("A00.0")},
      {"cns.isValid", ["123456789010000"], Cns.valid?("123456789010000")},
      {"cns.format", ["123456789010000"], Cns.format("123456789010000")},
      {"cns.parse", ["123456789010000"], Cns.parse("123456789010000")},
      {"iban.isValid", [valid], Iban.valid?(valid)},
      {"iban.format", [valid], Iban.format(valid)},
      {"iban.parse", [valid], Iban.parse(valid)},
      {"iban.getInfo", [valid], Iban.get_info(valid)},
      {"gtin.isValid", ["73513537"], Gtin.valid?("73513537")},
      {"gtin.getInfo", ["73513537"], Gtin.get_info("73513537")},
      {"isbn.isValid", ["9780306406157"], Isbn.valid?("9780306406157")},
      {"isbn.format", ["978-0-306-40615-7"], Isbn.format("978-0-306-40615-7")},
      {"isbn.parse", ["978-0-306-40615-7"], Isbn.parse("978-0-306-40615-7")},
      {"isbn.getInfo", ["9780306406157"], Isbn.get_info("9780306406157")}
    ]

    for {id, args, expected} <- checks do
      assert {:ok, {call, _options}} = Registry.fetch(id)
      assert call.(args, []) == expected, id
    end
  end
end
