defmodule BrasilInterface.Apis.ClientsTest do
  # The raising twins and the errors raised before any request: no test calls the live services.
  use ExUnit.Case, async: true

  alias BrasilInterface.Apis.Error
  alias BrasilInterface.Apis.Http
  alias BrasilInterface.Apis.Registry
  alias BrasilInterface.BcbSgs
  alias BrasilInterface.Ibge

  test "a raising twin raises the error of its function" do
    assert_raise Error, fn -> Ibge.list_states!(nope: 1) end
    assert_raise Error, fn -> Ibge.list_regions!(nope: 1) end
    assert_raise Error, fn -> Ibge.list_municipalities!("XX", []) end
    assert_raise Error, fn -> Ibge.get_municipality!("1", []) end
    assert_raise Error, fn -> Ibge.get_cnae!("1", []) end
    assert_raise Error, fn -> BcbSgs.get_series!(0, "2020-01-01", "2020-01-02", []) end
  end

  # Quadratic time would take minutes here.
  @tag timeout: 20_000
  test "a long run of spaces inside a value is read in linear time" do
    value = "x" <> String.duplicate(" ", 200_000) <> "x"
    assert {:error, %Error{field: "code"}} = Ibge.get_cnae(value)
    assert Http.retry_after(value) == nil
  end

  test "a call without options is checked before any request" do
    assert {:error, %Error{kind: :invalid_argument}} = Ibge.get_municipality("1")
    assert {:error, %Error{kind: :invalid_argument}} = Ibge.list_municipalities("XX")
    assert {:error, %Error{kind: :invalid_argument}} = Ibge.get_cnae("1")

    assert {:error, %Error{kind: :invalid_argument}} =
             BcbSgs.get_series(1, "2021-01-02", "2021-01-01")

    assert_raise Error, fn -> Ibge.get_cnae!("1") end
    assert_raise Error, fn -> Ibge.get_municipality!("1") end
    assert_raise Error, fn -> Ibge.list_municipalities!("XX") end
    assert_raise Error, fn -> BcbSgs.get_series!(0, "2020-01-01", "2020-01-02") end
  end

  test "options that are not a keyword list, and text that is not valid UTF-8, are invalid_argument" do
    for opts <- ["x", 1, nil, %{}, [1], [{"base_url", "x"}]] do
      assert {:error, %Error{kind: :invalid_argument}} = Ibge.list_states(opts)
    end

    assert_raise Error, fn -> Ibge.list_states!(nil) end
    assert {:error, %Error{kind: :invalid_input}} = Ibge.get_municipality(<<0xFF, 0xFE>>, [])

    assert {:error, %Error{kind: :invalid_argument}} =
             Ibge.list_municipalities(<<0xFF, 0xFE>>, [])

    assert {:error, %Error{kind: :invalid_argument}} =
             BcbSgs.get_series(nil, "2021-01-01", "2021-01-02", [])
  end

  test "an IBGE code that is not text or not UTF-8 is invalid_input, and one over 256 code points is invalid_argument (DEC-342, DEC-345)" do
    for value <- [nil, 1_234_567, <<0xFF>>, String.duplicate("1", 255) <> <<0xFF>>] do
      assert {:error, %Error{kind: :invalid_input, field: "code"}} =
               Ibge.get_municipality(value, [])

      assert {:error, %Error{kind: :invalid_input, field: "code"}} = Ibge.get_cnae(value, [])
    end

    assert {:error, %Error{kind: :invalid_argument, rule: "C-NORM-8"}} =
             Ibge.get_cnae(String.duplicate("1", 256) <> <<0xFF>>, [])
  end

  test "an unknown function id is :error, in every domain" do
    for id <- Registry.domains() do
      assert Registry.fetch("#{id}.nope") == :error
    end

    assert Registry.fetch("nope.listStates") == :error
  end

  test "the error carries kind, function and a message" do
    error =
      assert_raise Error, fn -> BcbSgs.get_series!(1, "2020-02-30", "2020-01-02", []) end

    assert error.kind == :invalid_input
    assert error.function == "bcbSgs.getSeries"
    assert Exception.message(error) =~ "not an ISO date"
  end

  test "unwrap! gives the value of a success and raises the error of a failure" do
    assert Error.unwrap!({:ok, 1}) == 1
    error = Error.new(:upstream, "f", "f: broken", "C-ERR-2", retry_after: 3)
    assert error.retry_after == 3
    assert_raise Error, fn -> Error.unwrap!({:error, error}) end
  end

  test "an error with no retry_after has none" do
    assert Error.new(:timeout, "f", "f: timeout", "C-ERR-2").retry_after == nil
  end

  test "the list of a date range that starts after it ends is invalid_argument" do
    assert {:error, %Error{kind: :invalid_argument}} =
             BcbSgs.get_series(1, "2021-01-02", "2021-01-01", [])
  end
end
