# frozen_string_literal: true

module BrasilInterface
  # Pix code: the copy-and-paste payload of a static Pix charge (pixCode.R1 to R35). At most 512 characters.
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
    MAX_ADDITIONAL = 29 # R18
    CRC_LENGTH = 4
    PRINTABLE = /\A[ -~]*\z/ # R2
    FIELD = /\A[0-9]{4}\z/
    CRC = /\A[0-9A-Fa-f]{4}\z/ # R9
    AMOUNT = /\A(?:0|[1-9][0-9]{0,9})(?:\.[0-9]{1,2})?\z/ # R21, R22
    AMOUNT_CHARS = /\A[+-]?[0-9]+(?:\.[0-9]+)?\z/ # R21
    AMOUNT_MAX = 13
    REQUIRED = %w[00 52 53 58 59 60 62 63].freeze # R7
    NO_FIELDS = [] #: Array[[String, String]]
    # What each root field must match when it is there, and the rule it breaks (R23 to R27).
    ROOT = [
      ["52", /\A[0-9]{4}\z/, "pixCode.R23"],
      ["53", /\A986\z/, "pixCode.R23"],
      ["58", /\ABR\z/, "pixCode.R23"],
      ["59", /\A.{1,25}\z/, "pixCode.R24"],
      ["60", /\A.{1,15}\z/, "pixCode.R25"],
      ["61", /\A.+\z/, "pixCode.R26"],
      ["01", /\A.{2}\z/, "pixCode.R27"]
    ].freeze #: Array[[String, Regexp, String]]
    # What each field of the Pix template must match, and the rule it breaks (R14, R15, R17).
    PIX = [
      ["01", /\A.{1,77}\z/, "pixCode.R14"],
      ["02", /\A.{1,72}\z/, "pixCode.R15"],
      ["25", %r{\A(?![A-Za-z][A-Za-z0-9+.-]*://).{1,77}\z}, "pixCode.R17"]
    ].freeze #: Array[[String, Regexp, String]]
    # What each text field of `build` must match, and the rule it breaks. The amount has amount_rule (R21, R22).
    INPUT = {
      pix_key: [/\A[!-~]{1,77}\z/, "pixCode.R33"],
      merchant_name: [/\A[ -~]{1,25}\z/, "pixCode.R24"],
      merchant_city: [/\A[ -~]{1,15}\z/, "pixCode.R25"],
      txid: [/\A(?:\*{3}|[A-Za-z0-9]{1,25})\z/, "pixCode.R20"],
      description: [/\A[ -~]{1,72}\z/, "pixCode.R15"]
    }.freeze #: Hash[Symbol, [Regexp, String]]
    FIELDS = %i[pix_key merchant_name merchant_city amount txid description].freeze
    PRINTED = %i[merchant_name merchant_city description].freeze # R2 comes before their rule
    OPTIONAL = %i[amount txid description].freeze

    module_function

    # Return whether `value` is a Pix code whose CRC matches (pixCode.R1 to R30).
    def valid?(value)
      read(value).is_a?(PixCodeInfo) && crc_ok?(value)
    end

    # Return what a valid Pix code says. Raises invalid_input for a bad shape (R1 to R29, R35), and
    # invalid_check_digit (R9) for a wrong CRC.
    def get_info(value)
      fn = "pixCode.getInfo"
      reading = read(value)
      raise Error.new(:invalid_input, fn, reading, "#{fn}: value is not a Pix code") if reading.is_a?(String)
      raise Error.new(:invalid_check_digit, fn, "pixCode.R9", "#{fn}: the CRC does not match") unless crc_ok?(value)

      reading
    end

    # Return a static Pix code built from the fields (R31, R32). Nothing is trimmed, cut or changed (R34).
    def build(fields)
      check_fields(fields)
      pix = tlv("00", GUI) + tlv("01", fields.pix_key)
      pix += tlv("02", fields.description) unless fields.description.nil?
      raise bad_field("description", "pixCode.R16") if pix.length > MAX_TEMPLATE

      body = [
        tlv("00", "01"),
        tlv("26", pix),
        tlv("52", "0000"),
        tlv("53", "986"),
        fields.amount.nil? ? "" : tlv("54", fields.amount),
        tlv("58", "BR"),
        tlv("59", fields.merchant_name),
        tlv("60", fields.merchant_city),
        tlv("62", tlv("05", fields.txid.nil? ? NO_TXID : fields.txid)),
        "6304"
      ].join
      body + crc16(body)
    end

    # What the payload says, or the first rule of its shape that fails (R1 to R29, R35).
    def read(value)
      text = Normalise.trim(value)
      return "pixCode.R1" if text.nil? || text.length > MAX_CHARS

      layout = PRINTABLE.match?(text) ? layout_of(text) : "pixCode.R2"
      return layout if layout.is_a?(String)

      fields, nested = layout
      root = fields.to_h
      sub = nested.fetch("62", NO_FIELDS).to_h
      templates = nested.except("62").values.map(&:to_h)
      pix = templates.select { |t| t.fetch("00", "").downcase == GUI }
      rule = root_rule(fields, root, sub) || pix_rule(templates, pix) || root_values_rule(root, sub["05"])
      rule ||= "pixCode.R35" if nested.values.any? { |t| t.to_h.size != t.size }
      return rule if rule

      PixCodeInfo.new(pix_key: pix[0]["01"], url: pix[0]["25"], description: pix[0]["02"], amount: root["54"],
        txid: sub["05"], merchant_name: root["59"], merchant_city: root["60"])
    end

    # The root fields and the templates by ID (26 to 51, and 62), or the rule of a bad layout (R3, R4).
    def layout_of(text)
      fields = fields_of(text)
      return "pixCode.R3" if fields.nil?

      nested = {} #: Hash[String, Array[[String, String]]]
      fields.each do |id, value|
        next unless ("26".."51").cover?(id) || id == "62"

        template = fields_of(value)
        return "pixCode.R4" if template.nil?

        nested[id] = template
      end
      [fields, nested]
    end

    # The fields of a payload or template as [ID, value] pairs, in order, or nil on a bad layout (R3).
    def fields_of(text)
      fields = [] #: Array[[String, String]]
      at = 0
      while at < text.length
        head = text[at, 4].to_s
        return nil unless FIELD.match?(head)

        finish = at + 4 + head[2, 2].to_i
        return nil if finish > text.length

        fields << [head[0, 2].to_s, text[at + 4...finish].to_s]
        at = finish
      end
      fields
    end

    # The rule the root fields break (R5 to R10), or nil.
    def root_rule(fields, root, sub)
      return "pixCode.R5" if root.size != fields.size
      return "pixCode.R6" if root.fetch("00", "01") != "01"
      return "pixCode.R7" if REQUIRED.any? { |id| !root.key?(id) } || !sub.key?("05")
      return "pixCode.R8" if fields.last[0] != "63"
      return "pixCode.R9" unless CRC.match?(root["63"])

      (root["63"] == root["63"].upcase) ? nil : "pixCode.R10"
    end

    # The rule the templates 26 to 51 break (R11 to R17), or nil.
    def pix_rule(templates, pix)
      return "pixCode.R11" if pix.empty? || templates.any? { |t| !t.key?("00") }
      return "pixCode.R12" if pix.size > 1
      return "pixCode.R13" unless pix[0].key?("01") || pix[0].key?("25")

      first_mismatch(pix[0], PIX)
    end

    # The rule the values of the root fields break (R18, R21 to R27), or nil.
    def root_values_rule(root, txid)
      return "pixCode.R18" if txid.empty? || root["62"].length > MAX_ADDITIONAL

      rule = root.key?("54") ? amount_rule(root["54"]) : nil
      rule || first_mismatch(root, ROOT)
    end

    # The rule of the first field that is there and does not match its pattern, or nil.
    def first_mismatch(fields, rules)
      rules.find { |id, pattern, _rule| fields.key?(id) && !pattern.match?(fields[id]) }&.last
    end

    # The rule an amount breaks: R22 for a number written with a sign or too long, R21 for another form, or nil.
    def amount_rule(amount)
      return nil if AMOUNT.match?(amount)

      (amount.length <= AMOUNT_MAX && AMOUNT_CHARS.match?(amount)) ? "pixCode.R22" : "pixCode.R21"
    end

    # Return the rule a field of `build` breaks, or nil. A value that is not text breaks R34.
    def field_rule(name, value)
      text = Normalise.text(value)
      return "pixCode.R34" if text.nil?
      return amount_rule(text) if name == :amount
      return "pixCode.R2" if PRINTED.include?(name) && !PRINTABLE.match?(text)

      pattern, rule = INPUT.fetch(name)
      pattern.match?(text) ? nil : rule
    end

    # Check each field of `build` against its rule, and that there is no other field (R34).
    def check_fields(fields)
      raise bad_field("fields") unless fields.is_a?(PixCodeInput)

      FIELDS.each do |name|
        value = fields.public_send(name)
        rule = (value.nil? && OPTIONAL.include?(name)) ? nil : field_rule(name, value)
        raise bad_field(Wire.camel(name), rule) unless rule.nil?
      end
    end

    # Whether the last four characters are the CRC of the rest (R9).
    def crc_ok?(value)
      text = Normalise.trim(value).to_s
      crc16(text[0...-CRC_LENGTH].to_s) == text[-CRC_LENGTH..]
    end

    def bad_field(field, rule = "pixCode.R34")
      Error.bad_argument("pixCode.build", field, rule, "bad #{field}")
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

    private_class_method :read, :layout_of, :fields_of, :root_rule, :pix_rule, :root_values_rule, :first_mismatch,
      :amount_rule, :field_rule, :check_fields, :crc_ok?, :bad_field, :tlv, :crc16
    private_constant :MAX_CHARS, :GUI, :NO_TXID, :MAX_TEMPLATE, :MAX_ADDITIONAL, :CRC_LENGTH, :PRINTABLE, :FIELD, :CRC,
      :AMOUNT, :AMOUNT_CHARS, :AMOUNT_MAX, :REQUIRED, :NO_FIELDS, :ROOT, :PIX, :INPUT, :FIELDS, :PRINTED, :OPTIONAL
  end
end
