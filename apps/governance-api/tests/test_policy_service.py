"""Tests for the policy service rule evaluation logic."""

import pytest

from governance_api.services.policy_service import PolicyService
from governance_api.schemas.policy import PolicyBundleCreate, PolicyRule


@pytest.mark.asyncio
async def test_default_allow_when_no_bundles(db_session):
    svc = PolicyService(db_session)
    decision = await svc.evaluate(
        tenant_id="t1", agent_id="a1", tool_name="web_search", context={}
    )
    assert decision.action == "allow"
    assert decision.matched_rule_id is None


@pytest.mark.asyncio
async def test_deny_rule_matches(db_session):
    svc = PolicyService(db_session)
    await svc.create(
        "t1",
        PolicyBundleCreate(
            name="block-email",
            rules=[
                PolicyRule(
                    id="r1",
                    conditions={"tool_name": {"eq": "email_send"}},
                    action="deny",
                    priority=10,
                )
            ],
        ),
    )
    await db_session.commit()

    decision = await svc.evaluate("t1", "a1", "email_send", {})
    assert decision.action == "deny"
    assert decision.matched_rule_id == "r1"


@pytest.mark.asyncio
async def test_deny_rule_does_not_match_other_tool(db_session):
    svc = PolicyService(db_session)
    await svc.create(
        "t1",
        PolicyBundleCreate(
            name="block-email",
            rules=[
                PolicyRule(
                    id="r1",
                    conditions={"tool_name": {"eq": "email_send"}},
                    action="deny",
                    priority=10,
                )
            ],
        ),
    )
    await db_session.commit()

    decision = await svc.evaluate("t1", "a1", "web_search", {})
    assert decision.action == "allow"


@pytest.mark.asyncio
async def test_escalate_rule(db_session):
    svc = PolicyService(db_session)
    await svc.create(
        "t1",
        PolicyBundleCreate(
            name="escalate-critical",
            rules=[
                PolicyRule(
                    id="r-esc",
                    conditions={"agent_risk_tier": {"eq": "critical"}},
                    action="escalate",
                    priority=5,
                )
            ],
        ),
    )
    await db_session.commit()

    decision = await svc.evaluate("t1", "a1", "db_write", {"agent_risk_tier": "critical"})
    assert decision.action == "escalate"
    assert decision.matched_rule_id == "r-esc"


@pytest.mark.asyncio
async def test_in_condition(db_session):
    svc = PolicyService(db_session)
    await svc.create(
        "t1",
        PolicyBundleCreate(
            name="block-comms",
            rules=[
                PolicyRule(
                    id="r-in",
                    conditions={"tool_name": {"in": ["email_send", "sms_send"]}},
                    action="deny",
                    priority=10,
                )
            ],
        ),
    )
    await db_session.commit()

    for tool in ["email_send", "sms_send"]:
        decision = await svc.evaluate("t1", "a1", tool, {"tool_name": tool})
        assert decision.action == "deny", f"Expected deny for {tool}"

    decision = await svc.evaluate("t1", "a1", "web_search", {"tool_name": "web_search"})
    assert decision.action == "allow"


@pytest.mark.asyncio
async def test_higher_priority_bundle_wins(db_session):
    svc = PolicyService(db_session)
    # Priority 50 (evaluated first) — deny
    await svc.create(
        "t1",
        PolicyBundleCreate(
            name="strict",
            priority=50,
            rules=[
                PolicyRule(
                    id="strict-r1",
                    conditions={"tool_name": {"eq": "email_send"}},
                    action="deny",
                    priority=1,
                )
            ],
        ),
    )
    # Priority 200 (evaluated second) — allow
    await svc.create(
        "t1",
        PolicyBundleCreate(
            name="permissive",
            priority=200,
            rules=[
                PolicyRule(
                    id="permissive-r1",
                    conditions={"tool_name": {"eq": "email_send"}},
                    action="allow",
                    priority=1,
                )
            ],
        ),
    )
    await db_session.commit()

    decision = await svc.evaluate("t1", "a1", "email_send", {"tool_name": "email_send"})
    assert decision.action == "deny"
    assert decision.matched_rule_id == "strict-r1"
