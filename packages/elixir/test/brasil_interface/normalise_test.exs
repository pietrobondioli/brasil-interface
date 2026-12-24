defmodule BrasilInterface.NormaliseTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Normalise

  @digits ~r/\A[0-9]{11}\z/

  defp canonical(value), do: Normalise.canonical("test.fn", value, " .-", @digits, "test.R1")

  test "trims the White_Space set but not U+FEFF" do
    assert canonical("　  17286809725\u0085") == {:ok, "17286809725"}
    assert {:error, _error} = canonical("﻿17286809725")
  end

  # Quadratic time would take minutes here.
  @tag timeout: 20_000
  test "reads a long run of spaces inside a value in linear time" do
    value = "x" <> String.duplicate(" ", 200_000) <> "x"
    refute BrasilInterface.PixCode.valid?(value)
  end

  test "caps at 256 code points, counting astral characters once" do
    assert {:error, _error} = canonical(String.duplicate("1", 256) <> "1")
    assert {:error, _error} = canonical(String.duplicate("\u{1F600}", 257))

    assert {:ok, _value} =
             Normalise.canonical(
               "test.fn",
               String.duplicate("1", 256),
               " .-",
               ~r/\A[0-9]{256}\z/,
               "test.R1"
             )
  end

  test "rejects non-strings and non-UTF-8 bytes" do
    assert {:error, _error} = canonical(52_998_224_725)
    assert {:error, _error} = canonical(<<0xFF, 0xFE>>)
  end
end
