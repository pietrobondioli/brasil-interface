# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.PixCode do
  @moduledoc """
  Static Pix payload (EMV QR, pixCode.R1 to R35): read it, check its CRC, or build one.

  The text is ASCII only. `valid?/1` is the CRC check. `get_info/1` needs a payload that reads
  and whose CRC matches (C-SIG-6). Rules are functions, not attributes, because a compiled regex
  cannot be stored in a module attribute on OTP 28.
  """

  alias BrasilInterface.Error
  alias BrasilInterface.Normalise
  alias BrasilInterface.Tlv

  defmodule Input do
    @moduledoc "The fields of a static Pix code (pixCode.build)."
    @enforce_keys [:pix_key, :merchant_name, :merchant_city]
    defstruct [:pix_key, :merchant_name, :merchant_city, :amount, :txid, :description]

    @type t :: %__MODULE__{
            pix_key: String.t() | nil,
            merchant_name: String.t() | nil,
            merchant_city: String.t() | nil,
            amount: String.t() | nil,
            txid: String.t() | nil,
            description: String.t() | nil
          }
  end

  defmodule Info do
    @moduledoc "What a static Pix code says (pixCode.getInfo)."
    @enforce_keys [:txid, :merchant_name, :merchant_city]
    defstruct [:pix_key, :url, :description, :amount, :txid, :merchant_name, :merchant_city]

    @type t :: %__MODULE__{
            pix_key: String.t() | nil,
            url: String.t() | nil,
            description: String.t() | nil,
            amount: String.t() | nil,
            txid: String.t(),
            merchant_name: String.t(),
            merchant_city: String.t()
          }
  end

  @max_chars 512
  @max_additional 29
  @max_template 99
  @gui "br.gov.bcb.pix"
  @no_txid "***"
  @required ["00", "52", "53", "58", "59", "60", "62", "63"]
  @optional [:amount, :txid, :description]
  @printed [:merchant_name, :merchant_city, :description]

  @doc "Whether `value` is a Pix code whose CRC matches (pixCode.R1 to R35). A bad value gives false."
  @spec valid?(String.t()) :: boolean()
  def valid?(value) do
    case read(value) do
      {:ok, text, _info} -> crc_ok?(text)
      {:error, _rule} -> false
    end
  end

  @doc "The fields of a Pix code: it must read, and its CRC must match (pixCode.R1 to R9)."
  @spec get_info(String.t()) :: {:ok, Info.t()} | {:error, Error.t()}
  def get_info(value) do
    case read(value) do
      {:error, rule} ->
        fail(:invalid_input, "pixCode.getInfo", rule, "value is not a Pix code")

      {:ok, text, info} ->
        if crc_ok?(text),
          do: {:ok, info},
          else:
            fail(:invalid_check_digit, "pixCode.getInfo", "pixCode.R9", "the CRC does not match")
    end
  end

  @doc "Like `get_info/1`, raising on error."
  @spec get_info!(String.t()) :: Info.t()
  def get_info!(value) do
    value
    |> get_info()
    |> Error.unwrap!()
  end

  @doc "A static code from its fields. Nothing is trimmed, cut or changed (pixCode.R2, R15 to R16, R20 to R22, R24, R25, R33, R34)."
  @spec build(term()) :: {:ok, String.t()} | {:error, Error.t()}
  def build(%Input{} = fields) do
    with :ok <- check_fields(fields) do
      pix =
        Tlv.tlv("00", @gui) <>
          Tlv.tlv("01", fields.pix_key) <> optional_tlv("02", fields.description)

      if byte_size(pix) > @max_template,
        do: {:error, bad_field("description", "pixCode.R16")},
        else: {:ok, body(fields, pix)}
    end
  end

  def build(_other), do: {:error, bad_field("fields")}

  @doc "Like `build/1`, raising on error."
  @spec build!(Input.t()) :: String.t()
  def build!(fields) do
    fields
    |> build()
    |> Error.unwrap!()
  end

  defp fail(kind, function, rule, message) do
    {:error, Error.new(kind, function, "#{function}: #{message}", rule)}
  end

  defp body(fields, pix) do
    text =
      Enum.join([
        Tlv.tlv("00", "01"),
        Tlv.tlv("26", pix),
        Tlv.tlv("52", "0000"),
        Tlv.tlv("53", "986"),
        optional_tlv("54", fields.amount),
        Tlv.tlv("58", "BR"),
        Tlv.tlv("59", fields.merchant_name),
        Tlv.tlv("60", fields.merchant_city),
        Tlv.tlv("62", Tlv.tlv("05", fields.txid || @no_txid)),
        "6304"
      ])

    text <> Tlv.crc16(text)
  end

  # The rule a payload breaks, or what it says, with its trimmed text (pixCode.R1 to R35).
  defp read(value) do
    with {:ok, text} <- text_of(value),
         {:ok, root, nested} <- layout(text),
         {:ok, root_map, sub, pix} <- check(root, nested) do
      {:ok, text, info(root_map, sub, pix)}
    end
  end

  # Text that is not a string, or is over 512 code points, is R1. A character outside printable
  # ASCII is R2.
  defp text_of(value) do
    text = if is_binary(value), do: Normalise.trim(value)

    cond do
      not is_binary(text) or not String.valid?(text) or
          length(String.to_charlist(text)) > @max_chars ->
        {:error, "pixCode.R1"}

      not Regex.match?(~r/\A[ -~]*\z/, text) ->
        {:error, "pixCode.R2"}

      true ->
        {:ok, text}
    end
  end

  # The root fields, and the templates 26 to 51 and 62 by ID. A bad layout is R3 for the root and
  # R4 for a template.
  defp layout(text) do
    case Tlv.fields_of(text) do
      nil -> {:error, "pixCode.R3"}
      root -> templates(root)
    end
  end

  defp templates(root) do
    parsed = for {id, value} <- root, template_id?(id), do: {id, Tlv.fields_of(value)}

    if Enum.any?(parsed, fn {_id, fields} -> fields == nil end),
      do: {:error, "pixCode.R4"},
      else: {:ok, root, Map.new(parsed)}
  end

  defp template_id?(id), do: id == "62" or (id >= "26" and id <= "51")

  # The first rule the root, the Pix template, the root values or a repeated ID in a template breaks.
  defp check(root, nested) do
    root_map = Map.new(root)

    sub =
      nested
      |> Map.get("62", [])
      |> Map.new()

    templates =
      nested
      |> Map.delete("62")
      |> Map.values()
      |> Enum.map(&Map.new/1)

    pix = Enum.filter(templates, &(String.downcase(Map.get(&1, "00", "")) == @gui))

    rule =
      root_rule(root, root_map, sub) ||
        pix_rule(templates, pix) ||
        values_rule(root_map, Map.get(sub, "05")) ||
        if(Enum.any?(nested, fn {_id, fields} -> repeated?(fields) end), do: "pixCode.R35")

    if rule, do: {:error, rule}, else: {:ok, root_map, sub, hd(pix)}
  end

  defp repeated?(fields), do: length(Enum.uniq_by(fields, &elem(&1, 0))) != length(fields)

  defp root_rule(root, root_map, sub) do
    cond do
      map_size(root_map) != length(root) ->
        "pixCode.R5"

      Map.get(root_map, "00", "01") != "01" ->
        "pixCode.R6"

      Enum.any?(@required, &(not Map.has_key?(root_map, &1))) or not Map.has_key?(sub, "05") ->
        "pixCode.R7"

      elem(List.last(root), 0) != "63" ->
        "pixCode.R8"

      true ->
        crc_rule(root_map["63"])
    end
  end

  defp crc_rule(crc) do
    cond do
      not Regex.match?(~r/\A[0-9A-Fa-f]{4}\z/, crc) -> "pixCode.R9"
      crc != String.upcase(crc) -> "pixCode.R10"
      true -> nil
    end
  end

  defp pix_rule(templates, pix) do
    cond do
      pix == [] or Enum.any?(templates, &(not Map.has_key?(&1, "00"))) -> "pixCode.R11"
      length(pix) > 1 -> "pixCode.R12"
      true -> pix_key_rule(List.first(pix))
    end
  end

  defp pix_key_rule(fields) do
    if Map.has_key?(fields, "01") or Map.has_key?(fields, "25") do
      first_mismatch(fields, pix_rules())
    else
      "pixCode.R13"
    end
  end

  # The root values: a transaction ID and field 62 of at most 29 characters (R18), the amount (R21,
  # R22), then the fields that must match (R23 to R27).
  defp values_rule(root_map, txid) do
    amount = amount_rule(root_map["54"])

    cond do
      txid in [nil, ""] or byte_size(root_map["62"]) > @max_additional -> "pixCode.R18"
      amount -> amount
      true -> first_mismatch(root_map, root_rules())
    end
  end

  defp first_mismatch(fields, rules) do
    Enum.find_value(rules, fn {id, pattern, rule} ->
      value = fields[id]
      if value && not Regex.match?(pattern, value), do: rule
    end)
  end

  # What each root field must match when it is there, in order (R23 to R27). The amount is R21, R22.
  defp root_rules do
    [
      {"52", ~r/\A[0-9]{4}\z/, "pixCode.R23"},
      {"53", ~r/\A986\z/, "pixCode.R23"},
      {"58", ~r/\ABR\z/, "pixCode.R23"},
      {"59", ~r/\A.{1,25}\z/, "pixCode.R24"},
      {"60", ~r/\A.{1,15}\z/, "pixCode.R25"},
      {"61", ~r/\A.+\z/, "pixCode.R26"},
      {"01", ~r/\A.{2}\z/, "pixCode.R27"}
    ]
  end

  # What each field of the Pix template must match (R14, R15, R17).
  defp pix_rules do
    [
      {"01", ~r/\A.{1,77}\z/, "pixCode.R14"},
      {"02", ~r/\A.{1,72}\z/, "pixCode.R15"},
      {"25", ~r/\A(?![A-Za-z][A-Za-z0-9+.\-]*:\/\/).{1,77}\z/, "pixCode.R17"}
    ]
  end

  # A money amount: no leading zero, up to two decimals, at most 13 characters. R21 is the form,
  # R22 a number written with a sign or more characters.
  defp amount_rule(nil), do: nil

  defp amount_rule(amount) do
    cond do
      Regex.match?(~r/\A(?:0|[1-9][0-9]{0,9})(?:\.[0-9]{1,2})?\z/, amount) ->
        nil

      byte_size(amount) <= 13 and Regex.match?(~r/\A[+-]?[0-9]+(?:\.[0-9]+)?\z/, amount) ->
        "pixCode.R22"

      true ->
        "pixCode.R21"
    end
  end

  defp info(root, sub, pix) do
    %Info{
      pix_key: Map.get(pix, "01"),
      url: Map.get(pix, "25"),
      description: Map.get(pix, "02"),
      amount: Map.get(root, "54"),
      txid: Map.fetch!(sub, "05"),
      merchant_name: Map.fetch!(root, "59"),
      merchant_city: Map.fetch!(root, "60")
    }
  end

  defp crc_ok?(text) do
    {body, check} = String.split_at(text, -4)
    Tlv.crc16(body) == check
  end

  # What each field of `build` must match, in the order they are checked (R2, R15, R20, R24, R25,
  # R33). The amount has no pattern: it has its own rules (R21, R22).
  defp input_rules do
    [
      {:pix_key, "pixKey", ~r/\A[!-~]{1,77}\z/, "pixCode.R33"},
      {:merchant_name, "merchantName", ~r/\A[ -~]{1,25}\z/, "pixCode.R24"},
      {:merchant_city, "merchantCity", ~r/\A[ -~]{1,15}\z/, "pixCode.R25"},
      {:amount, "amount", nil, nil},
      {:txid, "txid", ~r/\A(?:\*\*\*|[A-Za-z0-9]{1,25})\z/, "pixCode.R20"},
      {:description, "description", ~r/\A[ -~]{1,72}\z/, "pixCode.R15"}
    ]
  end

  defp check_fields(fields) do
    Enum.find_value(input_rules(), :ok, fn {name, field, pattern, rule} ->
      case field_rule(name, Map.fetch!(fields, name), pattern, rule) do
        nil -> nil
        broken -> {:error, bad_field(field, broken)}
      end
    end)
  end

  # The rule a field of `build` breaks, or nil. An optional field may be nil. A value that is not
  # text is R34.
  defp field_rule(name, value, pattern, rule) do
    cond do
      value == nil and name in @optional -> nil
      not is_binary(value) -> "pixCode.R34"
      name == :amount -> amount_rule(value)
      name in @printed and not Regex.match?(~r/\A[ -~]*\z/, value) -> "pixCode.R2"
      Regex.match?(pattern, value) -> nil
      true -> rule
    end
  end

  defp bad_field(field, rule \\ "pixCode.R34") do
    Error.bad_argument("pixCode.build", field, rule, "pixCode.build: bad #{field}")
  end

  defp optional_tlv(_id, nil), do: ""
  defp optional_tlv(id, value), do: Tlv.tlv(id, value)
end
