# frozen_string_literal: true

require "json"
require "net/http"
require "time"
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
      HTTP_DATE = /\A[A-Z][a-z]{2}, [0-9]{2} [A-Z][a-z]{2} [0-9]{4} [0-9]{2}:[0-9]{2}:[0-9]{2} GMT\z/

      # A reply: its status, its Retry-After header as sent (nil when absent) and its body.
      Reply = Data.define(:status, :retry_after, :text)
      # Where and how one call sends its requests. `fn` is the spec id its errors carry.
      Client = Data.define(:fn, :base_url, :timeout, :user_agent)

      module_function

      # The client of a call. A bad option value is invalid_argument, before any request (C-NET-2).
      def client(fn, default_url, base_url: default_url, timeout: DEFAULT_TIMEOUT, user_agent: USER_AGENT)
        unless base_url.is_a?(String) && user_agent.is_a?(String)
          raise ApiError.new(:invalid_argument, fn, "#{fn}: baseUrl and userAgent must be strings")
        end
        raise ApiError.new(:invalid_argument, fn, "#{fn}: timeout must be above 0") unless timeout.is_a?(Numeric) && timeout.positive?
        raise ApiError.new(:invalid_argument, fn, "#{fn}: baseUrl must be an absolute http or https URL") unless absolute_http?(base_url)

        raise ApiError.new(:invalid_argument, fn, "#{fn}: userAgent must be printable ASCII") unless AGENT.match?(user_agent)

        Client.new(fn:, base_url: base_url.delete_suffix("/"), timeout: [timeout, LONGEST_TIMEOUT].min, user_agent:)
      end

      # Whether `text` is an absolute http or https URL with a host (C-NET-2). Text the parser refuses is not.
      def absolute_http?(text)
        return false unless /\A[!-~]+\z/.match?(text)

        uri = URI.parse(text)
        uri.is_a?(URI::HTTP) && !uri.host.to_s.empty? && (1..65_535).cover?(uri.port)
      rescue URI::InvalidURIError
        false
      end

      # GET with the retries of C-NET-3. Gives the reply of a 2xx or 404 status, and raises for any other.
      def get(client, path, attempt = 0)
        failure = nil
        begin
          reply = fetch(client, path)
          return reply if reply.status == 404 || reply.status.between?(200, 299)

          failure = ApiError.new(:upstream, client.fn, "#{client.fn}: HTTP #{reply.status}")
          raise failure unless RETRY_STATUS.include?(reply.status)
        rescue ApiError => e
          raise unless %i[network timeout].include?(e.kind)

          failure = e
        end
        raise failure if WAITS[attempt].nil?

        sleep WAITS[attempt]
        get(client, path, attempt + 1)
      end

      # The JSON of a 2xx reply. A 404 raises not_found.
      def get_json(client, path)
        reply = get(client, path)
        raise ApiError.new(:not_found, client.fn, "#{client.fn}: HTTP 404") if reply.status == 404

        json_of(reply.text)
      end

      # The JSON of a reply body, or nil when it is not JSON.
      def json_of(text)
        JSON.parse(text)
      rescue JSON::ParserError
        nil
      end

      # A reply body outside the shape the rules give (C-ERR-2, upstream).
      def mismatch(fn)
        ApiError.new(:upstream, fn, "#{fn}: the reply has an unknown shape")
      end

      # One request with no retry. A 429 raises here; any other status comes back.
      def fetch(client, path)
        fn = client.fn
        reply = Timeout.timeout(client.timeout) { send_request(client, path) }
        raise ApiError.new(:rate_limited, fn, "#{fn}: HTTP 429", retry_after: retry_after(reply.retry_after)) if reply.status == 429

        reply
      rescue Timeout::Error
        raise ApiError.new(:timeout, client.fn, "#{client.fn}: timeout")
      rescue ApiError
        raise
      rescue
        raise ApiError.new(:network, client.fn, "#{client.fn}: network error")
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

      # Seconds a Retry-After header asks for: delta-seconds, or an HTTP date (0 once past). Other text gives nil.
      def retry_after(header)
        text = header.to_s
        if text.match?(/\A[0-9]+\z/)
          text.to_i
        elsif HTTP_DATE.match?(text)
          [(Time.httpdate(text) - Time.now).round, 0].max
        end
      end
    end
  end
end
