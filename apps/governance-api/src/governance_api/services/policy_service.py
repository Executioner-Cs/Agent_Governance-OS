from __future__ import annotations

"""Policy bundle management + runtime policy evaluation."""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from governance_api.models.policy import PolicyBundle, PolicyDecision
from governance_api.schemas.policy import PolicyBundleCreate, PolicyBundleUpdate, PolicyRule


class PolicyNotFound(Exception):
    pass


class PolicyService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    # ---- CRUD ---------------------------------------------------------------

    async def create(self, tenant_id: str, data: PolicyBundleCreate) -> PolicyBundle:
        bundle = PolicyBundle(
            tenant_id=tenant_id,
            name=data.name,
            description=data.description,
            rules=[r.model_dump() for r in data.rules],
            priority=data.priority,
        )
        self.db.add(bundle)
        await self.db.flush()
        await self.db.refresh(bundle)
        return bundle

    async def get(self, tenant_id: str, bundle_id: str) -> PolicyBundle:
        result = await self.db.execute(
            select(PolicyBundle).where(
                PolicyBundle.id == bundle_id,
                PolicyBundle.tenant_id == tenant_id,
            )
        )
        bundle = result.scalar_one_or_none()
        if bundle is None:
            raise PolicyNotFound(f"PolicyBundle {bundle_id!r} not found")
        return bundle

    async def list(self, tenant_id: str, skip: int = 0, limit: int = 50) -> list[PolicyBundle]:
        result = await self.db.execute(
            select(PolicyBundle)
            .where(PolicyBundle.tenant_id == tenant_id, PolicyBundle.is_active.is_(True))
            .order_by(PolicyBundle.priority)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def update(self, tenant_id: str, bundle_id: str, data: PolicyBundleUpdate) -> PolicyBundle:
        bundle = await self.get(tenant_id, bundle_id)
        updates = data.model_dump(exclude_unset=True)
        if "rules" in updates and updates["rules"] is not None:
            updates["rules"] = [r.model_dump() if isinstance(r, PolicyRule) else r for r in updates["rules"]]
        for field, value in updates.items():
            setattr(bundle, field, value)
        bundle.updated_at = datetime.now(timezone.utc)
        await self.db.flush()
        await self.db.refresh(bundle)
        return bundle

    async def delete(self, tenant_id: str, bundle_id: str) -> None:
        bundle = await self.get(tenant_id, bundle_id)
        await self.db.delete(bundle)

    # ---- Runtime evaluation -------------------------------------------------

    async def evaluate(
        self,
        tenant_id: str,
        agent_id: str,
        tool_name: str,
        context: dict,
        workflow_run_id: str | None = None,
    ) -> PolicyDecision:
        """
        Evaluate all active policies for a tool call request.

        Returns a PolicyDecision with action: allow | deny | escalate | redact.
        Default action when no rule matches is 'allow'.
        """
        bundles = await self.list(tenant_id)
        decision_action = "allow"
        matched_rule_id: str | None = None
        matched_bundle_id: str | None = None

        eval_context = {
            "tool_name": tool_name,
            "agent_id": agent_id,
            **context,
        }

        for bundle in bundles:
            rules = sorted(bundle.rules, key=lambda r: r.get("priority", 100))
            for rule in rules:
                if self._matches(rule.get("conditions", {}), eval_context):
                    decision_action = rule["action"]
                    matched_rule_id = rule.get("id")
                    matched_bundle_id = bundle.id
                    break
            if matched_rule_id:
                break

        record = PolicyDecision(
            bundle_id=matched_bundle_id,
            workflow_run_id=workflow_run_id,
            agent_id=agent_id,
            tool_name=tool_name,
            action=decision_action,
            matched_rule_id=matched_rule_id,
            context=eval_context,
        )
        self.db.add(record)
        await self.db.flush()
        await self.db.refresh(record)
        return record

    # ---- Internal helpers ---------------------------------------------------

    def _matches(self, conditions: dict, context: dict) -> bool:
        """
        Simple condition evaluator.

        Supported matchers per field:
          {"tool_name": {"eq": "email_send"}}
          {"tool_name": {"in": ["email_send", "sms_send"]}}
          {"agent_risk_tier": {"eq": "critical"}}
        """
        for field, matcher in conditions.items():
            value = context.get(field)
            if isinstance(matcher, dict):
                if "eq" in matcher and value != matcher["eq"]:
                    return False
                if "in" in matcher and value not in matcher["in"]:
                    return False
                if "not_in" in matcher and value in matcher["not_in"]:
                    return False
            else:
                # Simple equality shorthand
                if value != matcher:
                    return False
        return True
