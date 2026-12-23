defmodule BrasilInterface.CstIbsCbsTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.CstIbsCbs

  test "valid? accepts the three digits, with spaces at any place and at the ends" do
    assert CstIbsCbs.valid?("830")
    assert CstIbsCbs.valid?(" 410 ")
    assert CstIbsCbs.valid?("4 10")
  end

  test "valid? rejects a code not on the page, a wrong length, a letter O and an empty value" do
    refute CstIbsCbs.valid?("001")
    refute CstIbsCbs.valid?("00")
    refute CstIbsCbs.valid?("0000")
    refute CstIbsCbs.valid?("41O")
    refute CstIbsCbs.valid?("")
  end

  test "get returns the record of a code, and nil for an unknown one" do
    assert CstIbsCbs.get("410") == %CstIbsCbs.Info{
             code: "410",
             description: "Imunidade e não incidência",
             valid_from: "2025-05-01",
             valid_until: nil
           }

    assert CstIbsCbs.get("001") == nil
    assert CstIbsCbs.get(nil) == nil
  end
end
