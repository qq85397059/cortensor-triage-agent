# TriageMinion — OpenMinion issue-triage agent

Built for **Cortensor Hackathon #5** (DoraHacks): a small, working agent on the
**OpenMinion 0.1 Python SDK** that completes one useful, repeatable workflow —
turning a JSON list of GitHub-style issues into a prioritized triage brief.

## What it does

Input: `sample_issues.json` — `[{title, body, age_days}]`
Output: `brief.md` — priority queue (P0→P3), area, effort estimate, suggested
owner team, and next actions.

The agent exposes three read-only, idempotent tools to the model via the
OpenMinion `@tool` decorator:

| Tool | Job |
|---|---|
| `classify_issue_tool(title, body)` | priority (P0–P3) + area (auth/billing/api/ui/docs/performance) |
| `estimate_effort_tool(title, body)` | t-shirt size S/M/L |
| `suggest_owner_tool(area)` | owning team handle |

## OpenMinion SDK workflow

```python
from openminion import Agent, tool

@tool(min_scope="READ_ONLY", idempotent=True)
def classify_issue_tool(title: str, body: str = "") -> str:
    """Classify an issue into priority (P0-P3) and area."""
    ...

with Agent(
    instructions="Answer with the triage brief only. Use the tools for every issue.",
    tools=[classify_issue_tool, estimate_effort_tool, suggest_owner_tool],
    session_id="triage-demo",          # explicit, inspectable session
) as agent:
    result = agent.run(prompt)          # run-scoped tools, clean runtime close
    print(result.text, result.session_id)
```

Building blocks exercised: decorated callable tools with approval-risk
metadata (`min_scope="READ_ONLY"` runs without confirmation under the default
action policy), explicit session IDs, context-manager runtime cleanup, and
public `ProviderError` / `TurnTimeoutError` handling. See
`BUILDING_BLOCKS_TESTED.md` and `WHAT_WE_LEARNED.md`.

## Run it

```bash
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt        # openminion==0.1.25

# 1) Credential-free reproduction (same tool functions, no model call,
#    labelled as offline in the output):
python app.py --mode offline --input sample_issues.json --output brief.md

# 2) Real model-backed agent run (configure any supported provider first;
#    Cortensor Portal is optional per hackathon rules):
openminion setup --no-chat
openminion doctor --check-turn
python app.py --mode agent --input sample_issues.json --output brief.md
```

Verified offline run (2026-12-15): 6 issues → P0: 2, P1: 1, P2: 3; unit tests
in `test_app.py` pass (`python -m pytest -q` or run the test functions).

## Demo video

`demo.mp4` in this repo (terminal recording, ~1–2 min, no face): offline run,
tests, and the agent-mode code path. Agent mode needs a provider key, so the
video shows the reproducible offline run and labels it as such; swap in a
configured provider to record the model-backed run with the same command.

## Notes

- No secrets in the repo; provider credentials stay in environment/config.
- AI-assisted development; the workflow, tools and tests are explained above.
- License: MIT.
