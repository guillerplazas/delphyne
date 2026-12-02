"""
Offline checks of the solver for fresh runs
(`experiments/fresh/solver.py`).

Replies are scripted and the verifier is patched: no model call, no
prover call. What is checked: the prompts are the recorded ones, a proof
sent with a tool call is checked, a cut-off reply is reported as cut
off, feedback is bounded, and no model is built without a ledger.
"""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock, patch

import delphyne as dp
import pytest
from delphyne.stdlib.environments import DataManager, TemplatesManager
from delphyne.stdlib.mock import fixed_oracle
from delphyne.stdlib.models import (
    LLMOutput,
    LLMRequest,
    LLMResponse,
    ModelPricing,
    SystemMessage,
)
from openai.types.responses import ResponseUsage

import runtime.pytanque_utils as pt
import runtime.skills as sk
from obsolete.experiments.ace_independent_audit.solver import AuditPlainProof
from experiments.fresh import solver as fs
from prove_ace import ProposeProofScriptACE
from runtime import proof_blocks as pb
from runtime.campaign_budget import (
    CampaignResponsesModel,
    Ledger,
    alnum9_call_ids,
    limit_tool_calls,
    reasoning_only_cut_off,
)
from runtime.interaction import REJECTED_WITH_TOOLS
from runtime.paths import OMPHALOS_ROOT

PROBLEM = next(
    line
    for line in (OMPHALOS_ROOT / "benchmarks/trainX.txt")
    .read_text()
    .splitlines()
    if line and not line.startswith("#")
)
THEOREM = Path(PROBLEM).stem
SKILL = dp.ToolCall("ReadSkill", {"skill_name": "tactics"})
REJECTED = pt.Feedback(
    False,
    1,
    "lia.",
    "Cannot find witness.",
    ["n : nat\n|- n = 0"],
    ["intros."],
)
ACCEPTED = pt.Feedback(True, proof_so_far=["intros.", "lia."], finished=True)


def _proof(body: str) -> str:
    return f"Here is the proof.\n```rocq\n{body}\n```"


@dataclass
class Run:
    proofs: list[str]
    queries: list[Any]
    checks: list[list[str]]
    """Scripts the verifier was asked to check, in order."""
    skills: list[str]
    """Skills the tool handler read, in order."""
    requests: int


def _run(
    answers: list[dp.Answer],
    verdicts: list[pt.Feedback],
    assisted: bool = False,
    requests: int = 8,
) -> Run:
    """Run the solver on scripted replies and verdicts."""
    run = Run([], [], [], [], 0)
    remaining = list(answers)

    def oracle(query: dp.AbstractQuery[Any]) -> Iterable[dp.Answer]:
        run.queries.append(query)
        yield remaining.pop(0)

    def check(
        file: str, theorem: str, tactics: list[str], **_: Any
    ) -> pt.Feedback:
        run.checks.append(tactics)
        return verdicts[len(run.checks) - 1]

    def read_skill(name: str) -> str:
        run.skills.append(name)
        return "SKILL TEXT"

    env = dp.PolicyEnv(
        object_loader=dp.ObjectLoader.trivial(),
        prompt_dirs=(),
        demonstration_files=(),
        data_dirs=(),
    )
    with (
        patch.object(pt, "check", side_effect=check),
        patch.object(sk, "read_skill", read_skill),
    ):
        stream = fs.fresh_solver(
            PROBLEM, THEOREM, assisted=assisted
        ).run_toplevel(env, dp.dfs() & fixed_oracle(oracle))
        values, spent = stream.collect(
            budget=dp.BudgetLimit({dp.NUM_REQUESTS: requests}), num_generated=1
        )
    run.proofs = [v.tracked.value for v in values]
    run.requests = int(spent[dp.NUM_REQUESTS])
    return run


#####
##### Prompts
#####


RECORDED_TEMPLATES = "obsolete/experiments/ace_independent_audit/templates"
"""Where the recorded baseline's templates lie. The fresh solver does not
read them: only this comparison does."""


