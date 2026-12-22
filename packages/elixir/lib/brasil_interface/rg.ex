# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Rg do
  @moduledoc """
  RG: state identity number, for each of the 27 UFs (rg.R1 to rg.R10).

  SP, RJ and MG have a shape and a check digit. Other UFs are checked for shape only (rg.R8).
  `valid?/3` raises `unsupported` for another UF unless `check_digit: false` (rg.R9).
  `generate/1` is test data only.
  """

  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise
  alias BrasilInterface.Options
  alias BrasilInterface.Uf

  @separators ".- "
  @checked ~w(SP RJ MG)
  @sp_weights [2, 3, 4, 5, 6, 7, 8, 9]
  @rj_weights [2, 1, 2, 1, 2, 1, 2]

  @typedoc "An option of valid?: `check_digit: false` checks the shape only (rg.R9)."
  @type valid_option :: {:check_digit, boolean()}

  @typedoc "An option of generate: `uf` is SP, RJ or MG (rg.R10), `formatted: true` masks the value."
  @type generate_option :: {:uf, String.t() | nil} | {:formatted, boolean()}

  @doc """
  Whether `value` is an RG of `uf`: its shape, and for SP, RJ and MG its check digit (rg.R1 to
  rg.R7). A bad value gives `false`. A bad option or UF raises, and so does `check_digit: true`
  for a UF without a check digit (rg.R9).
  """
  @spec valid?(String.t(), String.t(), [valid_option()]) :: boolean()
  def valid?(value, uf, opts \\ []) do
    %{check_digit: check_digit} =
      take!("rg.isValid", opts, [check_digit: {:boolean, true}], "rg.R9")

    uf =
      "rg.isValid"
      |> state(uf)
      |> Error.unwrap!()

    if check_digit and uf not in @checked,
      do: raise(unsupported("rg.isValid", "rg.R9"))

    case canonical("rg.isValid", value, uf) do
      {:ok, s} -> if check_digit, do: check?(uf, s), else: true
      {:error, _error} -> false
    end
  end

  @doc "Return the mask of the RG of `uf`: SP `dd.ddd.ddd-d`, RJ `d.ddd.ddd-d`, others unmasked."
  @spec format(String.t(), String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def format(value, uf) do
    with {:ok, uf} <- state("rg.format", uf),
         {:ok, s} <- canonical("rg.format", value, uf) do
      {:ok, display(uf, s)}
    end
  end

  @doc "Like `format/2`, raising on error."
  @spec format!(String.t(), String.t()) :: String.t()
  def format!(value, uf) do
    value
    |> format(uf)
    |> Error.unwrap!()
  end

  @doc "Return the canonical form of the RG of `uf`. MG gets its `M` added. The check digit is not checked."
  @spec parse(String.t(), String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value, uf) do
    with {:ok, uf} <- state("rg.parse", uf) do
      canonical("rg.parse", value, uf)
    end
  end

  @doc "Like `parse/2`, raising on error."
  @spec parse!(String.t(), String.t()) :: String.t()
  def parse!(value, uf) do
    value
    |> parse(uf)
    |> Error.unwrap!()
  end

  @doc """
  Return a random RG of SP, RJ or MG with a valid check digit, masked with `formatted: true`.
  Without `uf` the UF is picked at random. Test data only (rg.R10).
  """
  @spec generate([generate_option()]) :: String.t()
  def generate(opts \\ []) do
    %{uf: given_uf, formatted: formatted} =
      take!("rg.generate", opts, [uf: {:any, nil}, formatted: {:boolean, false}], "rg.R10")

    uf =
      case given_uf do
        nil ->
          Enum.random(@checked)

        value ->
          "rg.generate"
          |> state(value)
          |> Error.unwrap!()
      end

    if uf not in @checked, do: raise(unsupported("rg.generate", "rg.R10"))

    s = raw(uf)
    if formatted, do: display(uf, s), else: s
  end

  # Options names C-OPT-2 for a wrong value. RG names the option's own rule instead (rg.R9, rg.R10).
  defp take!(function, opts, schema, rule) do
    case Options.take(function, opts, schema) do
      {:ok, options} -> options
      {:error, %Error{rule: "C-OPT-2"} = error} -> raise %{error | rule: rule}
      {:error, error} -> raise error
    end
  end

  # The UF is one of the 27 codes (C-NORM-9). RG names its rule for the UF (rg.R1).
  defp state(function, value) do
    case Uf.of(function, value) do
      {:ok, uf} -> {:ok, uf}
      {:error, error} -> {:error, %{error | rule: "rg.R1"}}
    end
  end

  defp unsupported(function, rule) do
    Error.new(:unsupported, function, "#{function}: only SP, RJ and MG have a check digit", rule)
  end

  defp canonical(function, value, uf) do
    {pattern, rule} = shape(uf)

    with {:ok, s} <- Normalise.canonical(function, value, @separators, pattern, rule) do
      {:ok, canonical_form(uf, s)}
    end
  end

  defp shape("SP"), do: {~r/\A[0-9]{8}[0-9X]\z/, "rg.R2"}
  defp shape("RJ"), do: {~r/\A[0-9]{8}\z/, "rg.R4"}
  defp shape("MG"), do: {~r/\AM?[0-9]{8}\z/, "rg.R6"}
  defp shape(_other), do: {~r/\A[A-Z0-9]+\z/, "rg.R8"}

  defp canonical_form("MG", s), do: "M" <> String.trim_leading(s, "M")
  defp canonical_form(_uf, s), do: s

  defp display("SP", s), do: Digits.mask("dd.ddd.ddd-d", s)
  defp display("RJ", s), do: Digits.mask("d.ddd.ddd-d", s)
  defp display(_uf, s), do: s

  defp check?("SP", s), do: binary_part(s, 8, 1) == sp_check(binary_part(s, 0, 8))
  defp check?("RJ", s), do: rj_check?(s)
  defp check?("MG", s), do: rj_check?(binary_part(s, 1, 8))

  defp rj_check?(s), do: Digits.value_at(s, 7) == rj_digit(binary_part(s, 0, 7))

  # The SP check character: 11 minus (the weighted sum mod 11), where 11 gives 0 and 10 gives X
  # (rg.R3).
  defp sp_check(eight) do
    case rem(11 - rem(Digits.weighted_sum(eight, @sp_weights), 11), 11) do
      10 -> "X"
      digit -> Integer.to_string(digit)
    end
  end

  # The RJ check digit (rg.R5). A product of 10 or more counts as the sum of its two digits.
  defp rj_digit(seven) do
    sum =
      seven
      |> String.to_charlist()
      |> Enum.zip(@rj_weights)
      |> Enum.map(fn {c, w} -> product_digits((c - 48) * w) end)
      |> Enum.sum()

    rem(10 - rem(sum, 10), 10)
  end

  defp product_digits(p), do: div(p, 10) + rem(p, 10)

  defp raw("SP") do
    eight = Digits.random(8, Digits.digits())
    eight <> sp_check(eight)
  end

  defp raw("RJ") do
    seven = Digits.random(7, Digits.digits())

    check =
      seven
      |> rj_digit()
      |> Integer.to_string()

    seven <> check
  end

  defp raw("MG"), do: "M" <> raw("RJ")
end
