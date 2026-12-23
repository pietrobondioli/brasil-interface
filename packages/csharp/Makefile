# Unit csharp (BrasilInterface). From the repo root: nix develop .#csharp -c make ci UNIT=csharp
.DEFAULT_GOAL := help
SHELL := bash
.SHELLFLAGS := -euo pipefail -c

export DOTNET_CLI_TELEMETRY_OPTOUT := 1
export DOTNET_NOLOGO := 1
# The Nix shell inherits DOTNET_ROOT from the host, which can point at another SDK install.
unexport DOTNET_ROOT

ROOT := $(abspath ../..)
SLN := BrasilInterface.sln
TESTS := tests/BrasilInterface.Tests
EVAL := eval/BrasilInterface.Eval
APIS_TESTS := apis/tests/BrasilInterface.Apis.Tests
APIS_EVAL := apis/eval/BrasilInterface.Apis.Eval
GENERATED_CS := $(wildcard eval/BrasilInterface.Eval/*.g.cs apis/eval/BrasilInterface.Apis.Eval/*.g.cs) src/BrasilInterface/Data.g.cs src/BrasilInterface/MunicipalityMunicipalitiesData.g.cs

help: ## List targets
	@grep -hE '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-14s %s\n", $$1, $$2}'

restore: ## Restore exact NuGet packages from the committed lock files
	dotnet restore $(SLN) --locked-mode

fmt: ## dotnet format check (writes nothing); verifies *.g.cs whitespace explicitly
	dotnet format $(SLN) --verify-no-changes
	dotnet format whitespace $(SLN) --verify-no-changes --include-generated --include $(GENERATED_CS)

lint: ## Build every project with warnings as errors (analyzers at latest-all)
	dotnet build $(SLN) -c Release --no-restore -warnaserror

test: ## xUnit and every conformance case in process, 100% line and branch coverage of the library (coverlet, gated in the test project)
	dotnet test $(TESTS) -c Release --no-restore -p:CollectCoverage=true
	dotnet test $(APIS_TESTS) -c Release --no-restore -p:CollectCoverage=true

mutation: ## Stryker.NET over src/ and apis/src (nightly); writes mutation.json {"killed", "total"} summed over both for the ratchet
	dotnet tool restore
	dotnet stryker --config-file stryker-config.json --output reports/mutation
	dotnet stryker --config-file stryker-apis-config.json --output reports/mutation-apis
	python3 -I -c 'import glob, json; m = [x for p in ("reports/mutation", "reports/mutation-apis") for r in [json.load(open(glob.glob(p + "/**/mutation-report.json", recursive=True)[0]))] for f in r["files"].values() for x in f["mutants"] if x["status"] not in ("Ignored", "CompileError")]; json.dump({"killed": sum(x["status"] in ("Killed", "Timeout") for x in m), "total": len(m)}, open("mutation.json", "w"))'

conformance: ## Shared runner (every case) for core and apis, then fresh-oracle fuzz
	dotnet build $(EVAL) -c Release --no-restore -warnaserror
	dotnet build $(APIS_EVAL) -c Release --no-restore -warnaserror
	cd $(ROOT) && python3 -E -s -m tools.conformance.run $(CURDIR)
	cd $(ROOT) && python3 -E -s -m tools.conformance.run $(CURDIR)/apis
	cd $(ROOT) && python3 -E -s -m tools.conformance.fuzz $(CURDIR) --n 10000

pack: ## Pack the library as a nupkg; fail if it holds the CBO table without its notice (scripts/pack_check.py)
	tmp=$$(mktemp -d); trap 'rm -rf "$$tmp"' EXIT; dotnet pack src/BrasilInterface/BrasilInterface.csproj -c Release -p:IsPackable=true -o "$$tmp" && python3 -I $(ROOT)/scripts/pack_check.py "$$tmp"/*.nupkg

ci: restore fmt lint test conformance pack ## Everything CI runs for this unit

.PHONY: help restore fmt lint test mutation conformance pack ci
