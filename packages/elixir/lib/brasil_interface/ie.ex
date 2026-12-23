# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Ie do
  @moduledoc """
  State registration (inscricao estadual). Only SP has rules (ie.R1 to ie.R5): a commercial
  form of 12 digits, and a rural producer form, `P` and 12 digits.

  `valid?/3` checks the check digits (C-SIG-1: a bad option or UF raises, a bad value is false).
  """

  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise
  alias BrasilInterface.Options
  alias BrasilInterface.Uf

  @separators ".-/ "
  @shape ~r/\AP?[0-9]{12}\z/
  @commercial_mask "ddd.ddd.ddd.ddd"
  @rural_mask "d-dddddddd.d/ddd"
  @w1 [1, 3, 4, 5, 6, 7, 8, 10]
  @w2 [3, 2, 10, 9, 8, 7, 6, 5, 4, 3, 2]

  @typedoc "An option of valid?: `mode` is `:permissive` (default) or `:strict`."
  @type option :: {:mode, :permissive | :strict}

  @typedoc "An option of generate: `uf` (absent draws a supported UF) and `formatted: true` for the masked form."
  @type generate_option :: {:uf, String.t()} | {:formatted, boolean()}

  @doc """
  Whether `value` is a valid SP registration (ie.R3 to ie.R5). `mode` is checked but changes
  nothing: both SP forms are current (ie.R8). A bad option or a UF without rules raises.
  """
  @spec valid?(String.t(), String.t(), [option()]) :: boolean()
  def valid?(value, uf, opts \\ []) do
    %{mode: _mode} =
      Options.take!("ie.isValid", opts, mode: {[:permissive, :strict], :permissive})

    _uf =
      "ie.isValid"
      |> supported(uf)
      |> Error.unwrap!()

    case Normalise.canonical("ie.isValid", value, @separators, @shape, "ie.R2") do
      {:ok, s} -> check_digits?(s)
      {:error, _error} -> false
    end
  end

  @doc "Return the display mask of the commercial or rural form."
  @spec format(String.t(), String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def format(value, uf) do
    with {:ok, _uf} <- supported("ie.format", uf),
         {:ok, s} <- Normalise.canonical("ie.format", value, @separators, @shape, "ie.R2") do
      mask = if byte_size(s) == 12, do: @commercial_mask, else: @rural_mask
      {:ok, Digits.mask(mask, s)}
    end
  end

  @doc "Like `format/2`, raising on error."
  @spec format!(String.t(), String.t()) :: String.t()
  def format!(value, uf) do
    value
    |> format(uf)
    |> Error.unwrap!()
  end

  @doc "Return the canonical form (12 digits, or P and 12 digits)."
  @spec parse(String.t(), String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value, uf) do
    with {:ok, _uf} <- supported("ie.parse", uf) do
      Normalise.canonical("ie.parse", value, @separators, @shape, "ie.R2")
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
  Return a valid SP registration, commercial form (ie.R10). Test data only. Without `uf`, draws a
  supported UF (SP today). Checks the options first, then the UF.
  """
  @spec generate([generate_option()]) :: {:ok, String.t()} | {:error, Error.t()}
  def generate(opts \\ []) do
    with {:ok, %{uf: uf, formatted: formatted}} <-
           Options.take("ie.generate", opts, uf: {:any, nil}, formatted: {:boolean, false}),
         {:ok, _uf} <- generate_uf(uf) do
      s = build()
      {:ok, if(formatted, do: Digits.mask(@commercial_mask, s), else: s)}
    end
  end

  @doc "Like `generate/1`, raising on error."
  @spec generate!([generate_option()]) :: String.t()
  def generate!(opts \\ []) do
    opts
    |> generate()
    |> Error.unwrap!()
  end

  defp generate_uf(nil), do: {:ok, "SP"}
  defp generate_uf(uf), do: supported("ie.generate", uf)

  # The UF is one whose rules are written: SP (ie.R1). Runs before the value is read (C-SIG-12).
  defp supported(function, uf) do
    case Uf.of(function, uf) do
      {:ok, "SP"} ->
        {:ok, "SP"}

      {:ok, _other} ->
        {:error, Error.new(:unsupported, function, "#{function}: only SP has rules", "ie.R1")}

      {:error, error} ->
        {:error, error}
    end
  end

  # The last digit of the sum mod 11, so remainder 10 gives 0 (ie.R3 to ie.R5).
  defp digit(chars, weights), do: rem(rem(Digits.weighted_sum(chars, weights), 11), 10)

  defp check_digits?(s) when byte_size(s) == 12 do
    digit(s, @w1) == Digits.value_at(s, 8) and digit(s, @w2) == Digits.value_at(s, 11)
  end

  defp check_digits?(s), do: digit(binary_part(s, 1, 12), @w1) == Digits.value_at(s, 9)

  # Eight random digits, DV1 at position 9, two more random digits, then DV2 at position 12 (ie.R10).
  defp build do
    head = Digits.random(8, Digits.digits())
    s = head <> digit_text(head, @w1) <> Digits.random(2, Digits.digits())
    s <> digit_text(s, @w2)
  end

  defp digit_text(chars, weights) do
    chars
    |> digit(weights)
    |> Integer.to_string()
  end
end