def _render(query: Any, kind: str, **extra: Any) -> str:
    templates = TemplatesManager(
        [OMPHALOS_ROOT / d for d in (*fs.PROMPT_DIRS, RECORDED_TEMPLATES)],
        DataManager([]),
    )
    return templates.prompt(
        query_name=query.query_name(),
        prompt_kind=kind,
        template_args=dict(query=query, **extra),
    )


@pytest.mark.parametrize(
    ("fresh", "recorded"),
    [
        (fs.FreshPlainProof, AuditPlainProof),
        (fs.FreshAssistedProof, ProposeProofScriptACE),
    ],
)
def test_prompts_are_the_recorded_ones(
    fresh: Callable[..., Any], recorded: Callable[..., Any]
) -> None:
    spec = pt.parse_problem(PROBLEM, True)
    skills = sk.list_skills()
    for playbook in ("", "- rule one"):
        new = fresh(spec, skills, "core", 32, (), playbook, 2)
        old = recorded(spec, skills, "core", 32, (), playbook, 2)
        for kind in ("system", "instance"):
            assert _render(new, kind) == _render(old, kind)
        for label, feedback in (
            ("feedback", REJECTED),
            ("incomplete", REJECTED),
        ):
            message = dp.FeedbackMessage("feedback", label, None, feedback)
            assert _render(new, "feedback", feedback=message) == _render(
                old, "feedback", feedback=message
            )
        assert new.advertised_tools() == old.advertised_tools()
        assert new.parser().formatting == old.parser().formatting


def test_baseline_prompt_says_the_checker_completes_nothing() -> None:
    spec = pt.parse_problem(PROBLEM, True)
    plain = _render(fs.FreshPlainProof(spec, {}, "core", 32), "system")
    assisted = _render(fs.FreshAssistedProof(spec, {}, "core", 32), "system")
    assert "It never supplies tactics or completes" in plain
    assert "It never supplies tactics or completes" not in assisted


#####
##### The conversation loop
#####


def test_plain_proposal_is_checked_and_accepted() -> None:
    run = _run([dp.Answer(None, _proof("intros.\nlia."))], [ACCEPTED])
    assert run.proofs == ["intros.\nlia.\n"]
    assert run.checks == [["intros.", "lia."]]
    assert run.requests == 1 and len(run.queries) == 1
    assert isinstance(run.queries[0], fs.FreshPlainProof)


def test_rejected_proposal_becomes_feedback() -> None:
    run = _run(
        [
            dp.Answer(None, _proof("intros.\nlia.")),
            dp.Answer(None, _proof("intros.\nnia.")),
        ],
        [REJECTED, ACCEPTED],
    )
    assert run.proofs == ["intros.\nnia.\n"] and run.requests == 2
    prefix = run.queries[1].prefix
    assert [type(m) for m in prefix] == [dp.OracleMessage, dp.FeedbackMessage]
    assert prefix[1].label == "feedback"


def test_proof_sent_with_a_tool_call_is_accepted_without_running_the_tool() -> (
    None
):
    run = _run(
        [dp.Answer(None, _proof("intros.\nlia."), (SKILL,))], [ACCEPTED]
    )
    assert run.proofs == ["intros.\nlia.\n"]
    assert run.checks == [["intros.", "lia."]] and run.requests == 1
    assert run.skills == []


def test_rejected_proof_sent_with_a_tool_call_reaches_the_model() -> None:
    run = _run(
        [
            dp.Answer(None, _proof("intros.\nlia."), (SKILL,)),
            dp.Answer(None, _proof("intros.\nnia.")),
        ],
        [REJECTED, ACCEPTED],
    )
    assert run.proofs == ["intros.\nnia.\n"] and run.requests == 2
    assert len(run.checks) == 2
    assert run.skills == ["tactics"]
    prefix = run.queries[1].prefix
    # Every tool call is answered, and nothing follows the tool result.
    assert [type(m) for m in prefix] == [dp.OracleMessage, dp.ToolResult]
    result = prefix[1].result
    assert result.startswith("SKILL TEXT")
    assert REJECTED_WITH_TOOLS in result
    assert "Cannot find witness." in result
    assert "Failing tactic" in result and "`lia.`" in result
    assert result.endswith(
        fs.describe_rejection(
            dp.Error(label="feedback", meta=REJECTED), assisted=False
        )
    )


