# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Tlv do
  @moduledoc false
  # EMV fields of a Pix payload: ID, two-digit length, value (pixCode.R3), and the CRC-16 of it (R9).

  @doc "The fields of a payload in order, as {id, value}; nil on a bad layout or a repeated ID (R4)."
  @spec fields_of(String.t()) :: [{String.t(), String.t()}] | nil
  def fields_of(text), do: fields_of(text, [])

  defp fields_of("", acc), do: Enum.reverse(acc)

  defp fields_of(text, acc) do
    with <<id::binary-size(2), len::binary-size(2), rest::binary>> <- text,
         true <- Regex.match?(~r/\A[0-9]{4}\z/, id <> len),
         n = String.to_integer(len),
         true <- n <= byte_size(rest),
         false <- Enum.any?(acc, fn {known, _value} -> known == id end),
         <<value::binary-size(n), tail::binary>> <- rest do
      fields_of(tail, [{id, value} | acc])
    else
      _other -> nil
    end
  end

  @doc "The value of field `id`, or nil."
  @spec field([{String.t(), String.t()}], String.t()) :: String.t() | nil
  def field(fields, id) do
    Enum.find_value(fields, fn {known, value} -> if known == id, do: value end)
  end

  @doc "One field: ID, two-digit length, value (R3)."
  @spec tlv(String.t(), String.t()) :: String.t()
  def tlv(id, value) do
    len =
      value
      |> byte_size()
      |> Integer.to_string()
      |> String.pad_leading(2, "0")

    id <> len <> value
  end

  @doc "CRC-16/CCITT-FALSE of ASCII text, as four upper-case hex digits (R9)."
  @spec crc16(String.t()) :: String.t()
  def crc16(text) do
    text
    |> :binary.bin_to_list()
    |> Enum.reduce(0xFFFF, &crc_byte/2)
    |> Integer.to_string(16)
    |> String.pad_leading(4, "0")
  end

  defp crc_byte(byte, crc) do
    Enum.reduce(1..8, Bitwise.bxor(crc, Bitwise.bsl(byte, 8)), fn _bit, acc -> crc_bit(acc) end)
  end

  defp crc_bit(crc) do
    shifted =
      crc
      |> Bitwise.bsl(1)
      |> Bitwise.band(0xFFFF)

    if Bitwise.band(crc, 0x8000) != 0, do: Bitwise.bxor(shifted, 0x1021), else: shifted
  end
end
