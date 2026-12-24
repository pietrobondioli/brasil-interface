defmodule BrasilInterface.CertidaoTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Certidao
  alias BrasilInterface.Error
  alias BrasilInterface.Registry

  @over_cap String.duplicate("1", 257)

  test "format builds the mask from the 16 digits, or keeps a masked value" do
    assert Certidao.format("1234562000000188") == {:ok, "123456.2.0000001-88"}
    assert Certidao.format("123456.2.0000001-88") == {:ok, "123456.2.0000001-88"}
    assert Certidao.format("123456.3.0000001-88") == {:ok, "123456.3.0000001-88"}
    assert Certidao.format!(" 123456.2.0000001-88 ") == "123456.2.0000001-88"
  end

  test "parse gives the 16 digits, and neither checks the check digits" do
    assert Certidao.parse("123456.2.0000001-88") == {:ok, "1234562000000188"}
    assert Certidao.parse!("1234562000000188") == "1234562000000188"
    assert Certidao.format("123456.2.0000001-00") == {:ok, "123456.2.0000001-00"}
    assert Certidao.parse("123456.2.0000001-00") == {:ok, "1234562000000100"}
  end

  test "the book must be 2 or 3 (certidao.R3)" do
    assert {:error,
            %Error{kind: :invalid_input, function: "certidao.format", rule: "certidao.R3"}} =
             Certidao.format("1234564000000188")

    assert {:error, %Error{kind: :invalid_input, rule: "certidao.R3"}} =
             Certidao.parse("123456.4.0000001-88")
  end

  test "a separator in another place, or a slash, names R2" do
    assert {:error, %Error{kind: :invalid_input, rule: "certidao.R2"}} =
             Certidao.parse(".23456.2.0000001-88")

    assert {:error, %Error{kind: :invalid_input, rule: "certidao.R2"}} =
             Certidao.parse("123456-2.0000001-88")

    assert {:error, %Error{kind: :invalid_input, rule: "certidao.R2"}} =
             Certidao.parse("123456.2.0000001/88")

    assert {:error, %Error{kind: :invalid_input, rule: "certidao.R2"}} =
             Certidao.parse("123456 2.0000001-88")
  end

  test "a letter, a wrong length, an empty or a non-text value names R1" do
    assert {:error, %Error{kind: :invalid_input, rule: "certidao.R1"}} =
             Certidao.format("A23456.2.0000001-88")

    assert {:error, %Error{kind: :invalid_input, rule: "certidao.R1"}} =
             Certidao.parse("123456220000018")

    assert {:error, %Error{kind: :invalid_input, rule: "certidao.R1"}} =
             Certidao.parse("12345620000001889")

    assert {:error, %Error{kind: :invalid_input, rule: "certidao.R1"}} = Certidao.parse("")
    assert {:error, %Error{kind: :invalid_input, rule: "certidao.R1"}} = Certidao.parse(nil)

    assert {:error, %Error{kind: :invalid_input, rule: "certidao.R1"}} =
             Certidao.parse(@over_cap)

    assert {:error, %Error{kind: :invalid_input, rule: "certidao.R1"}} = Certidao.parse(<<255>>)
  end

  test "get_info gives the four fields of a valid CNM" do
    assert {:ok, %Certidao.Info{cns: "123456", book: "2", number: "0000001", check_digits: "88"}} =
             Certidao.get_info("123456.2.0000001-88")

    assert %Certidao.Info{check_digits: "98"} = Certidao.get_info!("970000.2.0000042-98")
  end

  test "get_info raises invalid_check_digit (certidao.R4) for wrong digits, after the shape" do
    assert {:error,
            %Error{
              kind: :invalid_check_digit,
              function: "certidao.getInfo",
              rule: "certidao.R4"
            }} = Certidao.get_info("970000.2.0000042-01")

    assert {:error, %Error{kind: :invalid_input, rule: "certidao.R1"}} =
             Certidao.get_info("97000020000042")

    assert_raise Error, fn -> Certidao.get_info!("970000.2.0000042-01") end
  end

  test "registry: the certidao ids call their domain, unknown ids are not found" do
    assert {:ok, {format, _params, []}} = Registry.fetch("certidao.format")
    assert format.(["1234562000000188"], []) == {:ok, "123456.2.0000001-88"}

    assert {:ok, {parse, _params, []}} = Registry.fetch("certidao.parse")
    assert parse.(["123456.2.0000001-88"], []) == {:ok, "1234562000000188"}

    assert {:ok, {get_info, _params, []}} = Registry.fetch("certidao.getInfo")

    assert {:ok, %Certidao.Info{cns: "123456"}} = get_info.(["123456.2.0000001-88"], [])

    assert Registry.fetch("certidao.isValid") == :error
  end
end