def test_rejection_goes_to_the_last_of_several_tool_calls() -> None:
    other = dp.ToolCall("ReadSkill", {"skill_name": "lemmas"})
    run = _run(
        [
            dp.Answer(None, _proof("lia."), (SKILL, other)),
            dp.Answer(None, _proof("nia.")),
        ],
        [REJECTED, ACCEPTED],
    )
    first, second = run.queries[1].prefix[1:]
    assert first.result == "SKILL TEXT"
    assert REJECTED_WITH_TOOLS in second.result
    assert (first.call, second.call) == (SKILL, other)
    assert run.skills == ["tactics", "lemmas"]


def test_tool_call_without_a_proof_is_a_plain_tool_round() -> None:
    run = _run(
        [
            dp.Answer(None, "Let me read the skill first.", (SKILL,)),
            dp.Answer(None, _proof("lia.")),
        ],
        [ACCEPTED],
    )
    assert run.proofs == ["lia.\n"] and run.requests == 2
    assert run.checks == [["lia."]]
    assert run.queries[1].prefix[1].result == "SKILL TEXT"


def test_cut_off_proof_sent_with_a_tool_call_is_not_checked() -> None:
    run = _run(
        [
            dp.Answer(None, "Plan:\n```rocq\nintros.\nlia", (SKILL,)),
            dp.Answer(None, _proof("lia.")),
        ],
        [ACCEPTED],
    )
    assert run.checks == [["lia."]]
    assert run.queries[1].prefix[1].result == "SKILL TEXT"


def test_cut_off_reply_is_reported_and_not_checked() -> None:
    cut = _proof("intros.") + "\nBetter:\n```rocq\nintros.\nlia"
    run = _run(
        [dp.Answer(None, cut), dp.Answer(None, _proof("lia."))], [ACCEPTED]
    )
    assert run.proofs == ["lia.\n"] and run.requests == 2
    assert run.checks == [["lia."]]
    feedback = run.queries[1].prefix[1]
    assert isinstance(feedback, dp.FeedbackMessage)
    assert feedback.description == pb.CUT_OFF


def test_refused_proof_is_reported_as_refused() -> None:
    refused = pt.Feedback(
        False,
        error_message="Failed to start session: Forbidden proof command: admit",
    )
    run = _run(
        [
            dp.Answer(None, _proof("intros.\nadmit.")),
            dp.Answer(None, _proof("lia.")),
        ],
        [refused, ACCEPTED],
    )
    feedback = run.queries[1].prefix[1]
    assert isinstance(feedback, dp.FeedbackMessage)
    assert feedback.label == "refused"
    assert "`admit`" in (feedback.description or "")
    assert "Failed to start session" not in (feedback.description or "")
    rendered = _render(run.queries[1], "feedback", feedback=feedback)
    assert "could not be processed" in rendered
    assert "Failing tactic" not in rendered
    # A session that really failed to start keeps its own message.
    assert (
        fs.refused_commands(
            pt.Feedback(False, error_message="Failed to start session: boom")
        )
        is None
    )


