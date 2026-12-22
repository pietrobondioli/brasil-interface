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

  def test_a_point_reads_the_date_in_iso_form
    point = BrasilInterface::BcbSgs.send(:point_of, "bcbSgs.getSeries", {"data" => "31/03/2024", "valor" => "-0.5"})

    assert_equal ["2024-03-31", "-0.5"], [point.date, point.value]
  end
end
