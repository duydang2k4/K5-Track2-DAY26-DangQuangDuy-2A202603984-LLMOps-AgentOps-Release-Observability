import json
import math

import pytest

from lab.bundle import compute_digest, load_bundle
from lab.config import BUNDLES_DIR
from lab.drift import psi
from lab.gate import REQUIRED_METRICS, decide
from lab.registry import LocalRegistry
from lab.release import AUDIT_FIELDS, decide_and_record


def test_digest_preserves_tool_order_but_ignores_nested_key_order():
    tool = {"name": "a", "parameters": {"x": 1, "y": 2}}
    reordered = {"parameters": {"y": 2, "x": 1}, "name": "a"}
    other = {"name": "b"}
    digest = compute_digest({"tools": [tool, other]})
    assert digest == compute_digest({"tools": [reordered, other]})
    assert digest != compute_digest({"tools": [other, tool]})
    assert compute_digest({}) != compute_digest({"params": None})


@pytest.mark.parametrize("side", [0, 1])
@pytest.mark.parametrize("key", REQUIRED_METRICS)
@pytest.mark.parametrize("missing", [True, False])
def test_evidence_precedes_quality(policy, metrics, side, key, missing):
    pair = [metrics(), metrics(score=0, json_valid_rate=0)]
    if missing:
        del pair[side][key]
    else:
        pair[side][key] = None
    result = decide(*pair, policy)
    assert result["decision"] == "INCONCLUSIVE"
    assert key in " ".join(result["reasons"])


@pytest.mark.parametrize("key", ["p95_latency_ms", "cost_per_item_usd"])
@pytest.mark.parametrize("value", [-1, 0])
def test_invalid_denominator(policy, metrics, key, value):
    assert decide(metrics(**{key: value}), metrics(), policy)["decision"] == "INCONCLUSIVE"


def test_thresholds_inclusive_and_failures_exhaustive(policy, metrics):
    edge = metrics(n=15, judge_coverage=.9, json_valid_rate=.95, tool_error_rate=.05,
                   score=.78, p95_latency_ms=1300, cost_per_item_usd=.0002)
    assert decide(metrics(), edge, policy)["decision"] == "PASS"
    bad = metrics(json_valid_rate=.94, tool_error_rate=.06, score=.77,
                  p95_latency_ms=1301, cost_per_item_usd=.00021)
    result = decide(metrics(), bad, policy)
    assert result["decision"] == "FAIL"
    assert len(result["checks"]) == len(result["reasons"]) == 5


def test_release_retries_and_audit(tmp_path, policy):
    reg = LocalRegistry(tmp_path / "reg.json")
    base = reg.register(load_bundle(BUNDLES_DIR / "v1.yaml"))
    reg.set_label(base["version"])
    audit = tmp_path / "audit.jsonl"
    args = dict(candidate=load_bundle(BUNDLES_DIR / "v2.yaml"), registry=reg, baseline_entry=base,
                audit_path=audit, policy=policy, actor="test", dataset_version="d", evidence={},
                gate_result={"decision": "INCONCLUSIVE"})
    first = decide_and_record(**args, release_id="one")
    assert first["action"] == "paused" and reg.by_label()["version"] == 1
    override = dict(name=policy["allowed_overrides"][0], reason="test", ticket="INC-1")
    for invalid in ({"reason": " "}, {"ticket": 1}, {"name": "other"}):
        with pytest.raises(ValueError):
            decide_and_record(**args, release_id="bad", override={**override, **invalid})
        assert reg.by_label()["version"] == 1
    second = decide_and_record(**args, release_id="two", override=override)
    assert second["action"] == "override-promoted"
    assert reg.by_label()["version"] == first["candidate_version"] == 2
    assert set(second) == set(AUDIT_FIELDS)
    assert [json.loads(line) for line in audit.read_text(encoding="utf8").splitlines()] == [first, second]


def test_psi_missing_bins_and_identity():
    assert psi({"a": 1}, {"b": 1}, eps=.01) == pytest.approx(2 * .99 * math.log(100))
    assert psi({"a": 0, "b": 1}, {"b": 1}) == 0
