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
      # The eval program of the conformance runner is not part of the library. Not published yet (docs/ci-security.md).
      package: [
        description:
          "Network clients for Brazilian public data: the BCB SGS series and the IBGE localities and CNAE. Separate from the BrasilInterface validators.",
        licenses: ["MIT"],
        # Hex's defaults would leave out NOTICE, so the files are named here, as in the core package.
        files: ~w(lib .formatter.exs mix.exs README* LICENSE* NOTICE),
        links: %{
          "GitHub" =>
            "https://github.com/brasil-interface/brasil-interface/tree/main/packages/elixir/apis"
        },
        exclude_patterns: [~r"/apis/(eval\.ex|registry\.ex|registry/)", ~r"/mix/"]
      ],
      test_coverage: [summary: [threshold: 100]],
      docs: [main: "readme", extras: ["README.md"], source_ref: "main"],
      dialyzer: [
        flags: [:unmatched_returns, :error_handling, :extra_return, :missing_return, :underspecs],
        # The core base (Erlang and Elixir apps) is the one core builds: both projects read it from there.
        plt_core_path: "../_build/plts",
        plt_local_path: "_build/plts",
        plt_add_apps: [:mix, :ssl]
      ]
    ]
  end

  def application do
    [extra_applications: [:ssl]]
  end

  defp deps do
    [
      {:mint, "~> 1.12 and >= 1.12.1"},
      {:credo, "1.7.19", only: [:dev, :test], runtime: false},
      {:ex_doc, "~> 0.40.5", only: :dev, runtime: false},
      {:dialyxir, "1.4.9", only: [:dev, :test], runtime: false}
    ]
  end
end
