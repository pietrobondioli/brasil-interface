# frozen_string_literal: true

require "date"
require "json"
require "net/http"
require "timeout"
require "uri"

module BrasilInterface
  module Apis
    # The HTTP client of the apis: GET only, no redirects, a deadline over each request (C-NET-1 to C-NET-6).
    module Http
      VERSION = "0.1.0"
      USER_AGENT = "brasil-interface/#{VERSION}"
      DEFAULT_TIMEOUT = 10 # seconds
      LONGEST_TIMEOUT = 1_000_000_000 # seconds; a longer timeout is clamped (C-NET-2)
      WAITS = [1, 2].freeze # seconds before the first and the second retry (C-NET-3)
      RETRY_STATUS = [502, 503, 504].freeze
      # Printable ASCII and not only spaces: a line break would start another header (C-NET-2).
      AGENT = /\A *[!-~][ -~]*\z/
      # The clock of an HTTP date: hour, minute and second (a leap second is 60). The year of the second form has two digits.
      CLOCK = "(?:[01][0-9]|2[0-3]):[0-5][0-9]:(?:[0-5][0-9]|60)"
      # The three forms of an HTTP date (RFC 9110, section 5.6.7).
      HTTP_DATES = [
        /\A(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun), (?<day>[0-9]{2}) (?<month>[A-Z][a-z]{2}) (?<year>[0-9]{4}) (?<time>#{CLOCK}) GMT\z/,
        /\A(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday), (?<day>[0-9]{2})-(?<month>[A-Z][a-z]{2})-(?<year>[0-9]{2}) (?<time>#{CLOCK}) GMT\z/,
        /\A(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun) (?<month>[A-Z][a-z]{2}) (?<day>[ 0-9][0-9]) (?<time>#{CLOCK}) (?<year>[0-9]{4})\z/
      ].freeze

      # A reply: its status, its Retry-After header as sent (nil when absent) and its body.
      Reply = Data.define(:status, :retry_after, :text)
      # Where and how one call sends its requests. `fn` is the spec id its errors carry.
      Client = Data.define(:fn, :base_url, :timeout, :user_agent)
      # The field a 400 from the service refuses, and the rule that says so (brasilApi.R2).
      Refusal = Data.define(:field, :rule)

      module_function

      # The client of a call. A null option is not given (DEC-334). A wrong type is invalid_argument (C-OPT-2) and a bad
      # value is C-NET-2, both before any request.
      def client(fn, default_url, base_url: nil, timeout: nil, user_agent: nil)
        url = option(fn, "baseUrl", base_url, default_url)
        agent = option(fn, "userAgent", user_agent, USER_AGENT)
        seconds = timeout.nil? ? DEFAULT_TIMEOUT : timeout
        raise ApiError.bad_argument(fn, "timeout", "C-OPT-2", "timeout must be a number of seconds") unless [Integer, Float].include?(seconds.class)
        raise ApiError.bad_argument(fn, "timeout", "C-NET-2", "timeout must be above 0") unless seconds.positive? && seconds.finite?
        raise ApiError.bad_argument(fn, "baseUrl", "C-NET-2", "baseUrl must be an absolute http or https URL") unless absolute_http?(url)
        raise ApiError.bad_argument(fn, "userAgent", "C-NET-2", "userAgent must be printable ASCII") unless AGENT.match?(text(agent).to_s)

        Client.new(fn:, base_url: url.delete_suffix("/"), timeout: [seconds, LONGEST_TIMEOUT].min, user_agent: agent)
      end

      # The text of an option, or `default` when it is not given. Any other type is invalid_argument (C-OPT-2).
      def option(fn, name, value, default)
        return default if value.nil?
        raise ApiError.bad_argument(fn, name, "C-OPT-2", "#{name} must be a string") unless value.is_a?(String)

        value
      end

      # `value` as valid UTF-8 text, or nil when it is not a string of valid UTF-8 (C-NORM-1).
      def text(value)
        return nil unless value.is_a?(String)

        utf8 = value.dup.force_encoding(Encoding::UTF_8)
        utf8 if utf8.valid_encoding?
      end

      # Whether `value` is an absolute http or https URL with a host, and no query or fragment (C-NET-2).
      # Text the parser refuses is not. The path is added at the end, so a `?` or a `#` would swallow it.
      def absolute_http?(value)
        url = text(value)
        return false unless url && /\A[!-~]+\z/.match?(url) && !/[?#]/.match?(url)

        uri = URI.parse(url)
        uri.is_a?(URI::HTTP) && !uri.host.to_s.empty? && (1..65_535).cover?(uri.port)
      rescue URI::InvalidURIError
        false
      end

      # GET with the retries of C-NET-3. Gives the reply of a 2xx or 404 status, and raises for any other.
      def get(client, path, attempt: 0, refusal: nil)
        failure = nil
        begin
          reply = fetch(client, path)
          return reply if reply.status == 404 || reply.status.between?(200, 299)

          failure = status_error(client.fn, reply.status, refusal)
          raise failure unless RETRY_STATUS.include?(reply.status)
        rescue ApiError => e
          raise unless %i[network timeout].include?(e.kind)

          failure = e
        end
        raise failure if WAITS[attempt].nil?

        sleep WAITS[attempt]
        get(client, path, attempt: attempt + 1, refusal:)
      end

      # The error of a status that is neither 2xx nor 404: a 400 the refusal names is invalid_input, any other is upstream.
      def status_error(fn, status, refusal)
        if status == 400 && refusal
          ApiError.new(:invalid_input, fn, refusal.rule, "#{fn}: refused by the service", field: refusal.field)
        else
          ApiError.new(:upstream, fn, "C-ERR-2", "#{fn}: HTTP #{status}")
        end
      end

      # The JSON of a 2xx reply. A 404 raises not_found. With keep_numbers each number is read as its text.
      def get_json(client, path, refusal: nil, keep_numbers: false)
        reply = get(client, path, refusal:)
        raise ApiError.new(:not_found, client.fn, "C-ERR-2", "#{client.fn}: HTTP 404") if reply.status == 404

        json_of(reply.text, keep_numbers:)
      end

      # The record of a 2xx reply, read by the block, or nil for a 404 reply (C-NULL-1).
      def record_or_404(client, path, refusal: nil)
        reply = get(client, path, refusal:)
        return nil if reply.status == 404

        yield Item.new(client.fn, json_of(reply.text))
      end

      # A string, or a JSON number. A string is matched first, so a number inside one is not a token. The closing
      # quote is optional: an unclosed string then takes the rest of the body, so matching never restarts inside it.
      JSON_TOKEN = /"(?:[^"\\]|\\.)*"?|-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?/

      # The body with each JSON number written as {"\u0001": "<its text>"}, so JSON.parse keeps the digits of
      # 0.0000001 and of 1e-3 (brasilApi.R18). Only an object with that key is a number; a string never is.
      def numbers_as_text(body)
        body.b.gsub(JSON_TOKEN) { |token| token.start_with?('"') ? token : %({"\\u0001":"#{token}"}) }
      end

      # The JSON of a reply body, or nil when it is not JSON. The parser lets invalid UTF-8 through.
      def json_of(body, keep_numbers: false)
        source = text(body).to_s
        JSON.parse(keep_numbers ? numbers_as_text(source) : source)
      rescue JSON::ParserError
        nil
      end

      # A reply body outside the shape the rules give (C-ERR-2, upstream).
      def mismatch(fn)
        ApiError.new(:upstream, fn, "C-ERR-2", "#{fn}: the reply has an unknown shape")
      end

      # One request with no retry. A 429 raises here; any other status comes back.
      def fetch(client, path)
        fn = client.fn
        reply = Timeout.timeout(client.timeout) { send_request(client, path) }
        raise ApiError.new(:rate_limited, fn, "C-ERR-2", "#{fn}: HTTP 429", retry_after: retry_after(reply.retry_after)) if reply.status == 429

        reply
      rescue Timeout::Error
        raise ApiError.new(:timeout, client.fn, "C-ERR-2", "#{client.fn}: timeout")
      rescue ApiError
        raise
      rescue
        raise ApiError.new(:network, client.fn, "C-ERR-2", "#{client.fn}: network error")
      end

      # The whole reply to one GET. Net::HTTP does not follow a redirect, so a 3xx is the reply.
      def send_request(client, path)
        uri = URI.parse("#{client.base_url}#{path}")

        request = Net::HTTP::Get.new(uri, "accept" => "application/json", "user-agent" => client.user_agent)
        # max_retries = 0: Net::HTTP would retry a dropped GET once on its own; the retries of C-NET-3 are ours.
        response = Net::HTTP.start(uri.host.to_s, uri.port, use_ssl: uri.scheme == "https") do |http|
          http.max_retries = 0
          http.request(request)
        end
        Reply.new(status: response.code.to_i, retry_after: response["retry-after"], text: response.body.to_s)
      end

      # Seconds a Retry-After header asks for: delta-seconds, or an HTTP date (0 once past). Spaces and tabs around
      # the value are not part of it. Other text gives nil.
      def retry_after(header)
        text = header.to_s[/[^ \t](?:.*[^ \t])?/m].to_s
        return text.to_i if text.match?(/\A[0-9]+\z/)

        instant = http_date(text)
        [(instant - Time.now).round, 0].max unless instant.nil?
      end

      # The instant an HTTP date names, in UTC, or nil for text in none of the three forms or a date that is not real.
      def http_date(text)
        found = HTTP_DATES.filter_map { |form| form.match(text) }.first
        return nil if found.nil?

        month = Date::ABBR_MONTHNAMES.index(found[:month])
        year = found[:year].to_i
        year = full_year(year) if found[:year].length == 2
        day = found[:day].to_i
        return nil if month.nil? || !Date.valid_civil?(year, month, day)

        hour, minute, second = found[:time].split(":").map(&:to_i)
        Time.utc(year, month, day, hour, minute, second)
      end

      # The year a two-digit year means: this century, or the one before when that would be over 50 years ahead (C-NET-3).
      def full_year(year)
        now = Time.now.utc.year
        near = now - (now % 100) + year
        (near > now + 50) ? near - 100 : near
      end
    end
  end
end
