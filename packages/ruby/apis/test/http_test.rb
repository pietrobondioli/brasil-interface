# frozen_string_literal: true

require "test_helper"
require_relative "support"
require "brasil_interface/apis"
require "socket"

# The client against a local socket that answers each connection with a raw reply, for what the replay
# fixtures cannot show: a reply that never comes, a truncated body, and the default base URL.
class ApisHttpTest < Minitest::Test
  Http = BrasilInterface::Apis::Http

  # The request line and headers of a connection, up to the blank line.
  def read_head(socket)
    lines = []
    while (line = socket.gets) && line != "\r\n"
      lines << line
    end
    lines
  end

  # Answers every connection with `reply` (nil: never answers, and holds the connection open).
  def with_server(reply)
    server = TCPServer.new("127.0.0.1", 0)
    thread = Thread.new do
      loop do
        socket = server.accept
        read_head(socket)
        reply.nil? ? sleep : socket.write(reply)
        socket.close
      end
    end
    yield "http://127.0.0.1:#{server.addr[1]}"
  ensure
    thread&.kill
    server&.close
  end

  def ok(body)
    "HTTP/1.1 200 OK\r\nContent-Length: #{body.bytesize}\r\nConnection: close\r\n\r\n#{body}"
  end

  def failure_of
    yield
  rescue BrasilInterface::ApiError => e
    e
  else
    raise "expected an ApiError"
  end

  def test_client_refuses_a_bad_option_value_before_any_request_and_names_it
    {{base_url: 1} => "baseUrl", {user_agent: 5} => "userAgent", {timeout: 0} => "timeout",
     {timeout: -1} => "timeout", {timeout: "5"} => "timeout"}.each do |options, field|
      error = failure_of { Http.client("f.id", "https://d", **options) }

      assert_equal [:invalid_argument, field], [error.kind, error.field]
      assert_equal "f.id", error.function
    end
  end

  def test_client_drops_one_final_slash
    assert_equal "https://d/x", Http.client("f", "https://d/x/").base_url
    assert_equal "https://d/", Http.client("f", "https://d//").base_url
  end

  def test_client_clamps_a_long_timeout_and_defaults_the_rest
    assert_equal Http::LONGEST_TIMEOUT, Http.client("f", "https://d", timeout: 10**30).timeout
    assert_equal Http::DEFAULT_TIMEOUT, Http.client("f", "https://d").timeout
    assert_equal Http::USER_AGENT, Http.client("f", "https://d").user_agent
  end

  def test_retry_after_reads_seconds_and_trims_spaces_and_tabs
    assert_equal 30, Http.retry_after("30")
    assert_equal 30, Http.retry_after(" \t30 \t")
  end

  def test_retry_after_reads_the_three_http_date_forms
    assert_equal 0, Http.retry_after("Sun, 06 Nov 1994 08:49:37 GMT")
    assert_equal 0, Http.retry_after("Sunday, 06-Nov-94 08:49:37 GMT")
    assert_equal 0, Http.retry_after("Sun Nov  6 08:49:37 1994")
  end

  def test_retry_after_trims_spaces_and_tabs_around_an_http_date
    assert_equal 0, Http.retry_after("\tSun Nov  6 08:49:37 1994 ")
  end

  def test_retry_after_counts_a_future_date_from_now_in_each_form
    now = Time.utc(2030, 1, 1, 12, 0, 0)
    later = now + 120

    assert_equal 120, Http.retry_after(later.strftime("%a, %d %b %Y %H:%M:%S GMT"), now)
    assert_equal 120, Http.retry_after(later.strftime("%A, %d-%b-%y %H:%M:%S GMT"), now)
    assert_equal 120, Http.retry_after(later.strftime("%a %b %e %H:%M:%S %Y"), now)
  end

  def test_a_two_digit_year_is_this_century_or_the_one_before_when_50_years_ahead
    this_year = Time.now.utc.year
    century = this_year - (this_year % 100)

    assert_equal century + 30, Http.full_year(30)
    assert_equal century - 6, Http.full_year(94)
  end

  def test_retry_after_gives_nil_for_text_in_neither_form
    assert_nil Http.retry_after("soon")
    assert_nil Http.retry_after(nil)
    assert_nil Http.retry_after("Funday, 06 Nov 2027 08:49:37 GMT")
  end

  def test_retry_after_gives_nil_for_a_date_that_is_not_real
    assert_nil Http.retry_after("Sun, 31 Feb 2027 08:49:37 GMT")
    assert_nil Http.retry_after("Sun, 06 Foo 2027 08:49:37 GMT")
    assert_nil Http.retry_after("Sun, 06 Nov 2027 24:00:00 GMT")
  end

  def test_retry_after_gives_nil_for_year_0000
    assert_nil Http.retry_after("Sun, 06 Nov 0000 08:49:37 GMT")
  end

  # A date 30 s ahead is 30 whole seconds: the wait is rounded up, so a fraction never lowers it (C-NET-3).
  # The clock sits 0.8 s into the second: 29.2 s to the date, which rounds up to 30 and down to 29.
  def test_retry_after_rounds_a_wait_up_to_a_whole_second
    now = Time.utc(2030, 1, 1, 12, 0, 0) + 0.8
    later = now + 30

    assert_equal 30, Http.retry_after(later.strftime("%a, %d %b %Y %H:%M:%S GMT"), now)
  end

  def test_numbers_as_text_wraps_each_number_and_takes_an_unclosed_string_whole
    assert_equal '[{"k":"1.5"},"a\\"1"]', Http.numbers_as_text('[1.5,"a\\"1"]', "k")
    unclosed = '"' + ('\\"' * 100_000)

    assert_equal unclosed, Http.numbers_as_text(unclosed, "k")
  end

  def test_json_of_is_nil_for_text_that_is_not_json
    assert_nil Http.json_of("<html>")
    assert_equal [1], Http.json_of("[1]")
  end

  def test_a_reply_that_never_comes_is_a_timeout_after_three_tries
    with_server(nil) do |base|
      error = failure_of { BrasilInterface::Ibge.list_regions(base_url: base, timeout: 0.2) }

      assert_equal :timeout, error.kind
      assert_equal "ibge.listRegions", error.function
    end
  end

  def test_a_base_url_that_is_not_an_absolute_http_url_is_invalid_before_any_request
    bases = [
      "", "relative/path", "ftp://example.invalid/", "https://", "https:host", "https:///host", "http:/d", "https://a b", "https://[",
      "http://h?", "http://h#", "http://h?x", "http://h#x", "http://h:0", "http://h:65536"
    ]
    bases.each do |base|
      error = failure_of { BrasilInterface::Ibge.list_regions(base_url: base) }

      assert_equal [:invalid_argument, "baseUrl"], [error.kind, error.field], base
      assert_equal "ibge.listRegions", error.function
    end
  end

  def test_a_base_url_with_an_http_scheme_and_a_host_is_accepted
    assert_equal "http://127.0.0.1:8080", Http.client("f", "https://d", base_url: "http://127.0.0.1:8080/").base_url
    assert_equal "HTTPS://d", Http.client("f", "https://d", base_url: "HTTPS://d").base_url
  end

  def test_the_default_base_url_and_user_agent_are_sent
    seen = []
    ApisSupport::Transport.answer = lambda { |client, path|
      seen << [client.base_url, path, client.user_agent]
      Http::Reply.new(status: 200, retry_after: nil, text: "[]")
    }

    assert_empty BrasilInterface::Ibge.list_regions
    assert_equal [["https://servicodados.ibge.gov.br", "/api/v1/localidades/regioes", Http::USER_AGENT]], seen
  ensure
    ApisSupport::Transport.answer = nil
  end

  def test_the_request_carries_the_json_accept_header_and_the_user_agent
    server = TCPServer.new("127.0.0.1", 0)
    thread = Thread.new do
      socket = server.accept
      request = read_head(socket)
      socket.write(ok("[]"))
      socket.close
      request
    end
    BrasilInterface::Ibge.list_regions(base_url: "http://127.0.0.1:#{server.addr[1]}", user_agent: "app/1")
    request = thread.value

    assert_includes request, "User-Agent: app/1\r\n"
    assert_includes request, "Accept: application/json\r\n"
  ensure
    server&.close
  end

  BODY_LIMIT = 33_554_432 # DEC-340: a 2xx or 404 body over 32 MiB, after any gzip the HTTP library undoes, is upstream

  def raw(status, body)
    "HTTP/1.1 #{status}\r\nContent-Length: #{body.bytesize}\r\nConnection: close\r\n\r\n#{body}".b
  end

  def test_a_2xx_body_that_is_not_utf8_is_upstream_without_retry # DEC-341
    started = Time.now
    with_server(raw("200 OK", "[\"\xFF\"]".b)) do |base|
      error = failure_of { BrasilInterface::Ibge.list_regions(base_url: base) }

      assert_equal [:upstream, "ibge.listRegions"], [error.kind, error.function]
    end
    assert_operator Time.now - started, :<, 1
  end

  def test_a_valid_json_reply_of_11_mib_is_returned_in_full # DEC-340
    list = ["a" * (11 * 1024 * 1024)]
    with_server(raw("200 OK", JSON.generate(list))) do |base|
      body = Http.get_json(Http.client("f", base), "/x")

      assert_equal list, body
    end
  end

  def test_a_2xx_body_of_exactly_32_mib_is_read # DEC-340
    with_server(raw("200 OK", "[" + (" " * (BODY_LIMIT - 2)) + "]")) do |base|
      assert_equal [], Http.get_json(Http.client("f", base), "/x")
    end
  end

  def test_a_2xx_or_404_body_one_byte_over_32_mib_is_upstream_without_retry # DEC-340
    big = "[" + ("0" * (BODY_LIMIT - 1)) + "]"

    assert_equal BODY_LIMIT + 1, big.bytesize
    [raw("200 OK", big), raw("404 Not Found", big)].each do |reply|
      started = Time.now
      with_server(reply) do |base|
        error = failure_of { BrasilInterface::Ibge.list_regions(base_url: base) }

        assert_equal :upstream, error.kind
      end
      assert_operator Time.now - started, :<, 1
    end
  end

  def test_retry_after_above_the_cap_gives_no_wait # DEC-343
    assert_equal 2_147_483_647, Http.retry_after("2147483647")
    assert_nil Http.retry_after("2147483648")
  end

  def test_retry_after_counts_and_dates_above_the_cap_give_no_wait # DEC-343
    assert_nil Http.retry_after("9" * 40)
    assert_nil Http.retry_after("Sun, 06 Nov 9999 08:49:37 GMT")
  end

  def test_a_leap_second_in_an_http_date_gives_no_wait # DEC-344
    assert_nil Http.retry_after("Sun, 06 Nov 1994 08:49:60 GMT")
    assert_nil Http.retry_after("Sunday, 06-Nov-94 08:49:60 GMT")
    assert_nil Http.retry_after("Sun Nov  6 08:49:60 1994")
  end

  # Replaces Net::HTTP.start with `fake` while the block runs. IPv6 loopback is not always there to connect to.
  def fake_start(fake)
    original = Net::HTTP.method(:start)
    Net::HTTP.define_singleton_method(:start) { |*args, **opts, &blk| fake.call(*args, **opts, &blk) }
    yield
  ensure
    Net::HTTP.define_singleton_method(:start, original)
  end

  def test_an_ipv6_base_url_connects_to_the_host_without_brackets # DEC-350
    hosts = []
    fake = ->(host, *_rest, **_opts) { hosts << host and raise IOError, "stop" }
    client = Http.client("f", "https://d", base_url: "http://[::1]:8080")

    fake_start(fake) { assert_raises(IOError) { Http.send_request(client, "/x") } }

    assert_equal ["::1"], hosts
  end

  def test_a_base_url_char_the_parser_refuses_is_percent_encoded_before_sending # DEC-348
    server = TCPServer.new("127.0.0.1", 0)
    target = nil
    thread = Thread.new do
      socket = server.accept
      target = read_head(socket).first.split(" ")[1]
      socket.write(ok("[]"))
      socket.close
    end
    base = "http://127.0.0.1:#{server.addr[1]}/a{b}|c^d`e\"f<g>hi"
    reply = Http.send_request(Http.client("f", "https://d", base_url: base), "/x")
    thread.join

    assert_equal "/a%7Bb%7D%7Cc%5Ed%60e%22f%3Cg%3Ehi/x", target
    assert_equal "[]", reply.text
  ensure
    server&.close
  end

  def test_the_scheme_in_any_ascii_case_and_a_host_with_underscore_or_ipv6_are_accepted # DEC-349, DEC-350
    ["HTTPS://h.example", "http://my_host.example:8080", "http://[::1]:8080"].each do |base|
      assert_equal base, Http.client("f", "https://d", base_url: base).base_url
    end
    error = failure_of { Http.client("f", "https://d", base_url: "https://\u017f.example") }

    assert_equal [:invalid_argument, "baseUrl"], [error.kind, error.field]
  end

  def test_a_2xx_body_that_is_not_utf8_is_upstream_in_the_transport # DEC-341
    with_server(raw("200 OK", "\xFF".b)) do |base|
      error = failure_of { Http.send_request(Http.client("f", "https://d", base_url: base), "/x") }

      assert_equal :upstream, error.kind
    end
  end

  # Answers every connection with `head`, then holds it open for a second and a half, as a server does that stalls.
  def with_stalled_server(head)
    server = TCPServer.new("127.0.0.1", 0)
    thread = Thread.new do
      loop do
        socket = server.accept
        read_head(socket)
        socket.write(head)
        sleep 1.5
        socket.close
      end
    end
    yield "http://127.0.0.1:#{server.addr[1]}"
  ensure
    thread&.kill
    server&.close
  end

  def test_a_base_url_the_spec_refuses_is_invalid_argument_before_any_request # DEC-348, DEC-350
    bases = [
      "http://user:secret@127.0.0.1:1", "http://@127.0.0.1:1", "http://127.0.0.1:1\\@127.0.0.2:1", "http://h/a\\b",
      "http://h/a/../b", "http://h/./b", "http://h/%2e%2E/b", "http://h:", "http://h:080", "http://h:65536",
      "http://a%41.example:80", "http://[fe80::1%25eth0]:80", "http://[abc]:80", "http://[::1]x:80"
    ]
    bases.each do |base|
      error = failure_of { Http.client("f", "https://d", base_url: base) }

      assert_equal [:invalid_argument, "baseUrl"], [error.kind, error.field], base
      refute_includes error.message, "secret"
    end
  end

  def test_a_stalled_error_body_is_decided_by_its_status_at_once # DEC-340
    [["429 Too Many Requests", :rate_limited], ["500 Internal Server Error", :upstream]].each do |status, kind|
      started = Time.now
      head = "HTTP/1.1 #{status}\r\nContent-Length: 100\r\nConnection: close\r\n\r\nx"
      with_stalled_server(head) do |base|
        error = failure_of { BrasilInterface::Ibge.list_regions(base_url: base, timeout: 1) }

        assert_equal kind, error.kind, status
      end
      assert_operator Time.now - started, :<, 1.2, status
    end
  end

  def test_a_body_shorter_than_content_length_is_network_after_three_tries # DEC-340
    with_server("HTTP/1.1 200 OK\r\nContent-Length: 100\r\nConnection: close\r\n\r\n[1,2") do |base|
      error = failure_of { BrasilInterface::Ibge.list_regions(base_url: base) }

      assert_equal :network, error.kind
    end
  end

  def test_an_ipv6_base_url_gets_a_reply_from_a_real_socket # DEC-350
    server = TCPServer.new("::1", 0)
    thread = Thread.new do
      socket = server.accept
      read_head(socket)
      socket.write(ok("[]"))
      socket.close
    end
    reply = Http.send_request(Http.client("f", "https://d", base_url: "http://[::1]:#{server.addr[1]}"), "/x")

    assert_equal "[]", reply.text
  rescue Errno::EADDRNOTAVAIL, Errno::EAFNOSUPPORT
    skip "no IPv6 loopback on this host"
  ensure
    thread&.join(2)
    server&.close
  end
end
