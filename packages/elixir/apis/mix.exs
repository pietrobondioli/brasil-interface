# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.Apis.MixProject do
  use Mix.Project

  def project do
    [
      app: :brasil_interface_apis,
      version: "0.1.0",
      elixir: "~> 1.18",
      start_permanent: Mix.env() == :prod,
      deps: deps(),
      test_coverage: [summary: [threshold: 100]],
      dialyzer: [
        flags: [:unmatched_returns, :error_handling, :extra_return, :missing_return, :underspecs],
        plt_core_path: "_build/plts",
        plt_add_apps: [:mix, :inets, :ssl]
      ]
    ]
  end

  def application do
    [extra_applications: [:inets, :ssl]]
  end

  defp deps do
    [
      {:credo, "1.7.19", only: [:dev, :test], runtime: false},
      {:dialyxir, "1.4.9", only: [:dev, :test], runtime: false}
    ]
  end
end
