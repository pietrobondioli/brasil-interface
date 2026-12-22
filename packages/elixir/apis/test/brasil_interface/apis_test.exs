# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.ApisTest do
  use ExUnit.Case, async: true

  test "spec_version/0 names the spec this package implements" do
    assert BrasilInterface.Apis.spec_version() == "0.1.0"
  end
end
