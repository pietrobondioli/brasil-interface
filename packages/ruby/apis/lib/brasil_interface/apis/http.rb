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
      MAX_WAIT = 2_147_483_647 # the largest Retry-After wait, in seconds (DEC-343)
      MAX_BODY = 33_554_432 # a 2xx or 404 body over this, after any gzip the HTTP library undoes, is upstream (DEC-340)
      WAITS = [1, 2].freeze # seconds before the first and the second retry (C-NET-3)
      RETRY_STATUS = [502, 503, 504].freeze
      # Printable ASCII and not only spaces: a line break would start another header (C-NET-2).
      AGENT = /\A *[!-~][ -~]*\z/
      # The clock of an HTTP date: hour, minute and second. A leap second (60) names no instant here (DEC-344).
      CLOCK = "(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]"
      # The three forms of an HTTP date (RFC 9110, section 5.6.7).
      HTTP_DATES = [
        /\A(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun), (?<day>[0-9]{2}) (?<month>[A-Z][a-z]{2}) (?<year>[0-9]{4}) (?<time>#{CLOCK}) GMT\z/,
        /\A(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday), (?<day>[0-9]{2})-(?<month>[A-Z][a-z]{2})-(?<year>[0-9]{2}) (?<time>#{CLOCK}) GMT\z/,
        /\A(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun) (?<month>[A-Z][a-z]{2}) (?<day>[ 0-9][0-9]) (?<time>#{CLOCK}) (?<year>[0-9]{4})\z/
      ].freeze

      # A reply: its status, its Retry-After header as sent (nil when absent) and its body.
      Reply = Data.define(:status, :retry_after, :text)
      # Where and how one call sends its requests. `fn` is the spec id its errors carry.
      # The key that marks a number read as its text in this call. A reply cannot know it (brasilApi.R18).
      Client = Data.define(:fn, :base_url, :timeout, :user_agent, :number_key)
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

        Client.new(fn:, base_url: url.delete_suffix("/"), timeout: [seconds, LONGEST_TIMEOUT].min, user_agent: agent,
          number_key: Random.urandom(16).bytes.map { format("%02x", it) }.join)
      end

      # The text of an option, or `default` when it is not given. Any other type is invalid_argument (C-OPT-2).
      def option(fn, name, value, default)
        return default if value.nil?
        raise ApiError.bad_argument(fn, name, "C-OPT-2", "#{name} must be a string") unless value.is_a?(String)

        value
      end

      # `value` as valid UTF-8 text, or nil when it is not a string of valid UTF-8 (C-NORM-1). A string in another
      # encoding, such as UTF-16, is not UTF-8 text, even when its bytes are valid UTF-8.
      def text(value)
        return nil unless value.is_a?(String) && [Encoding::UTF_8, Encoding::BINARY, Encoding::US_ASCII].include?(value.encoding)

        utf8 = value.dup.force_encoding(Encoding::UTF_8)
        utf8 if utf8.valid_encoding?
      end

      # The characters URI.parse refuses (C-NET-2 allows them; DEC-348) and a `%` not followed by two hex digits.
      REFUSED = /[{}|^`"<>]|%(?![0-9A-Fa-f]{2})/
      BRACKETS = /[\[\]]/

      # `url` as URI.parse reads it: the refused characters are percent-encoded, and the brackets of an IPv6 host stay.
      def encoded(url)
        host = url[%r{\A[^/]*//[^/]*}].to_s
        rest = url.delete_prefix(host).gsub(REFUSED) { percent(it) }.gsub(BRACKETS) { percent(it) }
        host.gsub(REFUSED) { percent(it) } + rest
      end

      def percent(char)
        format("%%%02X", char.ord)
      end

      # Whether `value` is an absolute http or https URL with a host, and no query, fragment or backslash (C-NET-2).
      # Text the parser refuses is not. The path is added at the end, so a `?` or a `#` would swallow it. The
      # authority names one host and a port, and the path has no dot segment (DEC-348, DEC-350).
      def absolute_http?(value)
        url = text(value)
        return false unless url && /\A[!-~]+\z/.match?(url) && !/[?#\\]/.match?(url)

        uri = URI.parse(encoded(url))
        authority, path = authority_and_path(url)
        uri.is_a?(URI::HTTP) && !uri.host.to_s.empty? && one_host?(authority.to_s) && !dot_segment?(path.to_s)
      rescue URI::InvalidURIError
        false
      end

      # The authority of an absolute URL (up to its first `/`) and the path after it, or nil for no path.
      def authority_and_path(url)
        url.split("//", 2).last.to_s.split("/", 2)
      end

      # One host and a port: no user info, no `%` in the host, and a port of 1 to 65535 with no leading zero, when
      # the authority has a colon after its host (DEC-348, DEC-350). An empty port is refused.
      def one_host?(authority)
        return false if authority.include?("@") || authority.include?("%")

        port = authority[/:([^:\]]*)\z/, 1]
        port.nil? || (/\A[1-9][0-9]{0,4}\z/.match?(port) && port.to_i <= 65_535)
      end

      # A `.` or `..` path segment, with its dots percent-encoded or not (DEC-348).
      def dot_segment?(path)
        path.split("/").any? { |segment| %w[. ..].include?(segment.gsub("%2e", ".").gsub("%2E", ".")) }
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

        json_of(reply.text, number_key: keep_numbers ? client.number_key : nil)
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

      # The body with each JSON number written as {"<key>": "<its text>"}, so JSON.parse keeps the digits of
      # 0.0000001 and of 1e-3 (brasilApi.R18). The key is random per call, so a reply cannot send a number.
      def numbers_as_text(body, key)
        body.b.gsub(JSON_TOKEN) { |token| token.start_with?('"') ? token : %({"#{key}":"#{token}"}) }
      end

      # The JSON of a reply body, or nil when it is not JSON. The parser lets invalid UTF-8 through.
      def json_of(body, number_key: nil)
        source = text(body).to_s
        JSON.parse(number_key ? numbers_as_text(source, number_key) : source)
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
        uri = URI.parse(encoded("#{client.base_url}#{path}")) #: URI::HTTP

        # A path, not the URI: Net::HTTP would rewrite the URI's host, and an IPv6 host fails there (uri 1.1.4).
        request = Net::HTTP::Get.new(uri.request_uri, "accept" => "application/json", "user-agent" => client.user_agent)
        # max_retries = 0: Net::HTTP would retry a dropped GET once on its own; the retries of C-NET-3 are ours.
        # ignore_eof = false: a body shorter than Content-Length raises EOFError, which is network (DEC-340).
        Net::HTTP.start(uri.hostname.to_s, uri.port, use_ssl: uri.scheme == "https") do |http|
          http.max_retries = 0
          http.ignore_eof = false
          fetch_reply(http, request, client.fn)
        end
      end

      # The reply to one request, read by `reply_of` while the response is open. The block leaves with a throw, so
      # Net::HTTP does not read on to the end of a body that is not read here (DEC-340).
      def fetch_reply(http, request, fn)
        catch(:reply) { http.request(request) { |response| throw :reply, reply_of(fn, response) } }
      end

      # The reply of a response. Only a 2xx or 404 body is read, up to 32 MiB, and it must be UTF-8 (DEC-340, DEC-341).
      def reply_of(fn, response)
        status = response.code.to_i
        retry_after = response["retry-after"]
        return Reply.new(status:, retry_after:, text: "") unless status.between?(200, 299) || status == 404

        body = "".b
        response.read_body do |chunk|
          body << chunk
          raise ApiError.new(:upstream, fn, "C-ERR-2", "#{fn}: the body is over 32 MiB") if body.bytesize > MAX_BODY
        end
        text = text(body) || raise(ApiError.new(:upstream, fn, "C-ERR-2", "#{fn}: the body is not UTF-8"))
        Reply.new(status:, retry_after:, text:)
      end

      # Seconds a Retry-After header asks for: delta-seconds, or an HTTP date (0 once past). Spaces and tabs around
      # the value are not part of it. Other text gives nil.
      def retry_after(header, now = Time.now)
        text = header.to_s[/[^ \t](?:.*[^ \t])?/m].to_s
        return wait_of(text.to_i) if text.match?(/\A[0-9]+\z/)

        instant = http_date(text)
        wait_of([(instant - now).ceil, 0].max) unless instant.nil?
      end

      # The wait in seconds, or nil above the cap: a larger count is no wait (DEC-343).
      def wait_of(seconds)
        seconds if seconds <= MAX_WAIT
      end

      # The instant an HTTP date names, in UTC, or nil for text in none of the three forms or a date that is not real.
      # Year 0000 is no date here, though Date.valid_civil? takes it (C-NET-3).
      def http_date(text)
        found = HTTP_DATES.filter_map { |form| form.match(text) }.first
        return nil if found.nil?

        month = Date::ABBR_MONTHNAMES.index(found[:month])
        year = found[:year].to_i
        year = full_year(year) if found[:year].length == 2
        day = found[:day].to_i
        return nil if month.nil? || year.zero? || !Date.valid_civil?(year, month, day)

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
