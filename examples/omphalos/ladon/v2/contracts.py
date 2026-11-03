"""Immutable experiment contracts and explicitly typed usage accounting."""

from dataclasses import asdict, dataclass, field
import math
from typing import Any, Literal, cast

from . import PROTOCOL
from .artifacts import digest

Backend = Literal["codex_chatgpt", "responses_api"]

# Frozen in runtime_identity for new trials. This is an admission reserve,
# not a claim that every provider request finishes within sixty seconds.
TIME_ADMISSION_RESERVE_SECONDS = 60.0
LOGIN_READINESS_SECONDS = 30.0
LOGIN_READINESS_ATTEMPTS = 2


class TimeBudgetExhausted(Exception):
    """The registered cell clock or request admission reserve was exhausted."""


class ControlledStop(TimeBudgetExhausted):
    """Generation stopped with a full receipt; no action was delivered."""


@dataclass(frozen=True)
class Usage:
    input_tokens: int
    cached_input_tokens: int
    output_tokens: int
    reasoning_tokens: int = 0

    def __post_init__(self) -> None:
        if any(type(v) is not int or v < 0 for v in asdict(self).values()):
            raise ValueError("Usage counts must be nonnegative integers")
        if self.cached_input_tokens > self.input_tokens:
            raise ValueError("Cached input exceeds total input")
        if self.reasoning_tokens > self.output_tokens:
            raise ValueError("Reasoning is a subset of output tokens")


@dataclass(frozen=True)
class Tariff:
    model: str
    date: str
    input_per_million: float
    cached_per_million: float
    output_per_million: float

    def __post_init__(self) -> None:
        for name in (
            "input_per_million",
            "cached_per_million",
            "output_per_million",
        ):
            object.__setattr__(self, name, float(getattr(self, name)))
        if any(
            not math.isfinite(v) or v < 0
            for v in (
                self.input_per_million,
                self.cached_per_million,
                self.output_per_million,
            )
        ):
            raise ValueError("Invalid tariff")

    def price(self, usage: Usage) -> float:
        return (
            (usage.input_tokens - usage.cached_input_tokens)
            * self.input_per_million
            + usage.cached_input_tokens * self.cached_per_million
            + usage.output_tokens * self.output_per_million
        ) / 1_000_000


@dataclass(frozen=True)
class Cell:
    problem: str
    replicate: int
    arm: str
    partition: Literal["train", "validation", "smoke", "qualification"]

    @property
    def key(self) -> str:
        return digest(asdict(self))


@dataclass(frozen=True)
class TrialSpec:
    campaign: str
    backend: Backend
    model: str
    effort: str
    cells: tuple[Cell, ...]
    source_manifest: dict[str, str]
    families: dict[str, str]
    tariff: Tariff
    arm_manifests: dict[str, dict[str, str]] = field(
        default_factory=dict[str, dict[str, str]]
    )
    role: Literal["solver", "researcher"] = "solver"
    runtime_identity: dict[str, str] = field(default_factory=dict[str, str])
    max_decisions: int = 32
    cell_seconds: float = 600
    normalized_stop: float = 0.10
    api_ceiling: float = 25.0
    max_attempts: int = 1
    alpha: float = 0.10
    protocol: str = PROTOCOL

    def __post_init__(self) -> None:
        if not self.cells or len({c.key for c in self.cells}) != len(
            self.cells
        ):
            raise ValueError("Expected cells must be nonempty and unique")
        if self.backend not in ("codex_chatgpt", "responses_api"):
            raise ValueError("Unknown inference backend")
        if self.tariff.model != self.model or self.protocol not in (
            PROTOCOL,
            "ladon-v2.2",
            "ladon-v2.3",
            "ladon-v2.4",
        ):
            raise ValueError("Model or protocol mismatch")
        if self.max_decisions < 1 or self.max_attempts < 1:
            raise ValueError("Invalid attempt/decision limit")
        for value in (
            self.cell_seconds,
            self.normalized_stop,
            self.api_ceiling,
        ):
            if not math.isfinite(value) or value <= 0:
                raise ValueError("Limits must be finite and positive")
        for name in (
            "cell_seconds",
            "normalized_stop",
            "api_ceiling",
            "alpha",
        ):
            object.__setattr__(self, name, float(getattr(self, name)))
        if self.alpha != 0.10:
            raise ValueError("v2 protocol requires alpha=0.10")
        if any(c.problem not in self.families for c in self.cells):
            raise ValueError("Missing family assignment")
        if any(c.replicate < 0 or not c.arm for c in self.cells):
            raise ValueError("Invalid cell")

    @property
    def identity(self) -> str:
        return digest(asdict(self))


