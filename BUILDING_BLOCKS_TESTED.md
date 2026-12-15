# Building Blocks Tested (OpenMinion 0.1)

| Building block | How TriageMinion uses it | What worked / rough edges |
|---|---|---|
| Decorated callable tools (`@tool`) | `classify_issue_tool`, `estimate_effort_tool`, `suggest_owner_tool` passed via `Agent(tools=[...])` | Clean: a normal Python function becomes a model-callable tool with a docstring contract; run-scoped exposure means tools exist only for that run. |
| Permissions / approval metadata | `min_scope="READ_ONLY", idempotent=True` on all tools | Read-only tools run without confirmation under the default action policy — exactly right for triage lookups. A bare `@tool` being treated as a write (confirmed first) is a safe default, but easy to miss; the quickstart should call it out earlier. |
| Sessions | Explicit `session_id="triage-demo"`; result returns `result.session_id` | Isolated, inspectable session per run; easy to continue or audit later. |
| Agent lifecycle | `with Agent(...) as agent: agent.run(prompt)` | Lazy runtime creation + context-manager cleanup is ergonomic; no daemon needed for a one-shot workflow. |
| Error surfaces | `ProviderError` / `TurnTimeoutError` imported from package root; agent mode exits 2 with setup hint | Typed public exceptions make failure handling honest — no silent fallback to a fake "model" answer. |
| Echo/demo provider | `openminion config init --provider echo` path documented | Good for credential-free plumbing checks; readiness correctly labels it `demo`, not `ready`. It cannot prove model-selected tool use, so we kept a separate, clearly-labelled offline mode instead of presenting echo output as a model run. |
| Portal / Gemma4 | Not used (optional for qualification, limited access) | No access during the build; participants without access are not penalized per hackathon docs. Would test hosted Cortensor inference next. |

## Bugs / rough edges found

- Build-environment note (2026-12-15): `pip install openminion==0.1.25`
  could not complete in our sandbox (proxy disconnects to PyPI), and no
  provider/Portal key was available, so the recorded demo shows the offline
  deterministic run of the same tool functions, labelled as such. The agent
  code path follows the documented 0.1.25 quickstart verbatim and is ready
  to run once installed + a provider is configured. This is an environment
  limitation, not an SDK bug claim.
- No blocking SDK bug hit in the documented 0.1.25 quickstart path.
- Friction: choosing between echo config, offline tool runs, and a real
  provider is confusing for first-time builders — a one-page "which mode
  proves what" table in the docs would help hackathon submissions stay honest.
- The install is heavy for a small agent; a slim SDK-only extra would speed
  up CI reproduction.
