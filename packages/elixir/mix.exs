# Copyright 2023-2026 Pietro Bondioli
defmodule BrasilInterface.MixProject do
  use Mix.Project

  def project do
    [
      app: :brasil_interface,
      version: "0.1.0",
      elixir: "~> 1.18",
      start_permanent: Mix.env() == :prod,
      deps: deps(),
      # The eval program of the conformance runner is not part of the library. Not published yet (docs/ci-security.md).
      package: [
        description:
          "Brazilian documents, municipalities, holidays, amounts in words, Pix codes and boletos, from one cited spec. Test data only for generate().",
        licenses: ["MIT"],
        # Hex's defaults (priv, CHANGELOG*, readme*, license*) are left out on purpose: there is no priv/ or changelog,
        # and the README, LICENSE and NOTICE are named here.
        files:
          ~w(lib .formatter.exs mix.exs README* LICENSE* NOTICE cbo.NOTICE.md banks.NOTICE.md),
        links: %{
          "GitHub" =>
            "https://github.com/brasil-interface/brasil-interface/tree/main/packages/elixir"
        },
        exclude_patterns: [~r"/brasil_interface/(eval\.ex|registry\.ex|registry/)", ~r"/mix/"]
      ],
      test_coverage: [summary: [threshold: 100]],
      docs: [main: "readme", extras: ["README.md"], source_ref: "main"],
      dialyzer: [
        flags: [:unmatched_returns, :error_handling, :extra_return, :missing_return, :underspecs],
        plt_core_path: "_build/plts",
        plt_local_path: "_build/plts",
        plt_add_apps: [:mix]
      ]
    ]
  end

  defp deps do
    [
      {:credo, "1.7.19", only: [:dev, :test], runtime: false},
      {:ex_doc, "~> 0.40.5", only: :dev, runtime: false},
      {:dialyxir, "1.4.9", only: [:dev, :test], runtime: false}
    ]
  end
end
