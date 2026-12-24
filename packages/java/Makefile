# Unit java (core and apis, Java 21, Maven). From the repo root:
#   nix develop .#java -c make ci UNIT=java
.DEFAULT_GOAL := help
SHELL := bash
.SHELLFLAGS := -euo pipefail -c

ROOT := ../..
MVN := mvn -q -B

help: ## List targets
	@grep -hE '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-14s %s\n", $$1, $$2}'

fmt: ## Spotless check with google-java-format (writes nothing)
	$(MVN) com.diffplug.spotless:spotless-maven-plugin:check
	cd apis && $(MVN) com.diffplug.spotless:spotless-maven-plugin:check

lint: ## Compile with -Werror, Error Prone and NullAway; Checkstyle, PMD and javadoc doclint fail the build; enforcer runs in validate
	$(MVN) test-compile checkstyle:check pmd:check javadoc:javadoc
	cd apis && $(MVN) test-compile checkstyle:check pmd:check javadoc:javadoc

test: ## JUnit 5 tests (every spec case too), then 100% line and branch coverage on src/main (JaCoCo)
	$(MVN) test jacoco:report jacoco:check
	cd apis && $(MVN) test jacoco:report jacoco:check

conformance: ## Shared runner (every case) for core and apis, then fresh-oracle fuzz for core
	$(MVN) test-compile
	cd apis && $(MVN) test-compile
	cd $(ROOT) && python3 -E -s -m tools.conformance.run packages/java
	cd $(ROOT) && python3 -E -s -m tools.conformance.run packages/java/apis
	cd $(ROOT) && python3 -E -s -m tools.conformance.fuzz packages/java --n 10000

mutation: ## PIT over src/main of core and apis with the JUnit 5 tests; writes mutation.json {"killed", "total"} summed over both for the ratchet
	$(MVN) test-compile org.pitest:pitest-maven:mutationCoverage
	cd apis && $(MVN) test-compile org.pitest:pitest-maven:mutationCoverage
	grep -ho "status='[A-Z_]*'" target/pit-reports/mutations.xml apis/target/pit-reports/mutations.xml | sed "s/status='\(.*\)'/\1/" | \
	jq -Rs 'split("\n") | map(select(. != "")) | map(select(. != "NON_VIABLE" and . != "RUN_ERROR")) | {killed: map(select(. == "KILLED" or . == "TIMED_OUT")) | length, total: length}' > mutation.json

# The javadoc jar is HTML only and carries no notice, so pack skips it; the main and sources jars are checked.
pack: ## Package core as Maven does; fail if a jar holds the CBO table without its notice (scripts/pack_check.py)
	$(MVN) package -DskipTests
	for jar in target/*.jar; do case "$$jar" in *-javadoc.jar) continue ;; esac; python3 -I $(ROOT)/scripts/pack_check.py "$$jar" || exit 1; done

ci: fmt lint test conformance pack ## Everything CI runs for this unit

.PHONY: help fmt lint test conformance mutation pack ci
