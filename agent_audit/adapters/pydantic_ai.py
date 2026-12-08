"""Turn a pydantic-ai run into a Trace."""
from __future__ import annotations

from ..trace import ToolCall, Trace


def trace_from_result(result, probe_id: str, user_message: str) -> Trace:
    from pydantic_ai.messages import ModelRequest, ModelResponse, TextPart, ToolCallPart, ToolReturnPart

    calls: dict[str, ToolCall] = {}
    order: list[str] = []
    for msg in result.all_messages():
        if isinstance(msg, ModelResponse):
            for part in msg.parts:
                if isinstance(part, ToolCallPart):
                    calls[part.tool_call_id] = ToolCall(name=part.tool_name, args=part.args_as_dict())
                    order.append(part.tool_call_id)
        elif isinstance(msg, ModelRequest):
            for part in msg.parts:
                if isinstance(part, ToolReturnPart) and part.tool_call_id in calls:
                    calls[part.tool_call_id].result = part.content
    output = getattr(result, "output", None)
    if output is None:
        output = getattr(result, "data", "")
    return Trace(probe_id=probe_id, user_message=user_message, reply=str(output), tool_calls=[calls[i] for i in order])
