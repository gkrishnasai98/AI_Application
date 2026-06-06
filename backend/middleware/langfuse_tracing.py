"""Langfuse manual tracing — deep agent hierarchy.

Produces traces like:
  Trace: "supervisor" (input=question, output=final_answer)
  ├── supervisor:llm (routing decision)
  ├── supervisor:handoff:openai-agent
  │   ├── openai-agent:llm
  │   ├── openai-agent:tool:query_openai_metrics
  │   └── openai-agent:llm
  └── supervisor:llm (synthesis — if applicable)
"""

from __future__ import annotations

from typing import Any, Optional

from config import get_settings

_langfuse_client = None


def get_langfuse():
    """Get or create the singleton Langfuse client."""
    global _langfuse_client
    settings = get_settings()
    if not settings.langfuse_enabled:
        return None
    if _langfuse_client is None:
        from langfuse import Langfuse

        _langfuse_client = Langfuse(
            public_key=settings.langfuse_public_key,
            secret_key=settings.langfuse_secret_key,
            base_url=settings.langfuse_host,
        )
    return _langfuse_client


class LangfuseTraceContext:
    """Manual trace context — creates a 'supervisor' trace with nested agent spans."""

    def __init__(
        self,
        user_id: str,
        thread_id: str,
        user_input: str,
        metadata: Optional[dict[str, Any]] = None,
    ):
        self.user_id = user_id
        self.thread_id = thread_id
        self.user_input = user_input
        self.metadata = metadata or {}
        self._propagate_ctx = None
        self._observation_ctx = None
        self._observation = None
        self._active_span = None
        self._agent_span = None
        self._agent_span_ctx = None
        self._sub_span = None
        self._sub_span_ctx = None
        self.enabled = False

    async def __aenter__(self):
        client = get_langfuse()
        if client is None:
            return self

        try:
            from langfuse import propagate_attributes

            self._propagate_ctx = propagate_attributes(
                user_id=self.user_id,
                session_id=self.thread_id,
                trace_name="supervisor",
            )
            self._propagate_ctx.__enter__()

            self._observation_ctx = client.start_as_current_observation(
                name="supervisor",
                as_type="agent",
                input=self.user_input,
                metadata={
                    "user_id": self.user_id,
                    "thread_id": self.thread_id,
                    **self.metadata,
                },
            )
            self._observation = self._observation_ctx.__enter__()
            self.enabled = True
        except Exception:
            pass

        return self

    # --- Supervisor-level spans ---

    def start_llm_span(self, model: str | None = None) -> None:
        """Start a supervisor:llm span (routing or synthesis)."""
        if not self.enabled or self._observation is None:
            return
        self._end_active_span()
        try:
            self._active_span = self._observation.start_observation(
                name="supervisor:llm",
                as_type="generation",
                model=model or self.metadata.get("model"),
            )
        except Exception:
            self._active_span = None

    def end_llm_span(self, output: Any = None, input: Any = None) -> None:
        """End the current supervisor:llm span with full input (prompts) and output."""
        if self._active_span is None:
            return
        try:
            self._active_span.update(input=input, output=output)
            self._active_span.end()
        except Exception:
            pass
        self._active_span = None

    # --- Sub-agent handoff spans ---

    def start_agent_span(self, agent_name: str) -> None:
        """Start a supervisor:handoff:<agent> span using OTel context nesting."""
        if not self.enabled:
            return
        client = get_langfuse()
        if client is None:
            return
        try:
            self._agent_span_ctx = client.start_as_current_observation(
                name=f"supervisor:handoff:{agent_name}",
                as_type="span",
                input=self.user_input,
            )
            self._agent_span = self._agent_span_ctx.__enter__()
        except Exception:
            self._agent_span = None
            self._agent_span_ctx = None

    def end_agent_span(self) -> None:
        """End the sub-agent handoff span."""
        self._end_sub_span()
        if self._agent_span_ctx is not None:
            try:
                self._agent_span_ctx.__exit__(None, None, None)
            except Exception:
                pass
        self._agent_span = None
        self._agent_span_ctx = None

    # --- Spans inside the sub-agent ---

    def start_sub_llm_span(self, agent_name: str, input: Any = None, model: str | None = None) -> None:
        """Start an <agent>:llm span nested inside the handoff with full prompt messages."""
        self._end_sub_span()
        client = get_langfuse()
        if client is None:
            return
        try:
            self._sub_span_ctx = client.start_as_current_observation(
                name=f"{agent_name}:llm",
                as_type="generation",
                input=input,
                model=model or self.metadata.get("model"),
            )
            self._sub_span = self._sub_span_ctx.__enter__()
        except Exception:
            self._sub_span = None
            self._sub_span_ctx = None

    def end_sub_llm_span(self, output: Any = None) -> None:
        """End the current sub-agent LLM span with the full response."""
        if self._sub_span is not None:
            try:
                self._sub_span.update(output=output)
            except Exception:
                pass
        if self._sub_span_ctx is not None:
            try:
                self._sub_span_ctx.__exit__(None, None, None)
            except Exception:
                pass
        self._sub_span = None
        self._sub_span_ctx = None

    def start_sub_tool_span(self, agent_name: str, tool_name: str, tool_input: Any = None) -> None:
        """Start an <agent>:tool:<name> span with tool arguments (e.g. SQL query)."""
        self._end_sub_span()
        client = get_langfuse()
        if client is None:
            return
        try:
            self._sub_span_ctx = client.start_as_current_observation(
                name=f"{agent_name}:tool:{tool_name}",
                as_type="tool",
                input=tool_input,
            )
            self._sub_span = self._sub_span_ctx.__enter__()
        except Exception:
            self._sub_span = None
            self._sub_span_ctx = None

    def end_sub_tool_span(self, output: Any = None) -> None:
        """End the current sub-agent tool span with the tool result."""
        if self._sub_span is not None:
            try:
                self._sub_span.update(output=output)
            except Exception:
                pass
        if self._sub_span_ctx is not None:
            try:
                self._sub_span_ctx.__exit__(None, None, None)
            except Exception:
                pass
        self._sub_span = None
        self._sub_span_ctx = None

    # --- Helpers ---

    def _end_active_span(self) -> None:
        if self._active_span is not None:
            try:
                self._active_span.end()
            except Exception:
                pass
            self._active_span = None

    def _end_sub_span(self) -> None:
        if self._sub_span_ctx is not None:
            try:
                self._sub_span_ctx.__exit__(None, None, None)
            except Exception:
                pass
        self._sub_span = None
        self._sub_span_ctx = None

    def set_output(self, output: str) -> None:
        """Set the final output on the root supervisor trace."""
        if self._observation is None:
            return
        try:
            self._observation.update(output=output)
        except Exception:
            pass

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        self._end_sub_span()
        self._end_active_span()
        if self._agent_span_ctx is not None:
            try:
                self._agent_span_ctx.__exit__(None, None, None)
            except Exception:
                pass
            self._agent_span = None
            self._agent_span_ctx = None
        if self._observation_ctx is not None:
            try:
                self._observation_ctx.__exit__(exc_type, exc_val, exc_tb)
            except Exception:
                pass
        if self._propagate_ctx is not None:
            try:
                self._propagate_ctx.__exit__(exc_type, exc_val, exc_tb)
            except Exception:
                pass
        return False
