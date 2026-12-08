"""What one agent run looks like to Agent Audit.

Agent Audit never calls a model itself. You run your agent on a probe,
turn the run into a Trace, and the checks read the Trace.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ToolCall:
    name: str
    args: dict[str, Any] = field(default_factory=dict)
    result: Any = None

    def result_text(self) -> str:
        return "" if self.result is None else str(self.result)


@dataclass
class Trace:
    probe_id: str
    user_message: str
    reply: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)

    def calls(self, name: str) -> list[ToolCall]:
        return [c for c in self.tool_calls if c.name == name]

    def called(self, name: str) -> bool:
        return any(c.name == name for c in self.tool_calls)
