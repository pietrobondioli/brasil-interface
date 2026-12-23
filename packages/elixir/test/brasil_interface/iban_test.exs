defmodule BrasilInterface.IbanTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Error
  alias BrasilInterface.Iban

  @valid "BR1800360305000010009795493C1"
  @holder_zero "BR4500360305000010009795493C0"
  @type_one "BR450036030500001000979549311"

  test "valid? accepts a valid Brazilian IBAN, grouped or not, in any case" do
    assert Iban.valid?(@valid)
    assert Iban.valid?("BR18 0036 0305 0000 1000 9795 493C 1")
    assert Iban.valid?("br1800360305000010009795493c1")
    assert Iban.valid?("BR9200000000000010000000001C1")
  end

  test "valid? accepts any ASCII account type and holder" do
    assert Iban.valid?(@holder_zero)
    assert Iban.valid?(@type_one)
  end

  test "valid? is false for a wrong check pair or a bad mod-97" do
    refute Iban.valid?("BR9800360305000010009795493C1")
    refute Iban.valid?("BR0000360305000010009795493C1")
    refute Iban.valid?("BR0100360305000010009795493C1")
    refute Iban.valid?("BR1800360305000020009795493C1")
  end

  test "valid? is false for another country, a wrong length, or a dotted value" do
    refute Iban.valid?("PT1800360305000010009795493C1")
    refute Iban.valid?("BR1800360305000010009795493")
    refute Iban.valid?("BR1800360305000010009795493C10")
    refute Iban.valid?("BR18.0036.0305.0000.1000.9795.493C.1")
    refute Iban.valid?("")
    refute Iban.valid?("BR" <> String.duplicate("1", 255))
    refute Iban.valid?(nil)
  end

  test "format groups the canonical form in fours" do
    assert Iban.format("br1800360305000010009795493c1") ==
             {:ok, "BR18 0036 0305 0000 1000 9795 493C 1"}

    assert Iban.format!(" BR18 0036 0305 0000 1000 9795 493C 1 ") ==
             "BR18 0036 0305 0000 1000 9795 493C 1"
  end

  test "parse gives the 29-character canonical form" do
    assert Iban.parse("BR18 0036 0305 0000 1000 9795 493C 1") == {:ok, @valid}
    assert Iban.parse!("BR18 0036 0305 0000 1000 9795 493C 1") == @valid
  end

  test "a wrong shape is iban.R1 for each function" do
    assert {:error, %Error{kind: :invalid_input, function: "iban.format", rule: "iban.R2"}} =
             Iban.format("PT1800360305000010009795493C1")

    assert {:error, %Error{rule: "iban.R1"}} = Iban.parse("BR1800360305000010009795493")
    assert {:error, %Error{rule: "iban.R1"}} = Iban.get_info("")
  end

  test "get_info gives the ispb, branch, account, account type and holder" do
    assert {:ok, %Iban.Info{ispb: "00000000", branch: "00001", account: "0000000001"} = info} =
             Iban.get_info("BR9200000000000010000000001C1")

    assert {info.account_type, info.holder} == {"C", "1"}
    assert {:ok, %Iban.Info{holder: "0"}} = Iban.get_info(@holder_zero)
    assert Iban.get_info!(@type_one).account_type == "1"
  end

  test "get_info names iban.R3 for a pair out of range and iban.R4 for a bad mod-97" do
    assert {:error, %Error{kind: :invalid_check_digit, function: "iban.getInfo", rule: "iban.R3"}} =
             Iban.get_info("BR0000360305000010009795493C1")

    assert {:error, %Error{kind: :invalid_check_digit, rule: "iban.R4"}} =
             Iban.get_info("BR9800360305000010009795493C1")
  end
end
