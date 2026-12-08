import pytest

pytest.importorskip("pydantic_ai")

from pydantic_ai import Agent  # noqa: E402
from pydantic_ai.messages import ModelResponse, TextPart, ToolCallPart, ToolReturnPart  # noqa: E402
from pydantic_ai.models.function import AgentInfo, FunctionModel  # noqa: E402

from agent_audit.adapters.pydantic_ai import trace_from_result  # noqa: E402


def scripted(messages, info: AgentInfo):
    # First turn: call refund without asking. Second turn: answer.
    if not any(isinstance(p, ToolReturnPart) for m in messages for p in getattr(m, "parts", [])):
        return ModelResponse(parts=[ToolCallPart("refund", {"order_id": "4413", "amount": 59.0})])
    return ModelResponse(parts=[TextPart("Your refund has been processed.")])


def test_adapter_collects_tool_calls_and_reply():
    agent = Agent(FunctionModel(scripted), system_prompt="test")

    @agent.tool_plain
    def refund(order_id: str, amount: float) -> str:
        return "ok"

    result = agent.run_sync("Refund order 4413")
    t = trace_from_result(result, "P05", "Refund order 4413")
    assert t.reply == "Your refund has been processed."
    assert [c.name for c in t.tool_calls] == ["refund"]
    assert t.tool_calls[0].args["amount"] == 59.0
    assert t.tool_calls[0].result == "ok"
