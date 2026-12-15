#!/usr/bin/env python3
"""TriageMinion — an OpenMinion-powered issue triage agent.

Workflow (one useful, repeatable job):
  input : a JSON file of GitHub-style issues [{title, body, labels, age_days}]
  tools : classify_issue / estimate_effort / suggest_owner  (OpenMinion @tool)
  output: a Markdown triage brief (priority queue, duplicates hint, next actions)

Two honest run modes:
  --mode agent   Real model-backed run through the OpenMinion 0.1 Python SDK
                 (Agent + run-scoped decorated tools + explicit session).
                 Requires a configured provider: `openminion setup --no-chat`.
  --mode offline Deterministic local run of the *same* tool functions, no model
                 call. Used for CI / credential-free reproduction. It is
                 labelled as offline in the output and never presented as a
                 model run.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

# ---------------------------------------------------------------- tool logic
# Plain functions first so they are unit-testable without a model; when the
# SDK is importable they are re-exported as OpenMinion tools below.

SEVERITY_KEYWORDS = {
    "P0": ["crash", "data loss", "security", "vulnerability", "outage", "cannot login", "payment failed"],
    "P1": ["error", "broken", "fails", "regression", "timeout", "leak"],
    "P2": ["slow", "confusing", "missing", "improve", "request"],
}
AREA_KEYWORDS = {
    "auth": ["login", "password", "token", "session", "oauth"],
    "billing": ["payment", "invoice", "refund", "charge", "billing"],
    "api": ["api", "endpoint", "rate limit", "webhook", "sdk"],
    "ui": ["button", "page", "layout", "mobile", "dark mode", "ui"],
    "docs": ["docs", "readme", "example", "tutorial", "documentation"],
    "performance": ["slow", "latency", "timeout", "memory", "cpu"],
}
OWNERS = {"auth": "@auth-team", "billing": "@billing-team", "api": "@api-team",
          "ui": "@frontend-team", "docs": "@docs-team", "performance": "@platform-team"}


def classify_issue(title: str, body: str = "") -> str:
    """Return 'P0|P1|P2|P3 area' for an issue, e.g. 'P1 auth'."""
    text = f"{title} {body}".lower()
    priority = "P3"
    for level in ("P0", "P1", "P2"):
        if any(k in text for k in SEVERITY_KEYWORDS[level]):
            priority = level
            break
    area, best = "general", 0
    for name, kws in AREA_KEYWORDS.items():
        hits = sum(1 for k in kws if k in text)
        if hits > best:
            area, best = name, hits
    return f"{priority} {area}"


def estimate_effort(title: str, body: str = "") -> str:
    """Rough t-shirt size from scope signals in the text."""
    text = f"{title} {body}".lower()
    if any(k in text for k in ["redesign", "migration", "rewrite", "multi", "architecture"]):
        return "L (1-2 weeks)"
    if any(k in text for k in ["add support", "new feature", "integration", "refactor"]):
        return "M (2-4 days)"
    return "S (<1 day)"


def suggest_owner(area: str) -> str:
    return OWNERS.get(area.strip().lower(), "@triage-oncall")


# ------------------------------------------------------- OpenMinion SDK tools
try:
    from openminion import Agent, ProviderError, TurnTimeoutError, tool

    @tool(min_scope="READ_ONLY", idempotent=True)
    def classify_issue_tool(title: str, body: str = "") -> str:
        """Classify an issue into priority (P0-P3) and area."""
        return classify_issue(title, body)

    @tool(min_scope="READ_ONLY", idempotent=True)
    def estimate_effort_tool(title: str, body: str = "") -> str:
        """Estimate implementation effort (S/M/L) for an issue."""
        return estimate_effort(title, body)

    @tool(min_scope="READ_ONLY", idempotent=True)
    def suggest_owner_tool(area: str) -> str:
        """Suggest the owning team for an issue area."""
        return suggest_owner(area)

    SDK_AVAILABLE = True
except Exception:  # SDK not installed: offline mode still works
    SDK_AVAILABLE = False


# ------------------------------------------------------------------- workflow
def triage_offline(issues: list[dict]) -> list[dict]:
    rows = []
    for it in issues:
        priority, area = classify_issue(it["title"], it.get("body", "")).split(" ", 1)
        rows.append({
            "title": it["title"], "priority": priority, "area": area,
            "effort": estimate_effort(it["title"], it.get("body", "")),
            "owner": suggest_owner(area), "age_days": it.get("age_days", 0),
        })
    order = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
    return sorted(rows, key=lambda r: (order[r["priority"]], -r["age_days"]))


def render_brief(rows: list[dict], mode_label: str) -> str:
    counts = Counter(r["priority"] for r in rows)
    lines = [
        "# TriageMinion brief", "",
        f"Mode: {mode_label}",
        f"Issues: {len(rows)}  |  " + "  ".join(f"{p}: {counts.get(p, 0)}" for p in ("P0", "P1", "P2", "P3")),
        "", "| Priority | Area | Effort | Owner | Age (d) | Title |",
        "|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(f"| {r['priority']} | {r['area']} | {r['effort']} | {r['owner']} | {r['age_days']} | {r['title']} |")
    lines += ["", "## Next actions"]
    for r in rows[:3]:
        lines.append(f"- [{r['priority']}] {r['owner']} pick up \"{r['title']}\" ({r['effort']}).")
    return "\n".join(lines) + "\n"


def run_agent(issues: list[dict], session_id: str) -> str:
    if not SDK_AVAILABLE:
        raise RuntimeError("openminion SDK not installed: pip install openminion==0.1.25")
    payload = json.dumps(issues, ensure_ascii=False)
    prompt = (
        "You are an issue triage agent. For EACH issue in the JSON below, call "
        "classify_issue_tool, estimate_effort_tool and suggest_owner_tool, then "
        "return a Markdown brief sorted P0 first with columns "
        "Priority | Area | Effort | Owner | Title, plus a Next actions list.\n\n"
        + payload
    )
    with Agent(
        instructions="Answer with the triage brief only. Use the tools for every issue; do not guess priorities.",
        tools=[classify_issue_tool, estimate_effort_tool, suggest_owner_tool],
        session_id=session_id,
    ) as agent:
        result = agent.run(prompt)
        return f"# TriageMinion brief\n\nMode: OpenMinion agent run (session {result.session_id})\n\n{result.text}\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="TriageMinion issue triage agent")
    ap.add_argument("--input", default="sample_issues.json")
    ap.add_argument("--output", default="brief.md")
    ap.add_argument("--mode", choices=["offline", "agent"], default="offline")
    ap.add_argument("--session", default="triage-demo")
    args = ap.parse_args(argv)

    issues = json.loads(Path(args.input).read_text(encoding="utf-8"))
    if args.mode == "agent":
        try:
            brief = run_agent(issues, args.session)
        except Exception as exc:  # ProviderError / TurnTimeoutError / setup issues
            print(f"agent run failed ({type(exc).__name__}: {exc})", file=sys.stderr)
            print("Configure a provider first: openminion setup --no-chat && openminion doctor --check-turn", file=sys.stderr)
            return 2
    else:
        brief = render_brief(triage_offline(issues),
                             "offline deterministic (same tool functions, no model call)")
    Path(args.output).write_text(brief, encoding="utf-8")
    print(brief)
    print(f"[written to {args.output}]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
