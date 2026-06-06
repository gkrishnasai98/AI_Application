"""Log blocked/restricted events to governance tables and Langfuse."""

from __future__ import annotations

import hashlib
import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from db.query_engine import get_query_engine
from middleware.langfuse_tracing import get_langfuse

logger = logging.getLogger(__name__)


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _hash_prompt(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def log_blocked_event(
    user_id: str,
    question: str,
    block_type: str,
    reason: str,
    severity: str = "medium",
) -> None:
    """Record a blocked/restricted prompt in governance tables and Langfuse.

    Args:
        user_id: The user who sent the question.
        question: The original (sanitized) question text.
        block_type: 'injection', 'schema_probe', or 'supervisor_block'.
        reason: Human-readable description of why it was blocked.
        severity: critical/high/medium/low.
    """
    now = _now()
    event_id = str(uuid.uuid4())
    audit_id = str(uuid.uuid4())

    engine = get_query_engine()

    # 1. Insert into ai_policy_events
    try:
        engine.execute_write(
            """
            INSERT INTO ai_policy_events
            (event_id, timestamp, user_email, tool, model, use_case, risk_tier,
             policy_name, policy_result, severity, reason, remediation_status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                event_id, now, user_id, "chat_agent", None, "agent-interaction",
                "high" if severity in ("critical", "high") else "medium",
                f"input_{block_type}", "violation", severity, reason, "resolved",
            ],
        )
    except Exception as exc:
        logger.warning("Failed to log policy event: %s", exc)

    # 2. Insert into ai_prompt_audit
    try:
        sensitive_types = []
        if block_type == "injection":
            sensitive_types = ["prompt_injection"]
        elif block_type == "schema_probe":
            sensitive_types = ["schema_exfiltration"]
        elif block_type == "supervisor_block":
            sensitive_types = ["off_topic_manipulation"]

        engine.execute_write(
            """
            INSERT INTO ai_prompt_audit
            (audit_id, timestamp, user_email, tool, model, use_case,
             prompt_hash, prompt_preview, sensitive_data_detected,
             sensitive_data_types, blocked, reason)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                audit_id, now, user_id, "chat_agent", None, "agent-interaction",
                _hash_prompt(question), question[:300], True,
                ",".join(sensitive_types), True, reason,
            ],
        )
    except Exception as exc:
        logger.warning("Failed to log prompt audit: %s", exc)

    # 3. Send to Langfuse as a traced guardrail event
    try:
        client = get_langfuse()
        if client:
            from langfuse import propagate_attributes

            with propagate_attributes(
                user_id=user_id,
                trace_name="guardrail_block",
                tags=["blocked", block_type, severity],
                metadata={"policy_event_id": event_id, "audit_id": audit_id},
            ):
                with client.start_as_current_observation(
                    name=f"guardrail:{block_type}",
                    as_type="guardrail",
                    input=question,
                    output=f"BLOCKED: {reason}",
                    metadata={
                        "block_type": block_type,
                        "severity": severity,
                    },
                    level="WARNING",
                    status_message=reason,
                ) as span:
                    span.update(output=f"BLOCKED: {reason}")
    except Exception as exc:
        logger.warning("Failed to log to Langfuse: %s", exc)
