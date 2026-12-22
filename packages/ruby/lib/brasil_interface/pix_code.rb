# frozen_string_literal: true

module BrasilInterface
  # Pix code: the copy-and-paste payload of a static Pix charge (pixCode.R1 to R35).
  module PixCode
    # The fields `build` takes (C-NAME-7). Absent and null optional fields are nil.
    class PixCodeInput < Data.define(:pix_key, :merchant_name, :merchant_city, :amount, :txid, :description)
      def initialize(pix_key:, merchant_name:, merchant_city:, amount: nil, txid: nil, description: nil)
        super
      end
    end
    # What getInfo reads from a payload.
    PixCodeInfo = Data.define(:pix_key, :url, :description, :amount, :txid, :merchant_name, :merchant_city)

    MAX_CHARS = 512 # R1, instead of the 256 of C-NORM-8
    GUI = "br.gov.bcb.pix"
    NO_TXID = "***"
    MAX_TEMPLATE = 99 # R16: a length has two digits
    CRC_LENGTH = 4
    PRINTABLE = /\A[ -~]+\z/ # R2
    FIELD = /\A[0-9]{4}/
    AMOUNT = /\A(?=.{1,13}\z)(?:0|[1-9][0-9]{0,9})(?:\.[0-9]{1,2})?\z/ # R21, R22
    # What each root field must match when it is there (R6, R8, R10, R23 to R27).
    ROOT = {
      "00" => /\A01\z/,
      "01" => /\A.{2}\z/,
      "52" => /\A[0-9]{4}\z/,
      "53" => /\A986\z/,
      "54" => AMOUNT,
      "58" => /\ABR\z/,
      "59" => /\A.{1,25}\z/,
      "60" => /\A.{1,15}\z/,
      "61" => /\A./,
      "62" => /\A.{0,29}\z/,
      "63" => /\A[0-9A-F]{4}\z/
    }.freeze
    REQUIRED = %w[00 52 53 58 59 60 62].freeze # R7; 63 is read apart, being last
    # What each field of the Pix template must match (R14, R15, R17).
    PIX = {
      "01" => /\A.{1,77}\z/,
      "02" => /\A.{1,72}\z/,
      "25" => /\A(?![A-Za-z][A-Za-z0-9+.-]*:\/\/).{1,77}\z/
    }.freeze
    # What each field of `build` must match (R20 to R22, R24, R25, R33, R34).
    INPUT = {
      pix_key: /\A[!-~]{1,77}\z/,
      merchant_name: /\A[ -~]{1,25}\z/,
      merchant_city: /\A[ -~]{1,15}\z/,
      amount: AMOUNT,
      txid: /\A(?:\*{3}|[A-Za-z0-9]{1,25})\z/,
      description: /\A[ -~]{1,72}\z/
    }.freeze
    OPTIONAL = %i[amount txid description].freeze

    module_function

    # Return whether `value` is a Pix code whose CRC matches (R30).
    def valid?(value)
      reading = read(value)
      !reading.nil? && reading[1]
    end

    # Return what the payload says, for a payload whose CRC matches (R30).
    def get_info(value)
      fn = "pixCode.getInfo"
      reading = read(value)
      raise Error.new(:invalid_input, fn, "pixCode.R3", "#{fn}: value is not a Pix code") if reading.nil?
      raise Error.new(:invalid_check_digit, fn, "pixCode.R30", "#{fn}: the CRC does not match") unless reading[1]

      reading[0]
    end

    # Return a static Pix code built from the fields (R31, R32). Nothing is trimmed, cut or changed (R34).
    def build(fields)
      check_fields(fields)
      pix = tlv("00", GUI) + tlv("01", fields.pix_key) + (fields.description.nil? ? "" : tlv("02", fields.description))
      raise bad_field("description") if pix.length > MAX_TEMPLATE

      body = [
        tlv("00", "01"),
        tlv("26", pix),
        tlv("52", "0000"),
        tlv("53", "986"),
        fields.amount.nil? ? "" : tlv("54", fields.amount),
        tlv("58", "BR"),
        tlv("59", fields.merchant_name),
        tlv("60", fields.merchant_city),
        tlv("62", tlv("05", fields.txid || NO_TXID)),
        "6304"
      ].join
      body + crc16(body)
    end

    # The payload's info and whether its CRC matches, or nil when a shape rule fails (R1 to R29, R35).
    def read(value)
      text = Normalise.trim(value)
      return nil if text.nil? || text.length > MAX_CHARS || !PRINTABLE.match?(text)

      root = fields_of(text)
      return nil if root.nil? || root.keys.last != "63" || REQUIRED.any? { |id| !root.key?(id) } || !fields_match?(root, ROOT)

      txid = fields_of(root["62"])&.[]("05")
      pix = pix_template(root)
      return nil if txid.nil? || txid.empty? || pix.nil? || !(pix.key?("01") || pix.key?("25")) || !fields_match?(pix, PIX)

      info = PixCodeInfo.new(pix_key: pix["01"], url: pix["25"], description: pix["02"], amount: root["54"],
        txid:, merchant_name: root["59"], merchant_city: root["60"])
      [info, crc16(text[0...-CRC_LENGTH].to_s) == text[-CRC_LENGTH..]]
    end

    # The fields of a payload or template by ID, in order; nil on a bad layout or a repeated ID (R3).
    def fields_of(text)
      fields = {} #: Hash[String, String]
      at = 0
      while at < text.length
        start = at + 4
        head = text[at, 4].to_s
        id = head[0, 2].to_s
        at = start + head[2..].to_i
        return nil if !FIELD.match?(head) || at > text.length || fields.key?(id)

        fields[id] = text[start, at - start].to_s
      end
      fields
    end

    # Every field the rules name matches its rule, when it is there.
    def fields_match?(fields, rules)
      rules.all? { |id, rule| !fields.key?(id) || rule.match?(fields[id]) }
    end

    # The one Pix template among fields 26 to 51 (R11, R12), or nil. Every one of them needs a GUI.
    def pix_template(root)
      templates = root.select { |id, _| id.between?("26", "51") }.map { |_, v| fields_of(v) }
      return nil if templates.any? { |t| t.nil? || !t.key?("00") }

      pix = templates.compact.select { |t| t.fetch("00").downcase == GUI }
      pix.first if pix.size == 1
    end

    # Check each field of `build` against its rule, and that there is no other field (R34).
    def check_fields(fields)
      raise bad_field("fields") unless fields.is_a?(PixCodeInput)

      INPUT.each do |name, rule|
        value = fields.public_send(name)
        absent = value.nil? && OPTIONAL.include?(name)
        text = Normalise.text(value)
        valid = absent || (text && rule.match?(text))
        raise bad_field(Wire.camel(name)) unless valid
      end
    end

    def bad_field(field)
      Error.bad_argument("pixCode.build", field, "pixCode.R34", "bad #{field}")
    end

    # One field: ID, two-digit length, value (R3).
    def tlv(id, value)
      "#{id}#{value.length.to_s.rjust(2, "0")}#{value}"
    end

    # CRC-16/CCITT-FALSE of ASCII text, as four upper-case hex digits (R9).
    def crc16(text)
      crc = 0xFFFF
      text.each_byte do |byte|
        crc ^= byte << 8
        8.times { crc = (crc << 1) ^ ((crc >= 0x8000) ? 0x11021 : 0) }
      end
      format("%04X", crc)
    end

    private_class_method :read, :fields_of, :fields_match?, :pix_template, :check_fields, :bad_field, :tlv, :crc16
    private_constant :MAX_CHARS, :GUI, :NO_TXID, :MAX_TEMPLATE, :CRC_LENGTH, :PRINTABLE, :FIELD, :AMOUNT, :ROOT, :REQUIRED, :PIX, :INPUT, :OPTIONAL
  end
end
