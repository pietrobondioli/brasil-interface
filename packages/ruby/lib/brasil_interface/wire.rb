# frozen_string_literal: true

module BrasilInterface
  # The eval protocol's names: fields and results are lowerCamel, Ruby names are snake_case (C-NAME-5).
  module Wire
    module_function

    # An instance of the record `klass` from a JSON object, with absent and null fields nil. Anything else is
    # returned as it is, so the library refuses it: a value that is not an object, or an object with a key
    # the record does not have.
    def record(klass, json)
      fields = klass.members.to_h { |member| [camel(member), member] }
      return json unless json.is_a?(Hash) && (json.keys - fields.keys).empty?

      values = fields.to_h { |name, member| [member, json[name]] } #: Hash[Symbol, untyped]
      klass.new(**values)
    end

    def camel(name)
      head, *rest = name.to_s.split("_")
      [head, *rest.map(&:capitalize)].join
    end

    def snake(name)
      name.gsub(/[A-Z]/) { |c| "_#{c.downcase}" }.to_sym
    end
  end
end
