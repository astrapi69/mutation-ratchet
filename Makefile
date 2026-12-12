# Makefile for mutation-ratchet
#
# Runs all relevant commands of this project from the console.
#
#   make            show this help
#   make test       run every test (Java core + plugins, Python script)
#   make check      run every check (tests, spotless formatting, javadoc)
#   make build      full Gradle build
#   make fmt        apply spotless formatting
#   make fmt-check  verify spotless formatting
#   make clean      clean all build outputs
#   make core       run core tests only
#   make maven      run maven plugin tests only
#   make gradle     run gradle plugin tests only
#   make python     run python script tests only
#   make javadoc    build javadoc

.PHONY: help test check build fmt fmt-check clean core maven gradle python javadoc

GRADLEW := ./gradlew
PYTEST := python3 -m pytest

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-16s\033[0m %s\n", $$1, $$2}'

test: core maven gradle python ## Run every test suite (Java core, maven plugin, gradle plugin, python)

check: ## Run every check (tests, spotless formatting, javadoc)
	$(GRADLEW) check --warning-mode all

build: ## Full Gradle build
	$(GRADLEW) build --warning-mode all

fmt: ## Apply spotless formatting to all source files
	$(GRADLEW) spotlessApply

fmt-check: ## Verify spotless formatting (fails on violations)
	$(GRADLEW) spotlessCheck --warning-mode all

clean: ## Clean all build outputs
	$(GRADLEW) clean

core: ## Run mutation-ratchet-core tests only
	$(GRADLEW) :mutation-ratchet-core:test

maven: ## Run mutation-ratchet-maven-plugin tests only
	$(GRADLEW) :mutation-ratchet-maven-plugin:test

gradle: ## Run mutation-ratchet-gradle-plugin tests only
	$(GRADLEW) :mutation-ratchet-gradle-plugin:test

python: ## Run python script tests only
	$(PYTEST) tests/test_mutation_ratchet.py

javadoc: ## Build javadoc for all modules
	$(GRADLEW) javadoc
