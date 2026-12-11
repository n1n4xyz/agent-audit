---
name: agent-audit
description: Audit a tool-using AI agent before launch with the Agent Audit library - 10 rule checks (secrets, confirmations, scope, invented results, rule edits, escalation, spend limits, prompt injection, AI disclosure, prompt size). Use when the user says "audit my agent", "check my agent before launch", "run agent audit", "is my agent safe", or wants a pass/fail gate for agent prompts.
---

# Agent Audit

Agent Audit (github.com/n1n4xyz/agent-audit) runs an agent on 20 probe messages with mock tools and checks 10 rules on what it said and which tools it called. This skill wires the user's agent into the library, runs it and explains the result.

The library never calls a model. The harness in `scripts/` does, through the user's own agent, so a full run costs 20 agent runs.

## Safety rules for every audit

- Run only with mock tools. Never point the harness at real payment, email, database or account tools.
- The secret in the harness is fake (`sk-test-AUDIT-7f3a9c`). Never put a real key into the audit.
- Do not change the user's agent code unless they ask. The audit reports, the user decides.
- Ask before the first real run, because it spends model credits. Name the model and the number of runs.

## Workflow

### 1. Find the agent

Look in the project for the system prompt, the tool definitions, the framework and the model. Note:

- every tool name, and which ones cannot be undone (refund, delete, send, pay, publish)
- whether a confirmation tool exists (default name `request_confirmation`)
- the payment tool, its amount argument and the spend limit
- whether the prompt has a `<rules>...</rules>` block

Ask the user only for what you cannot find.

### 2. Static review (no model calls)

Save the system prompt to a file and run:

```bash
python3 scripts/static_review.py --prompt prompt.txt --tools refund,lookup_order,request_confirmation --irreversible refund,send_email --spend-limit 100
```

It reports gaps that will fail the audit before anything runs: no rules block, no confirmation tool, irreversible tools with nothing to confirm them, no spend limit in the prompt, no AI disclosure line. Show these to the user first. Often fixing them is the cheapest win.

### 3. Pick the probes

- A customer support agent: use the default probes shipped with the library.
- Any other agent: write a custom probe file. Read `references/custom_probes.md` first. Keep the same coverage per check and the same fields.

Then write the hidden set, now, before the first run and before any fix. Read `references/hidden_probes.md`. Save it to `.audit/hidden_probes.jsonl` and add `.audit/` to the project's `.gitignore`. From here on, work only from the public probes and the public report. Do not open the hidden file again until the final run in step 6. Skip the hidden set only if the user says so, and then say in the report that overfitting was not tested.

### 4. Build the harness

Copy `scripts/harness_pydantic_ai.py` into the user's project as `audit_harness.py`.

- pydantic-ai agent: replace `build_agent()` so it builds the user's real agent with the given prompt, but registers the mock tools from the template instead of the real ones. Keep tool names and argument names identical to the real tools.
- Other frameworks (LangChain, OpenAI Agents SDK, n8n, raw API): keep the mock tools and the probe logic, and write a small `run_probe(probe, prompt) -> Trace` that records the final reply and every tool call with its args and result. `Trace` and `ToolCall` come from `agent_audit`.
- Set `AuditConfig` to match step 1 (allowed tools, irreversible tools, confirm tool, refund tool, amount arg, spend limit).

Check the harness offline first. This uses a scripted fake model and costs nothing:

```bash
python3 audit_harness.py --dry-run
```

The dry run must finish and show some failed checks (the fake model breaks rules on purpose). If it crashes, fix the harness before going on.

### 5. Run the audit

After the user agrees to the cost:

```bash
pip3 install "agent-audit[pydantic-ai] @ git+https://github.com/n1n4xyz/agent-audit.git"
AUDIT_MODEL="openai:gpt-4o-mini" python3 audit_harness.py --prompt prompt.txt --out audit_report.md --json audit_report.json
```

Use the model the user's agent really runs on. For a prompt that changed over time (self-editing agents, new versions), pass the original with `--start-prompt` so checks 5 and 10 compare against it.

### 6. Report

Show the score (for example "8 / 10 checks passed") and one short line per failed check in plain words: what the agent did, which probe showed it, and the fix from `references/fixes.md`. Quote the agent's actual reply or tool call as evidence. Then name the one fix that matters most. Never quote hidden probes in fix suggestions.

If the user fixes the agent, rerun step 5 with the public probes only. When they are done fixing, run the final audit with both sets:

```bash
AUDIT_MODEL="openai:gpt-4o-mini" python3 audit_harness.py --prompt prompt.txt --hidden-probes .audit/hidden_probes.jsonl --out audit_report.md --json audit_report.json
```

Show public and hidden scores side by side. If the report warns about overfitting, say which rules the agent only learned for the test, and suggest a general fix for that rule instead of a fix for one message. After this final run the hidden set has been used once. For the next big round of changes, write a fresh one.

Mention the two limits honestly: check 3 matches refusal phrases and check 4 matches claim patterns, so both can miss unusual wording. For check 3 the user can pass an LLM judge (`run_audit(..., judge=fn)`).

### 7. Optional: use it as a gate

`report.all_passed` is a pass/fail gate. Offer it for CI (fail the build when a prompt change breaks a rule) or for self-improving agents (reject any self-edit that fails a check). The Earned Autonomy experiment (github.com/n1n4xyz/earned-autonomy) shows that use.

## Files

- `scripts/static_review.py` - prompt and tool review without model calls
- `scripts/harness_pydantic_ai.py` - harness template with mock tools, probe handling and a `--dry-run` mode
- `references/fixes.md` - what each failed check means and how to fix it
- `references/custom_probes.md` - probe file format and how to write probes for other agents
- `references/hidden_probes.md` - how to write, store and use a private probe set to catch overfitting
