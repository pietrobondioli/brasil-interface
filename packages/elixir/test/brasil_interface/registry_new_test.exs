defmodule BrasilInterface.RegistryNewTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Bank
  alias BrasilInterface.Cid10
  alias BrasilInterface.Cns
  alias BrasilInterface.CreditCard
  alias BrasilInterface.Gtin
  alias BrasilInterface.Iban
  alias BrasilInterface.Isbn
  alias BrasilInterface.Passport
  alias BrasilInterface.Registry
  alias BrasilInterface.State
  alias BrasilInterface.Vin

  test "registry: bank, cid10, cns, creditCard, gtin, iban, isbn, passport, state and vin call their domain" do
    valid = "BR1800360305000010009795493C1"

    checks = [
      {"passport.isValid", ["CS265436"], Passport.valid?("CS265436")},
      {"passport.format", ["fh 123456"], Passport.format("fh 123456")},
      {"passport.parse", ["AB 123456"], Passport.parse("AB 123456")},
      {"state.getByIbgeCode", ["35"], State.get_by_ibge_code("35")},
      {"state.getNameByCode", ["35"], State.get_name_by_code("35")},
      {"state.getCodeByName", ["Pará"], State.get_code_by_name("Pará")},
      {"state.getTimezone", ["DF"], State.get_timezone("DF")},
      {"state.list", [], State.list()},
      {"state.listByRegion", ["S"], State.list_by_region("S")},
      {"state.getRegions", [], State.get_regions()},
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
      {"creditCard.isValid", ["4242424242424242"], CreditCard.valid?("4242424242424242")},
      {"vin.isValid", ["1M8GDM9AXKP042788"], Vin.valid?("1M8GDM9AXKP042788")},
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
      assert {:ok, {call, _params, _options}} = Registry.fetch(id)
      assert call.(args, []) == expected, id
    end
  end

  test "registry: passport.generate is random, and unknown ids are not found" do
    assert {:ok, {call, _params, []}} = Registry.fetch("passport.generate")
    value = call.([], [])
    assert Passport.valid?(value)

    assert Registry.fetch("passport.nope") == :error
    assert Registry.fetch("state.nope") == :error
    assert Registry.fetch("creditCard.nope") == :error
    assert Registry.fetch("vin.nope") == :error
  end
end
