"""Holdout protection of the ACE review challenge: `make test-final` only.

Reads `benchmarks/ace_challenge_20260908.json`, which stays closed with
testX until Guille opens them for the final experiments.
"""


# pyright: strict

from typing import Any, cast

import obsolete.experiments.ace.ace_adaptation as ad  # noqa: E402
from tools.data.ace_review_benchmark import assert_training_allowed, load  # noqa: E402


def test_protection() -> None:
    assert_training_allowed(list(ad.POOLS["trainX"]))
    manifest = load()
    problem = next(iter(cast(dict[str, Any], manifest["problems"])))
    try:
        assert_training_allowed([problem])
    except ValueError:
        pass
    else:
        raise AssertionError("holdout must be rejected by training")


if __name__ == "__main__":
    test_protection()
    print("ACE holdout protection test passed")
