# Lean unit: the model (Brasil), the oracle executable and the conformance checks.
# Run from the repo root: nix develop .#lean -c make ci UNIT=lean
SHELL := bash
.SHELLFLAGS := -euo pipefail -c

# The Nix lean shell exports a GCC 15 libstdc++ (LD_LIBRARY_PATH, and /usr/lib via
# NIX_CFLAGS_LINK). Lean 4.35 needs GCC 16's, so both are cleared for this unit.
unexport LD_LIBRARY_PATH
export NIX_CFLAGS_LINK :=

# Words that let a proof hold without being proved, or compiled code differ from the model.
FORBIDDEN := sorry|admit|native_decide|axiom|opaque|implemented_by|extern|unsafe
ORACLE := .lake/build/bin/oracle
comma := ,
# Domains this model covers (comma list, as the runner takes them): descriptor parity, runner, fuzz.
# Parity drops a custom descriptor's `steps` (prose; the Lean definition is the executable meaning).
# CNH is not fuzzed: the contract interpreter cannot run custom descriptors.
DOMAINS := cpf,cnh,pis,renavam,cnpj,voterId
FUZZ_DOMAINS := cpf,pis,renavam,cnpj,voterId

lint: ## No sorry, added axiom or way around the kernel (the Lean linters run in every build: lakefile.toml)
	@if grep -rnwE '$(FORBIDDEN)' Brasil Brasil.lean Evidence Evidence.lean Oracle.lean; then echo "lint: found one of $(FORBIDDEN)"; exit 1; fi

test: ## Build the model, the proofs and the oracle
	lake build

oracle: ## Build the oracle executable (the differential job uses it)
	lake build oracle

conformance: ## Descriptor parity, runner and fuzz against the contract interpreter
	$(MAKE) oracle
	@for d in $(subst $(comma), ,$(DOMAINS)); do \
	  diff <(jq -S '[.rules[] | select(.descriptor != null) | {key: .id, value: (.descriptor | del(.steps))}] | from_entries' ../spec/domains/$$d/contract.json) \
	       <($(ORACLE) describe $$d | jq -S .) || { echo "descriptor parity failed: $$d"; exit 1; }; \
	  echo "descriptor parity ok: $$d"; \
	done
	cd .. && python3 -E -s -m tools.conformance.run proofs --domains $(DOMAINS)
	cd .. && python3 -E -s -m tools.conformance.fuzz proofs --domains $(FUZZ_DOMAINS) --n 10000

ci: lint test conformance ## All of the above, in order

.PHONY: lint test oracle conformance ci
