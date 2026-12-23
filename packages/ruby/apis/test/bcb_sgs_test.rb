# frozen_string_literal: true

require "test_helper"
require_relative "support"
require "brasil_interface/apis"

# The BCB SGS client: the default address, and the reply shapes that the replay fixtures do not give.
class ApisBcbSgsTest < Minitest::Test
  include ApisSupport

  def test_the_default_base_url_and_the_brazilian_dates_are_sent
    requests = with_reply(ok("[]")) do |seen|
      assert_empty BrasilInterface::BcbSgs.get_series(433, "2024-01-01", "2024-03-31")
      seen
    end

    assert_equal ["https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?formato=json&dataInicial=01/01/2024&dataFinal=31/03/2024"], requests
  end

  def test_a_point_that_is_not_an_object_or_has_no_text_date_is_upstream
    [5, {"data" => 5, "valor" => "1"}, {"data" => "01/01/2024"}, {"data" => "01/01/2024", "valor" => 1}].each do |item|
      error = assert_raises(BrasilInterface::ApiError) { BrasilInterface::BcbSgs.send(:point_of, "bcbSgs.getSeries", item) }
      assert_equal :upstream, error.kind
    end
  end

  def test_selic_is_series_eleven
    requests = with_reply(ok("[]")) do |seen|
      assert_empty BrasilInterface::BcbSgs.selic("2024-01-01", "2024-03-31")
      seen
    end

    assert_equal ["https://api.bcb.gov.br/dados/serie/bcdata.sgs.11/dados?formato=json&dataInicial=01/01/2024&dataFinal=31/03/2024"], requests
  end

  def test_a_selic_error_names_selic
    error = assert_raises(BrasilInterface::ApiError) { BrasilInterface::BcbSgs.selic("2024-02-30", "2024-03-31") }

    assert_equal [:invalid_input, "bcbSgs.selic", "bcbSgs.R2"], [error.kind, error.function, error.rule]
  end

  def test_ipca_is_series_433
    requests = with_reply(ok("[]")) do |seen|
      assert_empty BrasilInterface::BcbSgs.ipca("2024-01-01", "2024-03-31")
      seen
    end

    assert_equal ["https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?formato=json&dataInicial=01/01/2024&dataFinal=31/03/2024"], requests
  end

  def test_an_ipca_error_names_ipca
    error = assert_raises(BrasilInterface::ApiError) { BrasilInterface::BcbSgs.ipca("2024-02-30", "2024-03-31") }

    assert_equal [:invalid_input, "bcbSgs.ipca", "bcbSgs.R2"], [error.kind, error.function, error.rule]
  end

  def test_cdi_is_series_twelve
    requests = with_reply(ok("[]")) do |seen|
      assert_empty BrasilInterface::BcbSgs.cdi("2024-01-01", "2024-03-31")
      seen
    end

    assert_equal ["https://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados?formato=json&dataInicial=01/01/2024&dataFinal=31/03/2024"], requests
  end

  def test_a_cdi_error_names_cdi
    error = assert_raises(BrasilInterface::ApiError) { BrasilInterface::BcbSgs.cdi("2024-02-30", "2024-03-31") }

    assert_equal [:invalid_input, "bcbSgs.cdi", "bcbSgs.R2"], [error.kind, error.function, error.rule]
  end

  def test_a_point_reads_the_date_in_iso_form
    point = BrasilInterface::BcbSgs.send(:point_of, "bcbSgs.getSeries", {"data" => "31/03/2024", "valor" => "-0.5"})

    assert_equal ["2024-03-31", "-0.5"], [point.date, point.value]
  end
end
