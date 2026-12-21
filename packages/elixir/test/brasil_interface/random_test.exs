defmodule BrasilInterface.RandomTest do
  # The all-same retry in each generator is reached only when the random source repeats one
  # character, so the test injects a source that does so for the first draws, then random.
  use ExUnit.Case, async: true

  alias BrasilInterface.Cnh
  alias BrasilInterface.Cpf
  alias BrasilInterface.Digits
  alias BrasilInterface.Pis

  defp scripted(char, n) do
    counter = :counters.new(1, [])

    fn chars ->
      :counters.add(counter, 1, 1)
      if :counters.get(counter, 1) <= n, do: char, else: Enum.random(chars)
    end
  end

  test "generators retry an all-same draw" do
    cpf = Cpf.generate([], scripted("7", 9))
    assert Cpf.valid?(cpf)
    refute Digits.all_same?(cpf)

    pis = Pis.generate([], scripted("0", 10))
    assert Pis.valid?(pis)

    pick = scripted("5", 9)
    cnh = Cnh.generate(pick)
    assert Cnh.valid?(cnh)
  end

  test "random draws take characters from the pick function" do
    assert Digits.random(3, "ab", fn [c | _rest] -> c end) == "aaa"
    assert Digits.random(0, "ab") == ""
  end
end
