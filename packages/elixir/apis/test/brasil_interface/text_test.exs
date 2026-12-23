defmodule BrasilInterface.Apis.TextTest do
  use ExUnit.Case, async: true

  alias BrasilInterface.Apis.Text

  test "the cap counts code points before trim, and a value that is not text is not over it" do
    at_cap = String.duplicate("\u3000", 256)
    over_cap = String.duplicate("\u3000", 257)
    # 256 emoji are 256 code points, but 512 UTF-16 units and 1024 bytes
    emoji = String.duplicate("😀", 256)

    assert Text.over_cap?(at_cap) == false
    assert Text.over_cap?(over_cap) == true
    assert Text.over_cap?(emoji) == false
    assert Text.over_cap?(nil) == false
  end
end
