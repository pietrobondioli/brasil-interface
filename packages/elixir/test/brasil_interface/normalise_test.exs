defmodule BrasilInterface.NormaliseTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Normalise

  @digits ~r/\A[0-9]{11}\z/

  defp canonical(value), do: Normalise.canonical("test.fn", value, " .-", @digits)

  test "trims the White_Space set but not U+FEFF" do
    assert canonical("　  52998224725\u0085") == {:ok, "52998224725"}
    assert {:error, _error} = canonical("﻿52998224725")
  end

  test "caps at 256 code points, counting astral characters once" do
    assert {:error, _error} = canonical(String.duplicate("1", 256) <> "1")
    assert {:error, _error} = canonical(String.duplicate("\u{1F600}", 257))
    assert {:error, _error} = canonical(String.duplicate("1", 256))
  end

  test "rejects non-strings and non-UTF-8 bytes" do
    assert {:error, _error} = canonical(52_998_224_725)
    assert {:error, _error} = canonical(<<0xFF, 0xFE>>)
  end
end
