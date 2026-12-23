defmodule BrasilInterface.DomainsTest do
  # The raising twins, and the errors the spec cases do not reach. Values come from the spec cases.
  use ExUnit.Case, async: true

  alias BrasilInterface.Boleto
  alias BrasilInterface.BrDate
  alias BrasilInterface.Currency
  alias BrasilInterface.Error
  alias BrasilInterface.Ie
  alias BrasilInterface.IsoDate
  alias BrasilInterface.Municipality
  alias BrasilInterface.PixCode
  alias BrasilInterface.Registry
  alias BrasilInterface.Wire

  @pix "00020126580014br.gov.bcb.pix0136123e4567-e12b-12d1-a456-4266554400005204000053039865802BR5913Fulano de Tal6008BRASILIA62070503***63041D3D"
  @barcode "00196100000000123450000001234567890123456789"

  test "inscricao estadual: twins return the value or raise" do
    assert Ie.format!("110042490114", "SP") == "110.042.490.114"
    assert Ie.parse!(" 110.042.490.114 ", "SP") == "110042490114"
    assert Ie.valid?("110.042.490.114", "SP") === true
    assert Ie.valid?("110.042.490.114", "SP", []) === true
    assert Ie.valid?("1", "SP", []) === false
    assert_raise Error, fn -> Ie.format!("1", "SP") end
    assert_raise Error, fn -> Ie.parse!("1", "SP") end
    assert_raise Error, fn -> Ie.valid?("110.042.490.114", "RJ", []) end
    assert_raise Error, fn -> Ie.valid?("110.042.490.114", "XX") end
    assert_raise Error, fn -> Ie.valid?("110.042.490.114", "SP", nope: 1) end
  end

  test "currency: twins return the value or raise" do
    assert Currency.format!("1234.5") == "R$ 1.234,50"
    assert Currency.convert_to_words!("1", []) == "um real"
    assert Currency.convert_to_words!("1") == "um real"
    assert Currency.convert_to_words("1") == {:ok, "um real"}
    assert_raise Error, fn -> Currency.format!("1.234") end
    assert_raise Error, fn -> Currency.convert_to_words!("1000000000000", []) end
  end

  test "municipality: a name in a UF gives its code, and a bad UF raises" do
    assert Municipality.get_code_by_name!("Ariquemes", "RO") == "1100023"
    assert_raise Error, fn -> Municipality.get_code_by_name!("Ariquemes", "XX") end
  end

  test "date: holidays, the twins, and non-text dates are not holidays" do
    assert BrDate.holiday?(20_260_101, []) === false
    assert BrDate.holiday?("2026-01-01", []) === true
    assert BrDate.holiday?("2026-01-01") === true
    assert BrDate.holiday?("2026-01-01", uf: "SP") === true

    assert [%BrDate.Holiday{date: "2026-01-01", scope: "BR"} | _rest] =
             BrDate.get_holidays!(2026, [])

    assert [%BrDate.Holiday{} | _rest] = BrDate.get_holidays!(2026)
    assert {:ok, [%BrDate.Holiday{} | _rest]} = BrDate.get_holidays(2026)
    assert_raise Error, fn -> BrDate.get_holidays!(0, []) end
    assert_raise Error, fn -> BrDate.holiday?("2026-01-01", nope: 1) end
    assert_raise Error, fn -> BrDate.holiday?("2026-01-01", uf: "XX") end
  end

  test "boleto: twins return the value or raise" do
    assert Boleto.parse!(@barcode) == @barcode
    assert %Boleto.Info{type: "bancario"} = Boleto.get_info!(@barcode, [])
    assert %Boleto.Info{type: "bancario"} = Boleto.get_info!(@barcode)
    assert {:ok, %Boleto.Info{type: "bancario"}} = Boleto.get_info(@barcode)
    assert_raise Error, fn -> Boleto.parse!("1") end
    assert_raise Error, fn -> Boleto.get_info!("1", []) end
  end

  test "pix code: the fields of a payload, its twins, and the build rules" do
    assert %PixCode.Info{merchant_name: "Fulano de Tal", txid: "***"} = PixCode.get_info!(@pix)
    assert_raise Error, fn -> PixCode.get_info!("x") end

    assert {:ok, built} =
             PixCode.build(%PixCode.Input{pix_key: "x", merchant_name: "n", merchant_city: "c"})

    assert PixCode.valid?(built)

    assert PixCode.build!(%PixCode.Input{pix_key: "x", merchant_name: "n", merchant_city: "c"}) ==
             built

    no_key = struct(PixCode.Input, merchant_name: "n", merchant_city: "c")

    assert_raise Error, fn -> PixCode.build!(no_key) end
  end

  test "pix code: fields that are not an Input are invalid_argument, and build! raises it" do
    for fields <- [nil, "x", %{pix_key: "x", merchant_name: "n", merchant_city: "c"}, 1] do
      assert {:error, %Error{kind: :invalid_argument, function: "pixCode.build"}} =
               PixCode.build(fields)
    end

    assert_raise Error, fn -> PixCode.build!(nil) end
  end

  test "text that is not valid UTF-8 is not a match, and a bad UF is invalid_argument, never a raise" do
    bad = <<0xFF, 0xFE>>
    assert PixCode.valid?(bad) === false
    assert {:error, %Error{kind: :invalid_input}} = PixCode.get_info(bad)
    assert {:error, %Error{kind: :invalid_argument}} = Ie.format("110042490114", bad)
    assert {:error, %Error{kind: :invalid_argument}} = Ie.parse("110042490114", bad)
    assert_raise Error, fn -> Ie.valid?("110042490114", bad) end
    assert {:ok, nil} = Municipality.get_code_by_name(bad, "RO")

    assert {:error, %Error{kind: :invalid_argument}} =
             Municipality.get_code_by_name("Ariquemes", bad)
  end

  test "pix code: a field 62 whose sub-fields do not parse is not a payload" do
    bad = String.replace(@pix, "0503***", "05ZZ***")
    assert PixCode.valid?(bad) == false
    assert {:error, %Error{kind: :invalid_input}} = PixCode.get_info(bad)
  end

  test "wire: a record is built from an object only" do
    assert %PixCode.Input{pix_key: "k"} =
             Wire.record("f", PixCode.Input, %{"pixKey" => "k"}, "fields")

    assert_raise Error, fn -> Wire.record("f", PixCode.Input, "x", "fields") end
    assert_raise Error, fn -> Wire.record("f", PixCode.Input, %{"nope" => 1}, "fields") end
  end

  test "registry: an unknown domain or function is :error" do
    for id <-
          ~w(cpf cnpj pis cnh voterId renavam ie municipality currency date pixCode boleto caepf cei cno rg cep email licensePlate phone legalProcess bank cid10 cns iban gtin isbn nfeKey nfseKey cfop cest cst csosn) do
      assert Registry.fetch("#{id}.nope") == :error
    end

    assert Registry.fetch("nope.check") == :error
  end

  test "isoDate: a day that is not text is not a day" do
    assert IsoDate.parse_day(nil) == nil
    assert IsoDate.parse_day("0000-01-01") == nil
  end
end
