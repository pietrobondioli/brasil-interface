defmodule BrasilInterface.BrDateBusinessTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.BrDate
  alias BrasilInterface.Error

  test "business_day? is false on a weekend, a holiday and a bad date" do
    assert BrDate.business_day?("2026-01-02")
    refute BrDate.business_day?("2026-01-03")
    refute BrDate.business_day?("2026-01-01")
    refute BrDate.business_day?("2026-04-21")
    refute BrDate.business_day?("2026-02-30")
    refute BrDate.business_day?(20_260_102)
  end

  test "add_business_days skips weekends and holidays, and n = 0 returns the date" do
    assert {:ok, "2026-01-05"} = BrDate.add_business_days("2026-01-02", 1)
    assert {:ok, "2026-01-02"} = BrDate.add_business_days("2026-01-02", 0)
    assert {:ok, "2026-01-03"} = BrDate.add_business_days("2026-01-03", 0)
  end

  test "sub_business_days is the mirror of add_business_days" do
    assert {:ok, "2026-01-02"} = BrDate.sub_business_days("2026-01-05", 1)
    assert {:ok, "2026-01-02"} = BrDate.sub_business_days("2026-01-02", 0)
  end

  test "add and sub return invalid_argument for a negative or fractional n" do
    assert {:error, %Error{kind: :invalid_argument}} = BrDate.add_business_days("2026-01-02", -1)
    assert {:error, %Error{kind: :invalid_argument}} = BrDate.sub_business_days("2026-01-02", 1.5)
  end

  test "add and sub return invalid_input for a bad date" do
    assert {:error, %Error{kind: :invalid_input}} = BrDate.add_business_days("2026-02-30", 1)
    assert {:error, %Error{kind: :invalid_input}} = BrDate.sub_business_days("not-a-date", 1)
  end

  test "add and sub return out_of_range when the walk leaves 0001-01-01 to 9999-12-31" do
    # Too many days for the room left: checked before any walk.
    assert {:error, %Error{kind: :out_of_range}} = BrDate.add_business_days("9999-12-31", 1)
    assert {:error, %Error{kind: :out_of_range}} = BrDate.sub_business_days("0001-01-01", 1)

    # Enough room on the calendar, but not enough business days before its end.
    assert {:error, %Error{kind: :out_of_range}} = BrDate.add_business_days("9999-12-25", 6)
    assert {:error, %Error{kind: :out_of_range}} = BrDate.sub_business_days("0001-01-08", 6)
  end

  test "add_business_days reaches the last day of the range when the count fits" do
    assert {:ok, "9999-12-31"} = BrDate.add_business_days("9999-12-25", 5)
  end

  test "a UF on hold is unsupported" do
    assert {:error, %Error{kind: :unsupported}} =
             BrDate.add_business_days("2026-01-02", 1, uf: "AM")

    assert {:error, %Error{kind: :unsupported}} =
             BrDate.sub_business_days("2026-01-02", 1, uf: "AM")
  end

  test "difference_in_business_days counts (start, end] and is negative when end is first" do
    assert {:ok, 5} = BrDate.difference_in_business_days("2026-01-02", "2026-01-09")
    assert {:ok, -5} = BrDate.difference_in_business_days("2026-01-09", "2026-01-02")
    assert {:ok, 0} = BrDate.difference_in_business_days("2026-01-02", "2026-01-02")
  end

  test "difference_in_business_days returns invalid_input for a bad date" do
    assert {:error, %Error{kind: :invalid_input}} =
             BrDate.difference_in_business_days("2026-02-30", "2026-01-09")
  end
end
