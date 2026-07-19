# Lararium -- developer tasks. The engine is stdlib-only; no install required.

PYTHON ?= python3
export PYTHONPATH := src

.PHONY: test
test:  ## Run the Python test suite (engine + renderer).
	$(PYTHON) -m unittest discover -s tests -p 'test_*.py' -v

.PHONY: test-sh
test-sh:  ## Run the shell-glue tests (statusline/pet wrappers) via bats.
	bats tests/*.bats

.PHONY: check
check: test test-sh  ## Run everything.

.PHONY: help
help:
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| sort | awk 'BEGIN{FS=":.*?## "}{printf "  %-10s %s\n", $$1, $$2}'
