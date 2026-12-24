# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Boleto do
  @moduledoc """
  Boleto bancario and arrecadacao (boleto.R1 to R22): a 44-digit barcode, or a 47- or 48-digit
  payment line that stands for one.

  `valid?/1` checks the check digits. `parse/1` gives the barcode. `get_info/2` needs a valid
  value (C-SIG-6); its due date is read in a 9000-day window around `as_of` (boleto.R19).
  """

  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.IsoDate
  alias BrasilInterface.Normalise
  alias BrasilInterface.Options

  defmodule Info do
    @moduledoc "The fields of a boleto (boleto.getInfo). Some fields only apply to one kind."
    @enforce_keys [:type, :free_field]
    defstruct [
      :type,
      :bank_code,
      :currency,
      :due_date,
      :amount,
      :free_field,
      :segment,
      :value_type,
      :reference,
      :company_id
    ]

    @type t :: %__MODULE__{
            type: String.t(),
            bank_code: String.t() | nil,
            currency: String.t() | nil,
            due_date: String.t() | nil,
            amount: String.t() | nil,
            free_field: String.t(),
            segment: String.t() | nil,
            value_type: String.t() | nil,
            reference: String.t() | nil,
            company_id: String.t() | nil
          }
  end

  @separators ".- "
  @shape ~r/\A[0-9]{44}(?:[0-9]{3,4})?\z/
  @steps symbol: "boleto.R2", alphabet: "boleto.R2", length: "boleto.R1", chars: "0-9"
  @barcode_length 44
  @bank_line 47
  @slip_line 48
  @bank_fields [{0, 10}, {10, 21}, {21, 32}]
  @slip_blocks [0, 12, 24, 36]
  # The four blocks of 11 digits of an arrecadacao barcode (R24).
  @slip_barcode_blocks [0, 11, 22, 33]
  # The first digit of a bancario barcode, never 8 or 9 (R26, DEC-301).
  @bank_first "01234567"
  # The first digit of the factor in generate: 1 to 9 (R20, DEC-301).
  @factor_first "123456789"
  # Factor 0 (R13) is 1997-10-07, and the factors start again on 2025-02-22 (R19).
  @base IsoDate.day_in(1997, 10, 7)
  @restart IsoDate.day_in(2025, 2, 22)
  @cycle 9000

  @typedoc "An option of get_info: `as_of` is the ISO date the due-date window is centred on."
  @type option :: {:as_of, String.t() | nil}
  @typedoc "An option of generate: `formatted` returns the masked line."
  @type generate_option :: {:formatted, boolean()}

  @doc "Whether `value` is a boleto or payment line whose check digits match (boleto.R4 to R12)."
  @spec valid?(String.t()) :: boolean()
  def valid?(value) do
    case canonical("boleto.isValid", value) do
      {:ok, s} -> is_nil(kind_rule(s)) and is_nil(wrong_digit_rule(s))
      {:error, _error} -> false
    end
  end

  @doc "The 44-digit barcode of a value (boleto.R15). No check digit is checked."
  @spec parse(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value), do: barcode("boleto.parse", value)

  @doc "Like `parse/1`, raising on error."
  @spec parse!(String.t()) :: String.t()
  def parse!(value) do
    value
    |> parse()
    |> Error.unwrap!()
  end

  @doc "The masked digitable line of a 44-digit barcode (boleto.R24, R25). Checks the shape only, not the check digits."
  @spec format(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def format(value) do
    with {:ok, s} <- barcode("boleto.format", value),
         :ok <- arrecadacao_identifier(s) do
      {:ok, ld_of(s)}
    end
  end

  @doc "A random bancario barcode of 44 digits, or its masked line with `formatted: true`. Test data only (R4, R26)."
  @spec generate([generate_option()]) :: String.t()
  def generate(opts \\ []) do
    %{formatted: formatted} = Options.take!("boleto.generate", opts, formatted: {:boolean, false})

    body =
      Digits.random(1, @bank_first) <>
        Digits.random(2, Digits.digits()) <>
        "9" <>
        Digits.random(1, @factor_first) <>
        Digits.random(38, Digits.digits())

    dac = to_string(bank_dac(body))
    barcode = binary_part(body, 0, 4) <> dac <> binary_part(body, 4, 39)

    if formatted, do: ld_of(barcode), else: barcode
  end

  @doc "The fields of a valid boleto. `as_of` is an ISO date that centres the due-date window."
  @spec get_info(String.t(), [option()]) :: {:ok, Info.t()} | {:error, Error.t()}
  def get_info(value, opts \\ []) do
    with {:ok, %{as_of: as_of}} <- Options.take("boleto.getInfo", opts, as_of: {:any, nil}),
         {:ok, from} <- window_start(as_of),
         {:ok, s} <- canonical("boleto.getInfo", value),
         :ok <- kind(s),
         :ok <- check_digits(s) do
      info(barcode_of(s), from)
    end
  end

  @doc "Like `get_info/2`, raising on error."
  @spec get_info!(String.t(), [option()]) :: Info.t()
  def get_info!(value, opts \\ []) do
    value
    |> get_info(opts)
    |> Error.unwrap!()
  end

  defp canonical(function, value),
    do: Normalise.canonical(function, value, @separators, @shape, "boleto.R1", @steps)

  # The 44-digit barcode of a value. A payment line (47 or 48 digits) is R15.
  defp barcode(function, value) do
    with {:ok, s} <- canonical(function, value) do
      if byte_size(s) == @barcode_length,
        do: {:ok, s},
        else:
          {:error,
           Error.new(
             :invalid_input,
             function,
             "#{function}: value is a payment line, not a barcode",
             "boleto.R15"
           )}
    end
  end

  # The rule of a length or an identifier that does not fit its kind (R3, R8), or nil.
  defp kind_rule(s) do
    slip = String.starts_with?(s, "8")

    cond do
      byte_size(s) == if(slip, do: @bank_line, else: @slip_line) -> "boleto.R3"
      slip and String.at(s, 2) not in ~w(6 7 8 9) -> "boleto.R8"
      true -> nil
    end
  end

  defp kind(s) do
    case kind_rule(s) do
      nil -> :ok
      rule -> fail(:invalid_input, rule, "value is not a barcode or a payment line")
    end
  end

  defp check_digits(s) do
    case wrong_digit_rule(s) do
      nil -> :ok
      rule -> fail(:invalid_check_digit, rule, "check digits do not match")
    end
  end

  # The rule of the first check digit that is wrong, or nil. A bancario has its DAC (R4), then the
  # three fields of a bank line (R5). An arrecadacao has its general digit (R9), then its blocks (R10).
  defp wrong_digit_rule(s) do
    barcode = barcode_of(s)

    if String.starts_with?(s, "8"),
      do: slip_wrong_digit(s, barcode),
      else: bank_wrong_digit(s, barcode)
  end

  defp bank_wrong_digit(s, barcode) do
    fields = if byte_size(s) == @bank_line, do: Enum.map(@bank_fields, &slice(s, &1)), else: []

    cond do
      bank_dac(without_digit(barcode, 4)) != Digits.value_at(barcode, 4) -> "boleto.R4"
      parts_ok?(fields, &mod10/1) -> nil
      true -> "boleto.R5"
    end
  end

  defp slip_wrong_digit(s, barcode) do
    blocks =
      if byte_size(s) == @slip_line,
        do: Enum.map(@slip_blocks, &slice(s, {&1, &1 + 12})),
        else: []

    check = block_check(s)

    expected =
      barcode
      |> without_digit(3)
      |> check.()

    cond do
      expected != Digits.value_at(barcode, 3) -> "boleto.R9"
      parts_ok?(blocks, check) -> nil
      true -> "boleto.R10"
    end
  end

  # The 44 digits of the barcode behind a line, or the barcode itself (R6, R10).
  defp barcode_of(s) when byte_size(s) == @slip_line,
    do: Enum.map_join(@slip_blocks, &slice(s, {&1, &1 + 11}))

  defp barcode_of(s) when byte_size(s) == @bank_line do
    slice(s, {0, 4}) <>
      slice(s, {32, 47}) <> slice(s, {4, 9}) <> slice(s, {10, 20}) <> slice(s, {21, 31})
  end

  defp barcode_of(s), do: s

  # The 43 digits left when the one at `at` is taken out.
  defp without_digit(barcode, at) do
    binary_part(barcode, 0, at) <> binary_part(barcode, at + 1, 43 - at)
  end

  defp slice(s, {from, to}), do: String.slice(s, from, to - from)

  # Mod-10 digit, weights 2 and 1 from the right, products above 9 summed by their digits (R5, R9).
  defp mod10(s) do
    sum =
      s
      |> String.to_charlist()
      |> Enum.reverse()
      |> Enum.with_index()
      |> Enum.reduce(0, fn {c, i}, acc -> acc + mod10_term(c - 48, i) end)

    rem(10 - rem(sum, 10), 10)
  end

  defp mod10_term(digit, i) do
    product = digit * if(rem(i, 2) == 0, do: 2, else: 1)
    if product > 9, do: product - 9, else: product
  end

  # The DAC of a bancario barcode, from the 43 digits around it: 1 where mod 11 gives 0 (R4).
  defp bank_dac(s), do: max(mod11_cyclic(s), 1)

  # The check of the arrecadacao blocks: mod 10 for identifiers 6 and 7, mod 11 for 8 and 9 (R8, R10).
  defp block_check(s), do: if(String.at(s, 2) in ["6", "7"], do: &mod10/1, else: &mod11_cyclic/1)

  # Identifiers of an arrecadacao barcode are 6 to 9 (R8).
  defp arrecadacao_identifier(s) do
    if String.starts_with?(s, "8") and String.at(s, 2) not in ~w(6 7 8 9),
      do:
        {:error,
         Error.new(
           :invalid_input,
           "boleto.format",
           "boleto.format: the identifier of an arrecadacao barcode is not 6 to 9",
           "boleto.R8"
         )},
      else: :ok
  end

  # The masked digitable line of a barcode: the bancario layout (R25), or four blocks of an arrecadacao (R24).
  defp ld_of(s) do
    if String.starts_with?(s, "8"), do: slip_ld(s), else: bank_ld(s)
  end

  defp slip_ld(s) do
    check = block_check(s)

    Enum.map_join(@slip_barcode_blocks, " ", fn at ->
      block = slice(s, {at, at + 11})
      dv = check.(block)
      block <> "-" <> Integer.to_string(dv)
    end)
  end

  defp bank_ld(s) do
    [a, b, c] =
      Enum.map(
        [slice(s, {0, 4}) <> slice(s, {19, 24}), slice(s, {24, 34}), slice(s, {34, 44})],
        &with_dv/1
      )

    Enum.join(
      [
        Digits.mask("ddddd.ddddd", a),
        Digits.mask("ddddd.dddddd", b),
        Digits.mask("ddddd.dddddd", c),
        String.at(s, 4),
        slice(s, {5, 19})
      ],
      " "
    )
  end

  # A field with its mod 10 check digit appended (R5, R25).
  defp with_dv(field) do
    dv = mod10(field)
    field <> Integer.to_string(dv)
  end

  defp mod11_cyclic(s) do
    s
    |> cyclic_sum()
    |> Digits.mod11()
  end

  # Weighted sum with weights 2 to 9 from the right, repeated (R4, R9).
  defp cyclic_sum(s) do
    n = byte_size(s)
    weights = for i <- 0..(n - 1), do: 2 + rem(n - 1 - i, 8)
    Digits.weighted_sum(s, weights)
  end

  # Every part ends in the digit `check` gives for the rest of it.
  defp parts_ok?(parts, check) do
    Enum.all?(parts, fn part ->
      n = byte_size(part)
      check.(binary_part(part, 0, n - 1)) == Digits.value_at(part, n - 1)
    end)
  end

  defp info(barcode, from) do
    if String.starts_with?(barcode, "8"),
      do: {:ok, slip_info(barcode)},
      else: bank_info(barcode, from)
  end

  # Fields of an arrecadacao barcode (R21, R22).
  defp slip_info(barcode) do
    segment = String.at(barcode, 1)
    value_type = String.at(barcode, 2)
    value = slice(barcode, {4, 15})
    amount? = value_type in ["6", "8"]
    company_end = if segment == "6", do: 23, else: 19

    %Info{
      type: "arrecadacao",
      amount: if(amount?, do: amount_of(value)),
      free_field: String.slice(barcode, company_end..-1//1),
      segment: segment,
      value_type: value_type,
      reference: if(amount?, do: nil, else: value),
      company_id: slice(barcode, {15, company_end})
    }
  end

  defp bank_info(barcode, from) do
    if String.slice(barcode, 0, 3) == "988",
      do: fail(:unsupported, "boleto.R17", "the fields of bank 988 are on hold"),
      else: bank_fields(barcode, from)
  end

  defp bank_fields(barcode, from) do
    factor =
      barcode
      |> slice({5, 9})
      |> String.to_integer()

    with {:ok, due_date} <- due_date(factor, from) do
      {:ok,
       %Info{
         type: "bancario",
         bank_code: slice(barcode, {0, 3}),
         currency: String.at(barcode, 3),
         due_date: due_date,
         amount: amount_of(slice(barcode, {9, 19})),
         free_field: String.slice(barcode, 19..-1//1)
       }}
    end
  end

  # Digits of centavos as an amount with two decimal places (R16, R22).
  defp amount_of(cents) do
    whole = String.slice(cents, 0, String.length(cents) - 2)
    Regex.replace(~r/\A0+(?=[0-9])/, whole, "") <> "." <> String.slice(cents, -2, 2)
  end

  # The due date of a factor (R13, R18 to R20): the one in the 9000 days that start at `from`.
  defp due_date(0, _from), do: {:ok, nil}

  defp due_date(factor, _from) when factor < 1000,
    do: fail(:invalid_input, "boleto.R20", "the due-date factor is not 0000 or 1000 to 9999")

  defp due_date(factor, from) do
    day = from + Integer.mod(factor - (from - @base), @cycle)

    if IsoDate.in_range?(day),
      do: {:ok, IsoDate.iso(day)},
      else: bad_as_of("boleto.R19", "asOf puts the due date outside years 0001 to 9999")
  end

  # The first day of the window a due date is in: around `as_of`, or the last known cycle (R19).
  defp window_start(nil), do: {:ok, @restart}

  defp window_start(as_of) do
    case IsoDate.parse_day(as_of) do
      nil -> bad_as_of("C-OPT-2", "asOf is not an ISO date")
      day -> {:ok, day - div(@cycle, 2) + 1}
    end
  end

  defp fail(kind, rule, message) do
    {:error, Error.new(kind, "boleto.getInfo", "boleto.getInfo: " <> message, rule)}
  end

  defp bad_as_of(rule, message) do
    {:error, Error.bad_argument("boleto.getInfo", "asOf", rule, "boleto.getInfo: " <> message)}
  end
end
