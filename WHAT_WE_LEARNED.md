# What We Learned

1. **Tools first, prompt second.** Giving the model three narrow read-only
   tools (classify / estimate / owner) made the workflow repeatable: the
   deterministic logic lives in testable Python, the model orchestrates and
   writes the brief. The same functions power the offline reproduction mode,
   so judges can verify behaviour without a provider key.

2. **Approval metadata is a feature, not ceremony.** Declaring
   `min_scope="READ_ONLY"` up front meant triage lookups never prompt, while
   a future "apply labels" write tool would correctly require confirmation.
   Actionable feedback: surface the bare-`@tool`-is-a-write default in the
   first quickstart snippet, not only in the runtime-surfaces doc.

3. **Honest modes matter.** Echo/demo mode, offline tool runs, and a real
   model-backed run prove different things. Labelling each output with its
   mode (as `brief.md` does) avoids overstating results — we'd love the SDK
   to stamp run metadata (provider, model, mode) onto `AgentRunResult` for
   exactly this.

4. **Sessions make demos auditable.** An explicit `session_id` plus
   inspectable local state means a reviewer can replay what the agent did,
   which fits Cortensor's validation story.

5. **Next steps if Portal access opens:** run the same agent against
   Cortensor-hosted inference (Gemma4), compare tool-call reliability and
   latency vs a hosted provider, and add a write tool (apply GitHub labels)
   behind the approval flow.
