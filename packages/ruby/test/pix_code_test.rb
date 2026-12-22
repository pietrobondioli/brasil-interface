# frozen_string_literal: true

require "test_helper"

class PixCodeTest < Minitest::Test
  PixCode = BrasilInterface::PixCode

  def test_a_template_field_with_a_bad_layout_is_not_a_pix_code
    body = PixCode.build(PixCode::PixCodeInput.new(pix_key: "a@b.co", merchant_name: "Loja", merchant_city: "Recife",
      amount: nil, txid: "ABC", description: nil))[0...-4].sub("6207" + "0503ABC", "6203abc")
    payload = body + PixCode.send(:crc16, body)

    refute PixCode.valid?(payload)
    assert_raises(BrasilInterface::Error) { PixCode.get_info(payload) }
  end
end
