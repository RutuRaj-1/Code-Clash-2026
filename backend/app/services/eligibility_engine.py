"""Deterministic Kleene K3 three-state eligibility rule evaluator."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field

from app.schemas.rules import RuleNode, RuleOperator
from app.schemas.session import ConfirmedFact, TriStateVerdict


class RuleEvaluationTrace(BaseModel):
    """Auditable trace for a single evaluated RuleNode."""

    rule_id: str
    operator: RuleOperator
    verdict: TriStateVerdict
    fact_key: Optional[str] = None
    expected: Optional[Any] = None
    observed: Optional[Any] = None
    evidence_source_version_id: Optional[str] = None
    explanation: str


class SchemeEligibilityResult(BaseModel):
    """Complete deterministic screening result for one scheme version."""

    scheme_id: str
    scheme_version_id: str
    title: Dict[str, str] = Field(default_factory=dict)
    lifecycle_status: str
    verdict: TriStateVerdict
    is_discovery_only: bool = False
    satisfied_rules: List[RuleEvaluationTrace] = Field(default_factory=list)
    unmet_rules: List[RuleEvaluationTrace] = Field(default_factory=list)
    unknown_rules: List[RuleEvaluationTrace] = Field(default_factory=list)
    disclaimer: str = (
        "Preliminary screening only. Official eligibility and approval rest solely with the relevant government authority."
    )


def _to_number(val: Any) -> Optional[float]:
    if isinstance(val, bool):
        return None
    if isinstance(val, (int, float)):
        return float(val)
    if isinstance(val, str):
        cleaned = val.strip().replace(",", "")
        if not cleaned:
            return None
        try:
            return float(cleaned)
        except ValueError:
            return None
    return None


def _to_date(val: Any) -> Optional[date]:
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
    if isinstance(val, str):
        cleaned = val.strip()[:10]
        try:
            return date.fromisoformat(cleaned)
        except ValueError:
            return None
    return None


def _normalize_scalar(val: Any) -> Any:
    if isinstance(val, str):
        low = val.strip().lower()
        if low in ("true", "yes"):
            return True
        if low in ("false", "no"):
            return False
        return val.strip()
    return val


def _compare_ordered(observed: Any, target: Any) -> Optional[int]:
    """Return -1, 0, 1 if comparable as numbers or ISO dates; None if incompatible."""
    obs_num = _to_number(observed)
    tgt_num = _to_number(target)
    if obs_num is not None and tgt_num is not None:
        return -1 if obs_num < tgt_num else (1 if obs_num > tgt_num else 0)

    obs_date = _to_date(observed)
    tgt_date = _to_date(target)
    if obs_date is not None and tgt_date is not None:
        return -1 if obs_date < tgt_date else (1 if obs_date > tgt_date else 0)

    return None


def _eval_leaf(
    node: RuleNode, confirmed_facts: Dict[str, ConfirmedFact]
) -> Tuple[TriStateVerdict, RuleEvaluationTrace]:
    fact = confirmed_facts.get(node.fact_key or "")
    if fact is None or not fact.explicit_confirmation or fact.value is None:
        return (
            TriStateVerdict.UNKNOWN,
            RuleEvaluationTrace(
                rule_id=node.rule_id,
                operator=node.operator,
                verdict=TriStateVerdict.UNKNOWN,
                fact_key=node.fact_key,
                expected=node.value if node.value is not None else node.values,
                observed=None,
                evidence_source_version_id=node.evidence_source_version_id,
                explanation=f"Confirmed value for '{node.fact_key}' is missing.",
            ),
        )

    obs = _normalize_scalar(fact.value)
    op = node.operator
    verdict = TriStateVerdict.UNKNOWN
    expected: Any = node.value

    if op == RuleOperator.EQ:
        tgt = _normalize_scalar(node.value)
        cmp_res = _compare_ordered(obs, tgt)
        if cmp_res is not None:
            verdict = TriStateVerdict.PASS if cmp_res == 0 else TriStateVerdict.FAIL
        elif type(obs) is type(tgt) or (isinstance(obs, str) and isinstance(tgt, str)):
            verdict = (
                TriStateVerdict.PASS
                if str(obs).lower() == str(tgt).lower()
                else TriStateVerdict.FAIL
            )
    elif op == RuleOperator.NEQ:
        tgt = _normalize_scalar(node.value)
        cmp_res = _compare_ordered(obs, tgt)
        if cmp_res is not None:
            verdict = TriStateVerdict.PASS if cmp_res != 0 else TriStateVerdict.FAIL
        else:
            verdict = (
                TriStateVerdict.PASS
                if str(obs).lower() != str(tgt).lower()
                else TriStateVerdict.FAIL
            )
    elif op in (RuleOperator.IN, RuleOperator.NOT_IN):
        expected = node.values
        normalized_list = [str(_normalize_scalar(v)).lower() for v in (node.values or [])]
        matched = str(obs).lower() in normalized_list
        if op == RuleOperator.IN:
            verdict = TriStateVerdict.PASS if matched else TriStateVerdict.FAIL
        else:
            verdict = TriStateVerdict.PASS if not matched else TriStateVerdict.FAIL
    elif op in (RuleOperator.LT, RuleOperator.LTE, RuleOperator.GT, RuleOperator.GTE):
        cmp_res = _compare_ordered(obs, node.value)
        if cmp_res is not None:
            ok = (
                (op == RuleOperator.LT and cmp_res < 0)
                or (op == RuleOperator.LTE and cmp_res <= 0)
                or (op == RuleOperator.GT and cmp_res > 0)
                or (op == RuleOperator.GTE and cmp_res >= 0)
            )
            verdict = TriStateVerdict.PASS if ok else TriStateVerdict.FAIL
    elif op == RuleOperator.BETWEEN:
        expected = [node.min_value, node.max_value]
        low_cmp = _compare_ordered(obs, node.min_value)
        high_cmp = _compare_ordered(obs, node.max_value)
        if low_cmp is not None and high_cmp is not None:
            verdict = (
                TriStateVerdict.PASS
                if (low_cmp >= 0 and high_cmp <= 0)
                else TriStateVerdict.FAIL
            )

    explanation = (
        f"Rule {node.rule_id} ({node.fact_key} {op.value} {expected}): observed {obs} -> {verdict.value}"
    )
    return (
        verdict,
        RuleEvaluationTrace(
            rule_id=node.rule_id,
            operator=op,
            verdict=verdict,
            fact_key=node.fact_key,
            expected=expected,
            observed=obs,
            evidence_source_version_id=node.evidence_source_version_id,
            explanation=explanation,
        ),
    )


def evaluate_rule_node(
    node: RuleNode,
    confirmed_facts: Dict[str, ConfirmedFact],
) -> Tuple[TriStateVerdict, List[RuleEvaluationTrace]]:
    """Evaluate a RuleNode AST using Kleene K3 three-state logic."""
    if node.operator not in (RuleOperator.AND, RuleOperator.OR, RuleOperator.NOT):
        verdict, trace = _eval_leaf(node, confirmed_facts)
        return verdict, [trace]

    if node.operator == RuleOperator.NOT:
        child_verdict, child_traces = evaluate_rule_node(node.children[0], confirmed_facts)
        if child_verdict == TriStateVerdict.PASS:
            out = TriStateVerdict.FAIL
        elif child_verdict == TriStateVerdict.FAIL:
            out = TriStateVerdict.PASS
        else:
            out = TriStateVerdict.UNKNOWN
        return out, child_traces

    child_verdicts: List[TriStateVerdict] = []
    all_traces: List[RuleEvaluationTrace] = []
    for child in node.children:
        cv, ct = evaluate_rule_node(child, confirmed_facts)
        child_verdicts.append(cv)
        all_traces.extend(ct)

    if node.operator == RuleOperator.AND:
        if any(v == TriStateVerdict.FAIL for v in child_verdicts):
            return TriStateVerdict.FAIL, all_traces
        if all(v == TriStateVerdict.PASS for v in child_verdicts):
            return TriStateVerdict.PASS, all_traces
        return TriStateVerdict.UNKNOWN, all_traces

    # RuleOperator.OR
    if any(v == TriStateVerdict.PASS for v in child_verdicts):
        return TriStateVerdict.PASS, all_traces
    if all(v == TriStateVerdict.FAIL for v in child_verdicts):
        return TriStateVerdict.FAIL, all_traces
    return TriStateVerdict.UNKNOWN, all_traces


def evaluate_scheme_rules(
    *,
    scheme_id: str,
    scheme_version_id: str,
    title: Dict[str, str],
    lifecycle_status: str,
    rules: Optional[RuleNode],
    confirmed_facts: Dict[str, ConfirmedFact],
) -> SchemeEligibilityResult:
    """Evaluate a scheme version's RuleNode AST; handles discovery-only schemes honestly."""
    if rules is None:
        return SchemeEligibilityResult(
            scheme_id=scheme_id,
            scheme_version_id=scheme_version_id,
            title=title,
            lifecycle_status=lifecycle_status,
            verdict=TriStateVerdict.UNKNOWN,
            is_discovery_only=True,
        )

    verdict, traces = evaluate_rule_node(rules, confirmed_facts)
    return SchemeEligibilityResult(
        scheme_id=scheme_id,
        scheme_version_id=scheme_version_id,
        title=title,
        lifecycle_status=lifecycle_status,
        verdict=verdict,
        is_discovery_only=False,
        satisfied_rules=[t for t in traces if t.verdict == TriStateVerdict.PASS],
        unmet_rules=[t for t in traces if t.verdict == TriStateVerdict.FAIL],
        unknown_rules=[t for t in traces if t.verdict == TriStateVerdict.UNKNOWN],
    )
