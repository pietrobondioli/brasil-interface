# frozen_string_literal: true

require_relative "service_item_subitems"

module BrasilInterface
  # Service list subitem, N.NN: the 200 subitems with a wording (serviceItem.R1 to R3).
  module ServiceItem
    # A subitem, as get gives it (C-NULL-1). The description is the wording in force (serviceItem.R3).
    ServiceItemInfo = Data.define(:code, :description)

    # C-NORM-3: the space is removed; the dot is part of the code. Item 1 to 40, no leading zero (R1).
    SHAPE = Normalise::Shape.new(rule: "serviceItem.R1", separators: " ", pattern: /\A(?:[1-9]|[1-3][0-9]|40)\.[0-9]{2}\z/, upper: false)

    module_function

    # Return whether `value` is one of the 200 subitems with a wording (serviceItem.R2).
    def valid?(value)
      !get(value).nil?
    end

    # Return the record of a subitem, or nil when the value is not one of the 200 (C-NULL-1). Never raises.
    def get(value)
      key = Normalise.canonical(value, SHAPE)
      row = Tables::SERVICE_ITEM_SUBITEMS.find { |code, _description| code == key }
      row && ServiceItemInfo.new(code: row[0], description: row[1])
    end

    private_constant :SHAPE
  end
end
