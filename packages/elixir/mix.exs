# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.MixProject do
  use Mix.Project

  def project do
    [
      app: :brasil_interface,
      version: "0.1.0",
      elixir: "~> 1.18",
      start_permanent: Mix.env() == :prod,
      deps: deps()
    ]
  end

  defp deps do
    [{:credo, "~> 1.7", only: [:dev, :test], runtime: false}]
  end
end