def test_assisted_switch_uses_the_completion_checker_and_prompt() -> None:
    probes: list[bool] = []

    def check(
        file: str, theorem: str, tactics: list[str], **kwargs: Any
    ) -> pt.Feedback:
        probes.append(kwargs["probe_automation"])
        return pt.Feedback(
            True, proof_so_far=["intros.", "lia."], auto_finished=True
        )

    env = dp.PolicyEnv(
        object_loader=dp.ObjectLoader.trivial(),
        prompt_dirs=(),
        demonstration_files=(),
        data_dirs=(),
    )
    queries: list[Any] = []

    def oracle(query: dp.AbstractQuery[Any]) -> Iterable[dp.Answer]:
        queries.append(query)
        yield dp.Answer(None, _proof("intros."))

    with patch.object(pt, "check", side_effect=check):
        stream = fs.fresh_solver(PROBLEM, THEOREM, assisted=True).run_toplevel(
            env, dp.dfs() & fixed_oracle(oracle)
        )
        values, _ = stream.collect(
            budget=dp.BudgetLimit({dp.NUM_REQUESTS: 2}), num_generated=1
        )
    # The accepted proof is the one the checker finished.
    assert [v.tracked.value for v in values] == ["intros.\nlia."]
    assert probes == [True]
    assert isinstance(queries[0], fs.FreshAssistedProof)


#####
##### Feedback
#####


def test_ordinary_feedback_is_untouched() -> None:
    assert fs.bounded(REJECTED) is REJECTED
    assert fs.bounded(ACCEPTED) is ACCEPTED


def test_oversized_feedback_is_cut_to_the_limit() -> None:
    huge = pt.Feedback(
        False,
        0,
        "exact H.",
        "E" * 5000 + "the last line says why",
        ["g" * 300, "h" * 5000, "i" * 10, "j" * 10],
        [],
    )
    cut = fs.bounded(huge, limit=1000)
    assert cut.error_message is not None
    assert len(cut.error_message) < 320
    assert cut.error_message.startswith("EEE")
    assert cut.error_message.endswith("the last line says why")
    assert "characters omitted" in cut.error_message
    assert cut.remaining_goals[0] == "g" * 300
    assert "characters omitted" in cut.remaining_goals[1]
    assert cut.remaining_goals[2].startswith("... 2 more goal(s) not shown")
    assert len(cut.remaining_goals) == 3
    size = len(cut.error_message) + sum(
        len(g) for g in cut.remaining_goals[:2]
    )
    assert size <= 1000 + 2 * len("\n[... 9999 characters omitted ...]\n")
    assert (cut.failing_tactic, cut.failing_index) == ("exact H.", 0)
    rendered = fs.describe_rejection(
        dp.Error(label="feedback", meta=cut), assisted=False
    )
    assert "more goal(s) not shown" in rendered


def test_transport_failure_is_a_rejection_that_says_so() -> None:
    from runtime.rocq_server import TransportError

    with patch.object(pt, "check", side_effect=TransportError("pipe closed")):
        feedback = fs.checked(PROBLEM, THEOREM, ["lia."], assisted=False)
    assert not feedback.success
    assert feedback.error_message is not None
    assert "not a logical rejection" in feedback.error_message


#####
##### Model and policy
#####


