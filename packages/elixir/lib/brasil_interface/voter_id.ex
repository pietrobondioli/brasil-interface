# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.VoterId do
  @moduledoc """
  Voter ID (titulo de eleitor): 12 digits, UF code at positions 9-10, two check digits
  (voterId.R1 to R14).

  `mode: :strict` removes the remainder-0 case for UF 01 (SP) and 02 (MG) (DEC-65).
  """

  alias BrasilInterface.Data
  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise
  alias BrasilInterface.Options

  defmodule Info do
    @moduledoc "UF of issue of a valid voter ID (voterId.R10)."
    @enforce_keys [:uf]
    defstruct [:uf]

    @type t :: %__MODULE__{uf: String.t()}
  end

  @separators " "
  @w1 [2, 3, 4, 5, 6, 7, 8, 9]
  @w2 [7, 8, 9]

  @typedoc "An option of valid?: `mode` is `:permissive` (default) or `:strict`."
  @type option :: {:mode, :permissive | :strict}

  @doc """
  Whether `value` is a valid voter ID. `mode` is `:permissive` (default) or `:strict`.
  Raises `BrasilInterface.Error` for a bad mode.
  """
  @spec valid?(String.t(), [option()]) :: boolean()
  def valid?(value, opts \\ []) do
    %{mode: mode} =
      Options.take!("voterId.isValid", opts, mode: {[:permissive, :strict], :permissive})

    case canonical("voterId.isValid", value) do
      {:ok, s} -> uf_known?(s) and is_nil(wrong_digit(s, mode))
      {:error, _error} -> false
    end
  end

  @doc "Return the 12-digit canonical form."
  @spec parse(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value), do: canonical("voterId.parse", value)

  @doc "Like `parse/1`, raising on error."
  @spec parse!(String.t()) :: String.t()
  def parse!(value) do
    value
    |> parse()
    |> Error.unwrap!()
  end

  @doc "Return a random valid voter ID in strict mode, UF 01-28. Test data only."
  @spec generate() :: String.t()
  def generate do
    base = Digits.random(8, Digits.digits())
    uf = Enum.random(1..map_size(Data.voter_id_uf_codes()))

    uf_digits =
      uf
      |> Integer.to_string()
      |> String.pad_leading(2, "0")

    dv1 = hd(accepted(Digits.weighted_sum(base, @w1), uf, :strict))
    dv2 = hd(accepted(Digits.weighted_sum(uf_digits <> Integer.to_string(dv1), @w2), uf, :strict))
    base <> uf_digits <> Integer.to_string(dv1) <> Integer.to_string(dv2)
  end

  @doc "Return the UF of issue of a valid voter ID, in permissive mode (voterId.R10, R11)."
  @spec get_info(String.t()) :: {:ok, Info.t()} | {:error, Error.t()}
  def get_info(value) do
    with {:ok, s} <- canonical("voterId.getInfo", value),
         :ok <- known_uf("voterId.getInfo", s),
         :ok <- check_valid("voterId.getInfo", s) do
      {:ok, %Info{uf: Map.fetch!(Data.voter_id_uf_codes(), uf_code(s))}}
    end
  end

  @doc "Like `get_info/1`, raising on error."
  @spec get_info!(String.t()) :: Info.t()
  def get_info!(value) do
    value
    |> get_info()
    |> Error.unwrap!()
  end

  defp canonical(function, value),
    do:
      Normalise.canonical(function, value, @separators, ~r/\A[0-9]{12}\z/, "voterId.R1",
        symbol: "voterId.R2",
        alphabet: "voterId.R2",
        length: "voterId.R1",
        chars: "0-9"
      )

  defp uf_code(<<_base::binary-size(8), uf::binary-size(2), _rest::binary>>), do: uf

  defp uf_known?(s), do: Map.has_key?(Data.voter_id_uf_codes(), uf_code(s))

  defp known_uf(function, s) do
    if uf_known?(s),
      do: :ok,
      else:
        {:error,
         Error.new(:invalid_input, function, "#{function}: UF code outside 01-28", "voterId.R4")}
  end

  defp check_valid(function, s) do
    case wrong_digit(s, :permissive) do
      nil ->
        :ok

      rule ->
        {:error,
         Error.new(:invalid_check_digit, function, "#{function}: check digits do not match", rule)}
    end
  end

  # The rule of the first check digit wrong in `mode`: DV1 (R5), then DV2 (R6), which reads DV1 as
  # written. Nil when both are right.
  defp wrong_digit(s, mode) do
    <<base::binary-size(8), uf::binary-size(2), c1::binary-size(1), c2::binary-size(1)>> = s
    uf_n = String.to_integer(uf)

    cond do
      Digits.digit_value(c1) not in accepted(Digits.weighted_sum(base, @w1), uf_n, mode) ->
        "voterId.R5"

      Digits.digit_value(c2) not in accepted(Digits.weighted_sum(uf <> c1, @w2), uf_n, mode) ->
        "voterId.R6"

      true ->
        nil
    end
  end

  # Remainder 10 gives digit 0; remainder 0 gives 0 or 1 in UF 01 and 02
  # (permissive), or 1 only (strict).
  defp accepted(total, uf, mode) do
    case rem(total, 11) do
      10 -> [0]
      0 when uf in [1, 2] -> if mode == :strict, do: [1], else: [0, 1]
      r -> [r]
    end
  end
end
