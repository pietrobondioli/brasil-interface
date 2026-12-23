# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Phone do
  @moduledoc """
  Brazilian phone number under the Anatel numbering plan (phone.R1 to phone.R10, phone.R12).

  A fixed number has 10 digits (DDD and 8 digits, starting 2 to 6) and a mobile one 11 digits
  (DDD and 9 digits, starting 7 to 9). `+` is never a separator: only the leading `+55` is removed
  by `remove_international_dialing_code/1` (phone.R9).
  """

  alias BrasilInterface.Data
  alias BrasilInterface.Digits
  alias BrasilInterface.Error
  alias BrasilInterface.Normalise
  alias BrasilInterface.Options

  @separators "() -"
  @shape ~r/\A[0-9]{10,11}\z/

  @typedoc "An option of generate: `formatted: true` returns the masked form."
  @type generate_option :: {:formatted, boolean()}

  @doc "Whether `value` is a valid phone number (phone.R1 to phone.R6, phone.R8). A bad value is `false`."
  @spec valid?(String.t()) :: boolean()
  def valid?(value), do: match?({:ok, _s}, digits(value))

  @doc "Whether `value` is a valid fixed number: `valid?/1` with 10 digits (phone.R13)."
  @spec valid_landline?(String.t()) :: boolean()
  def valid_landline?(value), do: match?({:ok, <<_ten::binary-size(10)>>}, digits(value))

  @doc "Whether `value` is a valid mobile number: `valid?/1` with 11 digits (phone.R14)."
  @spec valid_mobile?(String.t()) :: boolean()
  def valid_mobile?(value), do: match?({:ok, <<_eleven::binary-size(11)>>}, digits(value))

  @doc """
  Whether `value` is a CNG service number: 10 digits after trim and separators, in series 300, 303, 500, 800 or 900
  (phone.R15). No DDD check, and a 3-digit utility code is not one (phone.R16).
  """
  @spec valid_service?(String.t()) :: boolean()
  def valid_service?(value) do
    match?(
      {:ok, <<series::binary-size(3), _seven::binary-size(7)>>}
      when series in ~w(300 303 500 800 900),
      canonical("phone.isValidService", value)
    )
  end

  @doc """
  Return the display mask `DD NNNN-NNNN` (fixed) or `DD NNNNN-NNNN` (mobile). Checks the subscriber, not the DDD.
  """
  @spec format(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def format(value) do
    with {:ok, s} <- canonical("phone.format", value),
         :ok <- subscriber(s, "phone.format"),
         do: {:ok, mask(s)}
  end

  @doc """
  The canonical form (digits only, DDD and subscriber) of a value that passes the shape and subscriber checks of
  `format/1`, without the DDD check (phone.R11).
  """
  @spec parse(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def parse(value) do
    with {:ok, s} <- canonical("phone.parse", value),
         :ok <- subscriber(s, "phone.parse"),
         do: {:ok, s}
  end

  @doc "Like `format/1`, raising on error."
  @spec format!(String.t()) :: String.t()
  def format!(value) do
    value
    |> format()
    |> Error.unwrap!()
  end

  @doc """
  Remove a leading `+55` and the blanks after it (phone.R9). Any other value comes back trimmed and
  unchanged. An empty value, or nothing left after `+55`, is an error.
  """
  @spec remove_international_dialing_code(String.t()) :: {:ok, String.t()} | {:error, Error.t()}
  def remove_international_dialing_code(value) do
    case Normalise.bounded(value) do
      text when text in [nil, ""] -> {:error, dialing_error("value is empty")}
      "+55" <> rest -> without_dialing_code(rest)
      text -> {:ok, text}
    end
  end

  @doc "Like `remove_international_dialing_code/1`, raising on error."
  @spec remove_international_dialing_code!(String.t()) :: String.t()
  def remove_international_dialing_code!(value) do
    value
    |> remove_international_dialing_code()
    |> Error.unwrap!()
  end

  @doc "Return a random valid mobile number, masked with `formatted: true`. Test data only."
  @spec generate([generate_option()]) :: String.t()
  def generate(opts \\ []) do
    %{formatted: formatted} = Options.take!("phone.generate", opts, formatted: {:boolean, false})

    ddd =
      Data.phone_area_codes()
      |> Map.keys()
      |> Enum.random()

    s = ddd <> "9" <> Digits.random(8, Digits.digits())
    if formatted, do: mask(s), else: s
  end

  # The canonical form of a valid number: a DDD from the table and a subscriber of the right shape.
  defp digits(value) do
    with {:ok, s} <- canonical("phone.isValid", value),
         true <- Map.has_key?(Data.phone_area_codes(), ddd(s)) and subscriber_ok?(s) do
      {:ok, s}
    end
  end

  # The canonical form (C-NORM-6). A `+` is never a separator, so a value with one fails here, and
  # its rule is phone.R2 (phone.R1 for any other shape error).
  defp canonical(function, value) do
    case Normalise.canonical(function, value, @separators, @shape, "phone.R1") do
      {:ok, s} ->
        {:ok, s}

      {:error, error} ->
        rule =
          if String.contains?(Normalise.bounded(value) || "", "+"),
            do: "phone.R2",
            else: "phone.R1"

        {:error, %{error | rule: rule}}
    end
  end

  defp without_dialing_code(rest) do
    case Normalise.trim(rest) do
      "" -> {:error, dialing_error("nothing after +55")}
      trimmed -> {:ok, trimmed}
    end
  end

  defp dialing_error(message),
    do:
      Error.new(
        :invalid_input,
        "phone.removeInternationalDialingCode",
        "phone.removeInternationalDialingCode: #{message}",
        "phone.R9"
      )

  defp subscriber(s, function) do
    if subscriber_ok?(s) do
      :ok
    else
      rule = if byte_size(s) == 11, do: "phone.R4", else: "phone.R5"

      {:error,
       Error.new(:invalid_input, function, "#{function}: subscriber shape is wrong", rule)}
    end
  end

  # phone.R4: a 9-digit subscriber starts with 7, 8 or 9. phone.R5: an 8-digit one starts with 2 to 6.
  defp subscriber_ok?(<<_ddd::binary-size(2), first, _rest::binary>> = s) do
    if byte_size(s) == 11, do: first in ?7..?9, else: first in ?2..?6
  end

  defp ddd(<<ddd::binary-size(2), _rest::binary>>), do: ddd

  defp mask(s) do
    pattern = if byte_size(s) == 10, do: "dd dddd-dddd", else: "dd ddddd-dddd"
    Digits.mask(pattern, s)
  end
end
