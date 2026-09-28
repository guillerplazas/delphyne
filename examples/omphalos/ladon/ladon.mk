# Shared by Claude Code and Codex. Historical measurements are untouched.
.PHONY: ladon-test ladon-preflight ladon-selftest ladon-status ladon-report
.PHONY: ladon-v2 ladon-night ladon-resume ladon-dry ladon-partition
.PHONY: sweep-x-ladon summary-x-ladon

test-unit: ladon-test

# Explicit suite: no eager X-partition loader.
ladon-test:
	python -m pytest -q tests/test_ladon_v2.py tests/test_campaign_budget.py
	python -m pytest -q ladon/test_ladon.py -k 'not partition_and_bench and not arm_template_renders_and_runs and not pair_archived_baseline_with_itself and not expected_seconds_on_archived_baseline'

ladon-preflight:
	python -m ladon.v2 preflight

ladon-selftest: ladon-test ladon-preflight

# make ladon-v2 LADON_ARGS='prepare pilot-login'
# make ladon-v2 LADON_ARGS='pilot pilot-login --through qualification'
ladon-v2:
	python -m ladon.v2 $(LADON_ARGS)

ladon-status:
	python -m $(if $(LADON_CAMPAIGN),ladon.v2,ladon.cli) status $(LADON_CAMPAIGN) $(LADON_ARGS)

ladon-report:
	python -m $(if $(LADON_CAMPAIGN),ladon.v2,ladon.cli) report $(LADON_CAMPAIGN) $(LADON_ARGS)

ladon-night ladon-resume ladon-dry ladon-partition sweep-x-ladon summary-x-ladon:
	$(error Legacy execution is retired; use 'make ladon-v2 LADON_ARGS="--help"' and ladon/v2/README.md)