def test_no_model_without_a_ledger(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OMPHALOS_CAMPAIGN_LEDGER", raising=False)
    monkeypatch.setenv("KIT_LLM_API_KEY", "not-a-key")
    with pytest.raises(ValueError, match="campaign ledger"):
        fs.fresh_model("kit:azure.gpt-5.6-luna", "medium")


def test_model_and_policy_under_a_ledger(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    ledger = tmp_path / "ledger.sqlite3"
    Ledger(ledger).create(1.0, {"solver": 1.0})
    monkeypatch.setenv("OMPHALOS_CAMPAIGN_LEDGER", str(ledger))
    monkeypatch.setenv("OMPHALOS_CAMPAIGN_STAGE", "solver")
    monkeypatch.setenv("OMPHALOS_CAMPAIGN_CELL", "cell")
    monkeypatch.setenv("KIT_LLM_API_KEY", "not-a-key")
    model = fs.fresh_model(
        "kit:kit.deepseek-v4-flash",
        None,
        request_timeout=120,
        parallel_tool_calls=False,
        max_tool_calls=4,
    )
    assert isinstance(model, CampaignResponsesModel)
    assert model.output_limit == fs.OUTPUT_TOKENS
    assert model.halt_on_billing_issue and not model.estimate_dollars
    assert (model.request_timeout, model.parallel_tool_calls) == (120, False)
    assert model.max_tool_calls == 4
    assert (model.stage, model.cell) == ("solver", "cell")
    assert model.options.get("model") == "kit.deepseek-v4-flash"
    fs.fresh_solver_policy(
        "kit:azure.gpt-5.6-luna", "medium", str(tmp_path / "snapshots")
    )


def test_repeated_and_surplus_tool_calls_are_dropped() -> None:
    a = dp.ToolCall("SearchRocq", {"command": "Search nat."})
    b = dp.ToolCall("SearchRocq", {"command": "Check Nat.add."})
    c = dp.ToolCall("ReadSkill", {"skill_name": "tactics"})
    reply = LLMOutput("text", (a, a, b, a, c, b))
    assert limit_tool_calls(reply, 4).tool_calls == (a, b, c)
    assert limit_tool_calls(reply, 2).tool_calls == (a, b)
    untouched = LLMOutput("text", (a, b))
    assert limit_tool_calls(untouched, 4) is untouched
    assert limit_tool_calls(LLMOutput("text"), 1).tool_calls == ()
    with pytest.raises(ValueError):
        limit_tool_calls(reply, 0)


def test_the_mistral_model_gets_tool_call_ids_it_accepts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """KIT's Mistral model answered 400 to `call_1` on 2026-11-25: an id
    must be nine letters or digits. Only that model's requests change."""
    inp = [
        {"role": "user", "content": "x"},
        {"type": "function_call", "call_id": "call_1", "name": "ReadSkill"},
        {"type": "function_call_output", "call_id": "call_1", "output": "y"},
        {"type": "function_call", "call_id": "call_12", "name": "ReadSkill"},
    ]
    sent = alnum9_call_ids(inp)
    assert [item.get("call_id") for item in sent] == [
        None,
        "call00001",
        "call00001",
        "call00012",
    ]
    assert all(
        len(i) == 9 and i.isalnum()
        for i in (item.get("call_id") for item in sent)
        if i is not None
    )
    assert inp[1]["call_id"] == "call_1"
    with pytest.raises(ValueError, match="Unexpected tool-call id"):
        alnum9_call_ids([{"call_id": "something else"}])
    ledger = tmp_path / "ledger.sqlite3"
    Ledger(ledger).create(1.0, {"solver": 1.0})
    monkeypatch.setenv("OMPHALOS_CAMPAIGN_LEDGER", str(ledger))
    monkeypatch.setenv("OMPHALOS_CAMPAIGN_STAGE", "solver")
    monkeypatch.setenv("KIT_LLM_API_KEY", "not-a-key")
    mistral = fs.fresh_model("kit:kit.mistral-small-4-119b-a8b", None)
    assert mistral.tool_call_ids == "alnum9"
    for other in ("kit:kit.glm-5.3-flash", "kit:azure.gpt-5.6-luna"):
        assert fs.fresh_model(other, None).tool_call_ids is None


def test_a_call_to_the_invented_feedback_tool_is_dropped() -> None:
    """KIT's Mistral model called the tool Delphyne invents to carry
    feedback, beside its proof (2026-11-25). The proof must be checked
    and the rejection must reach the model; before, the attempt crashed
    when the next request was built."""
    from delphyne.stdlib.openai_api import TOOL_CALL_NAME_FOR_USER_FEEDBACK

    fake = dp.ToolCall(TOOL_CALL_NAME_FOR_USER_FEEDBACK, {"message_index": 3})
    run = _run(
        [
            dp.Answer(None, _proof("intros. lia."), tool_calls=(fake,)),
            dp.Answer(None, _proof("intros. nia.")),
        ],
        [REJECTED, ACCEPTED],
    )
    assert len(run.checks) == 2
    assert len(run.proofs) == 1 and "nia" in run.proofs[0]
    assert run.requests == 2
    # The reply is kept in the conversation without the call, followed
    # by the rejection as ordinary feedback.
    sent, feedback = run.queries[1].prefix
    assert sent.answer.tool_calls == ()
    assert isinstance(feedback, dp.FeedbackMessage)
    # A real tool call beside it is still run, and only that one.
    mixed = _run(
        [
            dp.Answer(None, "Let me read.", tool_calls=(fake, SKILL)),
            dp.Answer(None, _proof("intros. lia.")),
        ],
        [ACCEPTED],
    )
    assert mixed.skills == ["tactics"] and mixed.proofs
    assert fs.without_feedback_calls(
        dp.Answer(None, "x", (SKILL,))
    ).tool_calls == (SKILL,)


def test_a_reply_cut_off_while_reasoning_is_a_rejected_turn(
    tmp_path: Path,
) -> None:
    """Two of five GLM attempts of the platform check (2026-11-25) ended
    after one request: 32,768 output tokens of reasoning, no text, and
    Delphyne returned no output. The transport now returns `NO_ANSWER`,
    the parser says what happened, and the attempt goes on."""
    cut = SimpleNamespace(
        status="incomplete",
        incomplete_details=SimpleNamespace(reason="max_output_tokens"),
    )
    assert reasoning_only_cut_off(cut)
    for other in (
        SimpleNamespace(status="completed", incomplete_details=None),
        SimpleNamespace(
            status="incomplete",
            incomplete_details=SimpleNamespace(reason="content_filter"),
        ),
        SimpleNamespace(status="incomplete", incomplete_details=None),
    ):
        assert not reasoning_only_cut_off(other)
    # The transport: an empty reply of each kind, parsed by Delphyne to
    # no output.
    ledger = tmp_path / "ledger.sqlite3"
    Ledger(ledger).create(1.0, {"solver": 1.0})
    model = CampaignResponsesModel(
        options={"model": "kit.glm-5.3-flash"},
        pricing=ModelPricing(0.0, 0.0, 0.0),
        use_reasoning_cache=False,
        convert_user_feedback_to_tool=True,
        ledger_file=str(ledger),
        stage="solver",
    )
    usage = ResponseUsage.model_validate(
        dict(
            input_tokens=3834,
            output_tokens=32768,
            total_tokens=36602,
            input_tokens_details={"cached_tokens": 0},
            output_tokens_details={"reasoning_tokens": 32768},
        )
    )
    request = LLMRequest(chat=(SystemMessage("Hello"),), options={})

    def answer(**fields: Any) -> LLMResponse:
        response: Any = SimpleNamespace(
            id="fake", usage=usage, model="glm", output=[], **fields
        )
        client = MagicMock()
        client.__enter__.return_value = client
        client.responses.create.return_value = response
        with (
            patch("openai.OpenAI", return_value=client),
            patch.object(
                CampaignResponsesModel,
                "_parse_response",
                return_value=(None, []),
            ),
        ):
            return model.send_request(request, None)

    outputs = answer(
        status=cut.status, incomplete_details=cut.incomplete_details
    ).outputs
    assert [o.content for o in outputs] == [pb.NO_ANSWER]
    assert outputs[0].finish_reason == "length" and not outputs[0].tool_calls
    assert answer(status="completed", incomplete_details=None).outputs == []
    # The parser and the solver.
    error = pb.final_block(pb.NO_ANSWER)
    assert isinstance(error, dp.ParseError)
    assert error.description == pb.REASONING_CUT_OFF
    run = _run(
        [
            dp.Answer(None, pb.NO_ANSWER),
            dp.Answer(None, _proof("intros. lia.")),
        ],
        [ACCEPTED],
    )
    assert run.proofs and run.requests == 2 and len(run.checks) == 1
    told = run.queries[1].prefix[-1]
    assert isinstance(told, dp.FeedbackMessage)
    assert told.description == pb.REASONING_CUT_OFF
