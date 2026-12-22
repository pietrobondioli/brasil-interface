defmodule BrasilInterface.BankTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Bank

  test "get_by_code finds the participant after trimming" do
    assert %Bank.Info{ispb: "00000000", short_name: "BCO DO BRASIL S.A.", code: "001"} =
             Bank.get_by_code(" 001 ")

    assert %Bank.Info{participates_in_compe: true} = Bank.get_by_code("001")
    assert %Bank.Info{short_name: "CAIXA ECONOMICA FEDERAL"} = Bank.get_by_code("104")
  end

  test "get_by_ispb finds the participant, with a missing code as nil" do
    assert %Bank.Info{code: "001"} = Bank.get_by_ispb("00000000")

    assert %Bank.Info{short_name: "Bacen", code: nil, participates_in_compe: false} =
             Bank.get_by_ispb("00038166")

    assert %Bank.Info{short_name: "Balcão B3"} = Bank.get_by_ispb(" 28719664 ")
  end

  test "an absent or malformed key gives nil" do
    for key <- ["000", "0", "01", "n/a", "", "１２３", String.duplicate("0", 257), nil] do
      assert Bank.get_by_code(key) == nil
    end

    for key <- ["99999999", "0000000", "0000000a", "", nil] do
      assert Bank.get_by_ispb(key) == nil
    end
  end

  test "list gives the 474 participants in ascending ISPB order" do
    everyone = Bank.list()

    assert length(everyone) == 474
    assert hd(everyone).ispb == "00000000"
    ispbs = Enum.map(everyone, & &1.ispb)
    assert ispbs == Enum.sort(ispbs)
  end
end
