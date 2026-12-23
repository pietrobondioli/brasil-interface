# frozen_string_literal: true

require_relative "state_states"

module BrasilInterface
  # State: the 26 states and the Federal District, by IBGE code, abbreviation or name, with region, time zone and capital
  # (state.R1 to R13). Every function reads the fixed tables; none fetches anything.
  module State
    # A federative unit, as get_by_ibge_code and list give it (state.R1 to R3). `region` is the region code.
    StateInfo = Data.define(:ibge_code, :uf, :name, :region)
    # A region: its code (N, NE, SE, S, CO) and its name (state.R3).
    RegionInfo = Data.define(:code, :name)

    CODE = Normalise::Shape.new(rule: "state.R4", separators: "", pattern: /\A[0-9]{2}\z/, upper: false)
    # The time zone of each UF, as text, or nil for AM (state.R11).
    ZONES = Tables::STATE_STATES.to_h { |_ibge, uf, _name, _region, zone| [uf, zone] }.freeze
    # The capital of each UF, as a municipality name (state.R13).
    CAPITALS = Tables::STATE_STATES.to_h { |_ibge, uf, _name, _region, _zone, capital| [uf, capital] }.freeze

    module_function

    # Return the UF with this 2-digit IBGE code, or nil (state.R1, R3, R4, C-NULL-1).
    def get_by_ibge_code(code)
      key = Normalise.canonical(code, CODE)
      row = key && Tables::STATE_STATES.find { |known, *| known == key }
      row && info(row)
    end

    # Return the name of the UF with this IBGE code, or nil (state.R2, R4).
    def get_name_by_code(code) = get_by_ibge_code(code)&.name

    # Return the IBGE code of the UF with this name, accents and case ignored, or nil (state.R2, R7).
    def get_code_by_name(name)
      key = Normalise.fold(Normalise.bounded(name))
      Tables::STATE_STATES.find { |_ibge, _uf, known| Normalise.fold(known) == key }&.first
    end

    # Return the UTC offset of the UF as -HH:MM (state.R8 to R10, R12). Raises for an unknown UF (state.R5) and for AM
    # (state.R11).
    def get_timezone(uf)
      zone = ZONES.fetch(Normalise.uf("state.getTimezone", uf, "state.R5"))
      zone || raise(Error.new(:unsupported, "state.getTimezone", "state.R11",
        "state.getTimezone: AM has two zones and no municipality table (DEC-118)"))
    end

    # Return the capital of the UF as a municipality name (state.R13). Raises for an unknown UF (state.R5).
    def get_capital(uf) = CAPITALS.fetch(Normalise.uf("state.getCapital", uf, "state.R5"))

    # The 27 UFs, in ascending IBGE code order (state.R1 to R3).
    def list = Tables::STATE_STATES.map { |row| info(row) }

    # The UFs of one region, in ascending IBGE code order. Raises for a region that is not N, NE, SE, S or CO (state.R6).
    def list_by_region(region)
      code = (Normalise.trim(region) || "").tr("a-z", "A-Z")
      unless Tables::STATE_REGIONS.key?(code)
        raise Error.bad_argument("state.listByRegion", "region", "state.R6", "region is not N, NE, SE, S or CO")
      end

      Tables::STATE_STATES.select { |row| row[3] == code }.map { |row| info(row) }
    end

    # The five regions, in ascending code order (state.R3).
    def get_regions = Tables::STATE_REGIONS.sort.map { |code, name| RegionInfo.new(code:, name:) }

    # The StateInfo of one row of the table (state.R1 to R3).
    def info(row) = StateInfo.new(ibge_code: row[0], uf: row[1], name: row[2], region: row[3])

    private_class_method :info
    private_constant :CODE, :ZONES, :CAPITALS
  end
end
