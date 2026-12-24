defmodule BrasilInterface.NfseKeyTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Error
  alias BrasilInterface.NfseKey

  @valid "35503082299999999000191000000000012326100000045674"
  @cpf "355030821000600000000600000000000001260700001A1B22"
  @cnpj_letters "35503082212ABC34501DE350000000000001260700001A1B23"
  @wrong_digit "31062001251235800000112230000000173023019580208160"

  # The character at 0-based `index` replaced by `char`, the rest kept.
  defp with_char(s, index, char),
    do: String.slice(s, 0, index) <> char <> String.slice(s, (index + 1)..-1//1)

  test "valid? checks the shape, the federal identifier and the check digit" do
    spaced = " 3550308 2299999999000191000000000012326100000045674 "
    lower = String.downcase(@cnpj_letters)
    bad_position = with_char(@valid, 8, "3")
    prefixed = "NFS" <> @valid
    long = String.duplicate("0", 257)

    assert NfseKey.valid?(@valid)
    assert NfseKey.valid?(spaced)
    assert NfseKey.valid?(@cpf)
    assert NfseKey.valid?(lower)
    refute NfseKey.valid?(@wrong_digit)
    refute NfseKey.valid?(bad_position)
    refute NfseKey.valid?(prefixed)
    refute NfseKey.valid?(nil)
    refute NfseKey.valid?(<<0xFF>>)
    refute NfseKey.valid?(long)
  end

  test "parse gives the 50-character canonical form, and checks the federal identifier, not the check digit" do
    spaced = " 3550308 2299999999000191000000000012326100000045674 "
    lower_cpf = String.downcase(@cpf)

    assert NfseKey.parse(spaced) == {:ok, @valid}
    assert NfseKey.parse!(lower_cpf) == @cpf
    assert NfseKey.parse!(@cnpj_letters) == @cnpj_letters
    assert NfseKey.parse(@wrong_digit) == {:ok, @wrong_digit}
  end

  test "an error names the rule that failed: a symbol R2, a wrong place R4, a wrong length R1, a bad federal identifier R5" do
    prefixed = "NFS" <> @valid
    dash = with_char(@valid, 7, "-")
    letter = with_char(@valid, 0, "A")
    accented = with_char(@valid, 0, "é")
    bad_kind = with_char(@valid, 8, "3")
    cpf_zeros = with_char(@cpf, 9, "1")
    cpf_letter = with_char(@cpf, 12, "A")

    assert {:error, %Error{kind: :invalid_input, function: "nfseKey.parse", rule: "nfseKey.R1"}} =
             NfseKey.parse(prefixed)

    assert {:error, %Error{kind: :invalid_input, rule: "nfseKey.R2"}} = NfseKey.parse(dash)
    assert {:error, %Error{kind: :invalid_input, rule: "nfseKey.R4"}} = NfseKey.parse(letter)
    assert {:error, %Error{kind: :invalid_input, rule: "nfseKey.R2"}} = NfseKey.parse(accented)
    assert {:error, %Error{kind: :invalid_input, rule: "nfseKey.R1"}} = NfseKey.parse(nil)
    assert {:error, %Error{kind: :invalid_input, rule: "nfseKey.R1"}} = NfseKey.parse(<<0xFF>>)
    assert {:error, %Error{kind: :invalid_input, rule: "nfseKey.R5"}} = NfseKey.parse(bad_kind)
    assert {:error, %Error{kind: :invalid_input, rule: "nfseKey.R5"}} = NfseKey.parse(cpf_zeros)
    assert {:error, %Error{kind: :invalid_input, rule: "nfseKey.R5"}} = NfseKey.parse(cpf_letter)
  end

  test "get_info gives the fields of a valid key, with the year read as 20AA" do
    assert {:ok, info} = NfseKey.get_info(@valid)

    assert info == %NfseKey.Info{
             municipality_code: "3550308",
             environment: "2",
             federal_id_kind: "2",
             federal_id: "99999999000191",
             number: "0000000000123",
             year_month: "2026-10",
             series: "00000",
             random_code: "4567",
             check_digit: "4"
           }

    assert %NfseKey.Info{federal_id: "12ABC34501DE35", random_code: "A1B2", check_digit: "3"} =
             NfseKey.get_info!(@cnpj_letters)

    assert %NfseKey.Info{federal_id_kind: "1", federal_id: "00060000000060", check_digit: "2"} =
             NfseKey.get_info!(@cpf)
  end

  test "get_info of a wrong check digit is invalid_check_digit, and the raising twins raise" do
    assert {:error,
            %Error{kind: :invalid_check_digit, function: "nfseKey.getInfo", rule: "nfseKey.R8"}} =
             NfseKey.get_info(@wrong_digit)

    assert_raise Error, fn -> NfseKey.get_info!(@wrong_digit) end
    assert_raise Error, fn -> NfseKey.get_info!("1") end
    assert_raise Error, fn -> NfseKey.parse!("1") end
  end
end
