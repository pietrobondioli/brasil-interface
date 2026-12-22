# frozen_string_literal: true

module BrasilInterface
  # The eval protocol's names: fields and results are lowerCamel, Ruby names are snake_case (C-NAME-5).
  module Wire
    module_function

    # An instance of the record `klass` from a JSON object, with absent and null fields nil. A field the record does
    # not have is invalid_argument naming it. Anything that is not an object is returned as it is, so the record's
    # own check refuses it.
    def record(fn, klass, json)
      fields = klass.members.to_h { |member| [camel(member), member] }
      return json unless json.is_a?(Hash)

      unknown = json.keys - fields.keys
      raise Error.bad_argument(fn, unknown.first, "C-OPT-1", "unknown field #{unknown.first}") unless unknown.empty?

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