@dataclass(frozen=True)
class StudyTrialSpec(TrialSpec):
    """New fields never enter the canonical serialization of old trials."""

    protocol: str = "ladon-v2.2"
    process_lifetime: Literal["per_request", "per_attempt"] = "per_request"
    settlement_grace_seconds: float = 60.0
    study_root: str = ""
    study_identity: str = ""

    def __post_init__(self) -> None:
        super().__post_init__()
        if type(self) is StudyTrialSpec and self.protocol != "ladon-v2.2":
            raise ValueError("Version 3 requires OutputTrialSpec")
        if (
            self.protocol not in ("ladon-v2.2", "ladon-v2.3", "ladon-v2.4")
            or self.backend != "codex_chatgpt"
        ):
            raise ValueError("The new study is login-only")
        if self.process_lifetime not in ("per_request", "per_attempt"):
            raise ValueError("Invalid process lifetime")
        if self.settlement_grace_seconds != 60:
            raise ValueError("The registered settlement allowance is 60s")
        object.__setattr__(self, "settlement_grace_seconds", 60.0)
        if not self.study_root or not self.study_identity:
            raise ValueError("A study trial requires its shared allowance")


@dataclass(frozen=True)
class OutputTrialSpec(StudyTrialSpec):
    protocol: str = "ladon-v2.3"
    action_contract: str = "typed-actions-1"
    output_control: str = "output-control-1"

    def __post_init__(self) -> None:
        super().__post_init__()
        if type(self) is OutputTrialSpec and self.protocol != "ladon-v2.3":
            raise ValueError("Version 4 requires ConcurrentTrialSpec")
        if self.action_contract not in (
            ("typed-actions-1", "typed-actions-2", "typed-actions-3")
            if self.protocol == "ladon-v2.4"
            else ("typed-actions-1",)
        ) or (
            self.protocol != "ladon-v2.4"
            and (
                self.protocol != "ladon-v2.3"
                or self.output_control
                not in (
                    "output-control-1",
                    "output-control-2",
                )
            )
        ):
            raise ValueError("Unknown output contract")
        if self.process_lifetime != "per_request":
            raise ValueError("Output repair preserves per-request processes")


@dataclass(frozen=True)
class ConcurrentTrialSpec(OutputTrialSpec):
    """Explicit ownership and terminal-failure policy, never inferred for v3."""

    protocol: str = "ladon-v2.4"
    output_control: str = "output-control-3"
    action_contract: str = "typed-actions-2"
    execution_profile: str = "owned-workers-1"

    def __post_init__(self) -> None:
        super().__post_init__()
        if (self.protocol, self.output_control, self.execution_profile) != (
            "ladon-v2.4",
            "output-control-3",
            "owned-workers-1",
        ):
            raise ValueError("Unknown concurrent execution contract")


def decode_spec(value: object) -> TrialSpec:
    from delphyne.utils.typing import pydantic_load

    if not isinstance(value, dict):
        raise ValueError("Invalid trial registration")
    value = cast(dict[str, Any], value)
    return pydantic_load(
        ConcurrentTrialSpec
        if value.get("protocol") == "ladon-v2.4"
        else OutputTrialSpec
        if value.get("protocol") == "ladon-v2.3"
        else StudyTrialSpec
        if value.get("protocol") == "ladon-v2.2"
        else TrialSpec,
        value,
    )
