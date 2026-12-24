# frozen_string_literal: true

require_relative "bank_banks"

module BrasilInterface
  # Bank: the STR participants, by clearing code or ISPB, and the whole list (bank.R1 to bank.R8).
  module Bank
    # A participant, as get_by_code, get_by_ispb and list give it (bank.R8). `code` is nil when it has none.
    BankInfo = Data.define(:ispb, :short_name, :code, :participates_in_compe, :main_access, :full_name, :start_date)

    CODE = Normalise::Shape.new(rule: "bank.R2", separators: " ", pattern: /\A[0-9]{3}\z/, upper: false)
    ISPB = Normalise::Shape.new(rule: "bank.R2", separators: " ", pattern: /\A[0-9]{8}\z/, upper: false)

    module_function

    # Return the participant with this 3-digit clearing code, or nil (C-NULL-1).
    def get_by_code(code)
      key = Normalise.canonical(code, CODE)
      row = key && Tables::BANK_BANKS.find { |_ispb, _name, known| known == key }
      row && info(row)
    end

    # Return the participant with this 8-digit ISPB, or nil (C-NULL-1).
    def get_by_ispb(ispb)
      key = Normalise.canonical(ispb, ISPB)
      row = key && Tables::BANK_BANKS.find { |known, *| known == key }
      row && info(row)
    end

    # Return all 474 participants, in ascending ISPB order (bank.R7).
    def list = Tables::BANK_BANKS.map { |row| info(row) }

    # `Sim` is true; every other value, such as `Não`, is false (DEC-110).
    def info(row)
      BankInfo.new(ispb: row[0], short_name: row[1], code: row[2], participates_in_compe: row[3] == "Sim",
        main_access: row[4], full_name: row[5], start_date: row[6])
    end

    private_class_method :info
    private_constant :CODE, :ISPB
  end
end
