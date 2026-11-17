# Shared by Claude Code and Codex. Historical measurements are untouched.
.PHONY: ladon-test ladon-preflight ladon-selftest ladon-status ladon-report
.PHONY: ladon-v2 ladon-night ladon-resume ladon-dry ladon-partition
.PHONY: sweep-x-ladon summary-x-ladon

test-unit: ladon-test

# Explicit suite: no eager X-partition loader.
ladon-test:
	python -c 'from runtime.development_only import install; install(); import pytest; raise SystemExit(pytest.main(["-q", "tests/test_ladon_night.py", "tests/test_ladon_night_recovery.py", "tests/test_ladon_deadline_repair.py", "tests/test_ladon_input_limit.py", "tests/test_ladon_execution_extension.py", "tests/test_ladon_retry_repair.py", "tests/test_ladon_night_reporting.py"]))'
	python -c 'from runtime.development_only import install; install(); import pytest; raise SystemExit(pytest.main(["-q", "tests/test_ladon_concurrent.py", "tests/test_ladon_cycles.py"]))'
	python -c 'from runtime.development_only import install; install(); import pytest; raise SystemExit(pytest.main(["-q", "tests/test_ladon_v2.py", "tests/test_ladon_isolation.py", "tests/test_ladon_pilot.py", "tests/test_ladon_cohort.py", "tests/test_ladon_time_budget.py", "tests/test_ladon_study.py", "tests/test_ladon_task_gates.py", "tests/test_ladon_provider_payload.py", "tests/test_ladon_mechanism_report.py", "tests/test_ladon_readiness.py", "tests/test_ladon_output_control.py", "tests/test_ladon_continuation.py", "tests/test_ladon_resume.py", "tests/test_ladon_research_resume.py", "tests/test_ladon_solver_censoring.py", "tests/test_ladon_development_report.py", "tests/test_campaign_budget.py"]))'
	python -c 'from runtime.development_only import install; install(); import pytest; raise SystemExit(pytest.main(["-q", "ladon/test_ladon.py", "-k", "not partition_and_bench and not arm_template_renders_and_runs and not pair_archived_baseline_with_itself and not expected_seconds_on_archived_baseline"]))'

ladon-preflight:
	python -m ladon.v2 preflight

ladon-selftest: ladon-test ladon-preflight

# make ladon-v2 LADON_ARGS='prepare pilot-login'
# make ladon-v2 LADON_ARGS='pilot pilot-login --through qualification'
ladon-v2:
	python -m ladon.v2 $(LADON_ARGS)

# Read-only views. Both run under the testX guard (tools/maintenance/guarded.py):
# neither the legacy CLI nor v2 can open testX or import the eager X loader.
ladon-status:
	python -m tools.maintenance.guarded -m $(if $(LADON_CAMPAIGN),ladon.v2,ladon.cli) status $(LADON_CAMPAIGN) $(LADON_ARGS)

ladon-report:
	python -m tools.maintenance.guarded -m $(if $(LADON_CAMPAIGN),ladon.v2,ladon.cli) report $(LADON_CAMPAIGN) $(LADON_ARGS)

ladon-night ladon-resume ladon-dry ladon-partition sweep-x-ladon summary-x-ladon:
	$(error Legacy execution is retired; use 'make ladon-v2 LADON_ARGS="--help"' and ladon/v2/README.md)
