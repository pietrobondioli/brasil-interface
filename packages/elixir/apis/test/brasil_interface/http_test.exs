defmodule BrasilInterface.Apis.HttpTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Apis.Error
  alias BrasilInterface.Apis.Http

  @default "https://api.example.test/"
  # 0.8 s into the second: 29.2 s to a date 30 s ahead, which the wait rounds up.
  @now :calendar.datetime_to_gregorian_seconds({{2030, 1, 1}, {12, 0, 0}})

  test "a number is kept as its text, and a reply object with the old marker key is only an object (brasilApi.R18)" do
    assert Http.json(~s({"v": 0.0000001, "w": "1e-3"}), true) == %{
             "v" => {:number, "0.0000001"},
             "w" => "1e-3"
           }

    assert Http.json(~s({"v": {"\\u0001": "13.75"}}), true) == %{"v" => %{"\u0001" => "13.75"}}
    assert Http.json(~s({"v": 1}), false) == %{"v" => 1}
  end

  test "Retry-After gives the wait rounded up to a whole second, and no wait for year 0000 (C-NET-3)" do
    date = date_at(@now + 30)
    assert Http.retry_after(date, @now) == 30
    assert Http.retry_after("Sun, 01 Jan 0000 00:00:00 GMT", @now) == nil
  end

  test "Retry-After as seconds" do
    assert Http.retry_after("120") == 120
    assert Http.retry_after("0") == 0
  end

  test "Retry-After as an HTTP date in the future counts the seconds left" do
    date = date_at(@now + 60)
    assert Http.retry_after(date, @now) == 60
  end

  test "Retry-After as an HTTP date in the past is 0" do
    assert Http.retry_after("Sun, 06 Nov 1994 08:49:37 GMT") == 0
  end

  test "Retry-After in neither form, or absent, gives no value" do
    assert Http.retry_after("soon") == nil
    assert Http.retry_after("Sun, 06 Xyz 1994 08:49:37 GMT") == nil
    assert Http.retry_after("Sun, 31 Feb 2024 08:49:37 GMT") == nil
    assert Http.retry_after("Sun, 06 Nov 1994 25:49:37 GMT") == nil
    assert Http.retry_after(nil) == nil
  end

  test "Retry-After takes the three HTTP date forms, and spaces and tabs around it" do
    assert Http.retry_after("Sunday, 06-Nov-94 08:49:37 GMT") == 0
    assert Http.retry_after("Sun Nov  6 08:49:37 1994") == 0
    assert Http.retry_after(" \t120\t ") == 120
    assert Http.retry_after(" Sun, 06 Nov 1994 08:49:37 GMT\t") == 0
  end

  test "a two-digit year is in this century, or the last one when that is over 50 years ahead" do
    assert Http.retry_after("Sunday, 06-Nov-50 08:49:37 GMT") > 0
    assert Http.retry_after("Sunday, 06-Nov-99 08:49:37 GMT") == 0
  end

  test "the default client has the default base URL, timeout and User-Agent, without a final slash" do
    assert {:ok, client} = Http.client("ibge.listStates", @default, [])
    assert client.base_url == "https://api.example.test"
    assert client.timeout == 10_000
    assert client.user_agent == "brasil-interface/0.1.0"
  end

  test "client options replace the defaults, and a very long timeout is clamped" do
    opts = [base_url: "http://127.0.0.1:9/", timeout: 1, user_agent: "x"]
    assert {:ok, client} = Http.client("ibge.listStates", @default, opts)
    assert {client.base_url, client.timeout, client.user_agent} == {"http://127.0.0.1:9", 1, "x"}

    assert {:ok, %{timeout: 2_147_483_647}} =
             Http.client("ibge.listStates", @default, timeout: 10_000_000_000_000)

    assert {:ok, %{timeout: 10_000}} = Http.client("ibge.listStates", @default, timeout: nil)
  end

  test "a bad client option is invalid_argument before any request" do
    for opts <- [
          [nope: 1],
          [timeout: 0],
          [timeout: -1],
          [timeout: 1.5],
          [base_url: 3],
          [user_agent: 3]
        ] do
      assert {:error, %Error{kind: :invalid_argument, function: "ibge.listStates"}} =
               Http.client("ibge.listStates", @default, opts)
    end
  end

  test "a baseUrl that is not an absolute http or https URL is invalid_argument before any request" do
    for url <- [
          "",
          "api.example.test",
          "/relative",
          "ftp://api.example.test",
          "https://",
          "https:host",
          "https:///host",
          "https://api.example.test?",
          "https://api.example.test#",
          "https://api.example.test/v1?x=1",
          "https://api.example.test:0"
        ] do
      assert {:error, %Error{kind: :invalid_argument}} =
               Http.client("ibge.listStates", @default, base_url: url)
    end
  end

  test "an absolute http or https baseUrl is accepted, without its final slash" do
    assert {:ok, %{base_url: "https://api.example.test/v1"}} =
             Http.client("ibge.listStates", @default, base_url: "https://api.example.test/v1/")
  end

  test "shaped gives the value, or the shape error it raises" do
    assert Http.shaped("f", fn -> 1 end) == {:ok, 1}

    assert {:error, %Error{kind: :upstream}} =
             Http.shaped("f", fn -> raise Error.new(:upstream, "f", "f: shape", "C-ERR-2") end)
  end

  test "json gives nil for text that is not JSON" do
    assert Http.json(~s({"a":1})) == %{"a" => 1}
    assert Http.json("not json") == nil
  end

  test "json reads a body with trailing whitespace" do
    assert Http.json("{\"a\":1}\n") == %{"a" => 1}
    assert Http.json("[1]\r\n\t ") == [1]
  end

  defp date_at(gregorian_seconds) do
    {{y, m, d}, {hh, mm, ss}} = :calendar.gregorian_seconds_to_datetime(gregorian_seconds)

    weekday = :calendar.day_of_the_week(y, m, d)
    day = Enum.at(~w(Mon Tue Wed Thu Fri Sat Sun), weekday - 1)
    month = Enum.at(~w(Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec), m - 1)

    text =
      :io_lib.format("~s, ~2..0B ~s ~4..0B ~2..0B:~2..0B:~2..0B GMT", [
        day,
        d,
        month,
        y,
        hh,
        mm,
        ss
      ])

    List.to_string(text)
  end
end
