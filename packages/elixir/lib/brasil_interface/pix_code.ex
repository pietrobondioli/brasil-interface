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
  @gui "br.gov.bcb.pix"
  @no_txid "***"
  @max_template 99
  @required ["00", "52", "53", "58", "59", "60", "62"]

  @doc "Whether `value` is a Pix code whose CRC matches (pixCode.R1 to R30). A bad value gives false."
  @spec valid?(String.t()) :: boolean()
  def valid?(value), do: match?({_info, true}, read(value))

  @doc "The fields of a Pix code: it must read, and its CRC must match (pixCode.R30)."
  @spec get_info(String.t()) :: {:ok, Info.t()} | {:error, Error.t()}
  def get_info(value) do
    case read(value) do
      nil ->
        fail(:invalid_input, "pixCode.getInfo", "pixCode.R3", "value is not a Pix code")

      {_info, false} ->
        fail(:invalid_check_digit, "pixCode.getInfo", "pixCode.R30", "the CRC does not match")

      {info, true} ->
        {:ok, info}
    end
  end

  @doc "Like `get_info/1`, raising on error."
  @spec get_info!(String.t()) :: Info.t()
  def get_info!(value) do
    value
    |> get_info()
    |> Error.unwrap!()
  end

  @doc "A static code from its fields. Nothing is trimmed, cut or changed (pixCode.R31 to R34)."
  @spec build(term()) :: {:ok, String.t()} | {:error, Error.t()}
  def build(%Input{} = fields) do
    with :ok <- check_fields(fields) do
      pix =
        Tlv.tlv("00", @gui) <>
          Tlv.tlv("01", fields.pix_key) <> optional_tlv("02", fields.description)

      if byte_size(pix) > @max_template,
        do: {:error, bad_field("description")},
        else: {:ok, body(fields, pix)}
    end
  end

  def build(_other) do
    {:error,
     Error.bad_argument(
       "pixCode.build",
       "fields",
       "C-OPT-1",
       "pixCode.build: fields must be a PixCode.Input"
     )}
  end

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

  # Reads a payload into {info, crc_ok?}, or nil when a shape rule fails (pixCode.R1 to R29, R35).
  defp read(value) do
    with text when is_binary(text) <- readable(value),
         {root, pix, txid} <- layout(text) do
      {info(root, pix, txid), crc_ok?(text)}
    else
      _other -> nil
    end
  end

  defp readable(value) when is_binary(value) do
    text = Normalise.trim(value)
    if byte_size(text) <= @max_chars and Regex.match?(~r/\A[ -~]+\z/, text), do: text
  end

  defp readable(_value), do: nil

  # The root fields and the Pix template of a payload, with its transaction ID (pixCode.R5 to R12).
  defp layout(text) do
    with {root, pix} <- root_and_pix(text),
         txid when txid not in [nil, ""] <- txid(root) do
      {root, pix, txid}
    else
      _other -> nil
    end
  end

  defp root_and_pix(text) do
    with root when is_list(root) <- Tlv.fields_of(text),
         true <- root_ok?(root),
         pix when is_list(pix) <- pix_template(root),
         true <- pix_ok?(pix) do
      {root, pix}
    else
      _other -> nil
    end
  end

  defp root_ok?(root) do
    {id, _value} = List.last(root)

    id == "63" and Enum.all?(@required, &(Tlv.field(root, &1) != nil)) and
      fields_match?(root, root_rules())
  end

  defp pix_ok?(pix), do: pix_key_or_url?(pix) and fields_match?(pix, pix_rules())

  defp pix_key_or_url?(pix), do: Tlv.field(pix, "01") != nil or Tlv.field(pix, "25") != nil

  defp crc_ok?(text) do
    {body, check} = String.split_at(text, -4)
    Tlv.crc16(body) == check
  end

  defp txid(root) do
    sub =
      root
      |> Tlv.field("62")
      |> Tlv.fields_of()

    sub && Tlv.field(sub, "05")
  end

  # The one Pix template among fields 26 to 51 (R11, R12), or nil. Every one of them needs a GUI.
  defp pix_template(root) do
    templates = for {id, value} <- root, id >= "26" and id <= "51", do: Tlv.fields_of(value)

    if Enum.any?(templates, &(&1 == nil or Tlv.field(&1, "00") == nil)) do
      nil
    else
      case Enum.filter(templates, &(String.downcase(Tlv.field(&1, "00")) == @gui)) do
        [pix] -> pix
        _other -> nil
      end
    end
  end

  defp info(root, pix, txid) do
    %Info{
      pix_key: Tlv.field(pix, "01"),
      url: Tlv.field(pix, "25"),
      description: Tlv.field(pix, "02"),
      amount: Tlv.field(root, "54"),
      txid: txid,
      merchant_name: Tlv.field(root, "59"),
      merchant_city: Tlv.field(root, "60")
    }
  end

  # Every field the rules name matches them, when it is there.
  defp fields_match?(fields, rules) do
    Enum.all?(rules, fn {id, rule} ->
      case Tlv.field(fields, id) do
        nil -> true
        value -> Regex.match?(rule, value)
      end
    end)
  end

  # What each root field must match when it is there (R6, R8, R10, R23 to R27). `.` is a code point.
  defp root_rules do
    %{
      "00" => ~r/\A01\z/,
      "01" => ~r/\A.{2}\z/u,
      "52" => ~r/\A[0-9]{4}\z/,
      "53" => ~r/\A986\z/,
      "54" => amount_rule(),
      "58" => ~r/\ABR\z/,
      "59" => ~r/\A.{1,25}\z/u,
      "60" => ~r/\A.{1,15}\z/u,
      "61" => ~r/\A./u,
      "62" => ~r/\A.{0,29}\z/u,
      "63" => ~r/\A[0-9A-F]{4}\z/
    }
  end

  # What each field of the Pix template must match (R14, R15, R17).
  defp pix_rules do
    %{
      "01" => ~r/\A.{1,77}\z/u,
      "02" => ~r/\A.{1,72}\z/u,
      "25" => ~r/\A(?![A-Za-z][A-Za-z0-9+.\-]*:\/\/).{1,77}\z/u
    }
  end

  # What each field of `build` must match (R20 to R22, R24, R25, R33, R34), in the order they are checked.
  defp input_rules do
    [
      {:pix_key, "pixKey", ~r/\A[!-~]{1,77}\z/, false},
      {:merchant_name, "merchantName", ~r/\A[ -~]{1,25}\z/, false},
      {:merchant_city, "merchantCity", ~r/\A[ -~]{1,15}\z/, false},
      {:amount, "amount", amount_rule(), true},
      {:txid, "txid", ~r/\A(?:\*\*\*|[A-Za-z0-9]{1,25})\z/, true},
      {:description, "description", ~r/\A[ -~]{1,72}\z/, true}
    ]
  end

  # A money amount with at most 13 characters: `0`, or no leading zero, and up to two decimals (R21, R22).
  defp amount_rule, do: ~r/\A(?=.{1,13}\z)(?:0|[1-9][0-9]{0,9})(?:\.[0-9]{1,2})?\z/u

  defp check_fields(fields) do
    Enum.find_value(input_rules(), :ok, fn {name, field, rule, optional?} ->
      value = Map.get(fields, name)

      if (value == nil and optional?) or (is_binary(value) and Regex.match?(rule, value)),
        do: nil,
        else: {:error, bad_field(field)}
    end)
  end

  defp bad_field(field) do
    Error.bad_argument("pixCode.build", field, "pixCode.R34", "pixCode.build: bad #{field}")
  end

  defp optional_tlv(_id, nil), do: ""
  defp optional_tlv(id, value), do: Tlv.tlv(id, value)
end
