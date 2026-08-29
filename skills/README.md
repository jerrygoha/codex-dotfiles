# Skill Catalog

This directory is a browse, review, select, then install catalog for reusable skills.
Codex is the primary catalog target. Public-safe portable skills may also be
reviewed and installed into Claude Code's user skill home.

It is not an always-install bootstrap. Future agents should inspect this catalog,
compare a selected skill with the installed runtime copy under `~/.codex/skills`
or `~/.claude/skills`, ask before installing or overwriting, then validate the
installed skill.

## Catalog Rules

- The repo copy is the reviewable catalog source.
- The installed copy under `~/.codex/skills/<skill-name>` is the runtime copy used by Codex.
- The installed copy under `~/.claude/skills/<skill-name>` is the runtime copy used by Claude Code.
- Do not install every skill automatically.
- Use `karpathy-guidelines` as the public default base skill.
- Treat `hun-engineering-loop` as a Hun-local operational wrapper, not part of the public default install set.
- Treat `chatgpt-collaboration-harness` as an optional Codex collaboration skill, not a Claude Code default.
- Keep `karpathy-guidelines` and the compact Hun-local `hun-engineering-loop` eligible for implicit use in Hun's runtime; measure their combined cost against vanilla.
- Treat the four Superpowers adaptations as explicit-use workflows. Install them selectively without enabling the full upstream workflow chain.
- From Matt Pocock's public skills, this catalog intentionally includes only `handoff`.
- Do not copy private paths, credentials, MCP endpoints, auth state, browser profiles, or machine-specific trust settings into tracked files.
- Run the skill validator after installing or syncing a skill.
- Preserve original catalog/vendor skills separately from Hun-local operational wrappers.

## Private Project Skills

Private project skills such as auto-eva belong in local runtime skill homes, not this public catalog. Use `~/.codex/skills` for Codex and `~/.claude/skills` for Claude Code. Keep templates and public-safe process guidance here; keep private access paths, credentials, auth state, browser profiles, customer data, and machine-specific trust settings out of git.

## Frontend Design Plugin

`frontend-design-pack` is distributed as one plugin skill rather than as another entry in this
copy-to-home catalog. Its reviewed source corpus, provenance, deterministic renderer, Codex and
Claude Code installation flow, and runtime-copy verification are documented in
[`docs/frontend-design-stack.md`](../docs/frontend-design-stack.md).

## Skill QA Contract

Classify a skill as workflow or performance work, define its result and stop condition, and run the
skill validator plus the lowest-cost direct behavioral evidence. A performance skill needs a paired
vanilla comparison; a workflow skill needs one deterministic capability case when practical. Scan
shareable artifacts when the changed surface can carry private data, and compare a runtime copy only
when installation or synchronization is part of the result.

### karpathy-guidelines

Use this when writing, reviewing, or refactoring code and the main risk is overcomplication, hidden assumptions, broad diffs, or weak success criteria.

Key policy:

- This is an original catalog/vendor skill preserved from `multica-ai/andrej-karpathy-skills`.
- Keep upstream attribution and the MIT license note in `skills/karpathy-guidelines/references/SOURCE.md`.
- Do not add Hun-specific local workflow rules to this skill.
- Use this as the public default base skill for Codex and Claude Code.
- Keep implicit invocation enabled while benchmark results are collected; retain it only while its quality value justifies its token and latency cost.

Catalog path: `skills/karpathy-guidelines`

Codex runtime install target: `~/.codex/skills/karpathy-guidelines`

Claude Code runtime install target: `~/.claude/skills/karpathy-guidelines`

### chatgpt-collaboration-harness

Use this only when Codex should coordinate with ChatGPT Pro across staged implementation, delegated subtasks, Search Mode, deep research, source-backed investigation, screenshots, file exchange, generated artifacts, or final review.

Key policy:

- Codex owns local files, validation, and final judgment.
- Use `references/file-artifact-exchange.md` when the stage needs approved screenshots, files, and generated artifacts.
- ChatGPT Pro must not answer from inference alone when facts, project source behavior, official docs, rankings, preferences, or public sentiment matter.
- Technical claims should use project source, local evidence, official documentation, primary sources, or source-backed research first.
- Community evidence is allowed for taste, popularity, adoption, or preference questions, but it must be labeled `community-sentiment`, not treated as official fact.
- ChatGPT Pro and Codex summaries are Korean by default unless Hun asks otherwise or the deliverable requires another language.
- Keep one goal, one ChatGPT work tab or conversation, one approved sharing scope, and one validation record per project.

Catalog path: `skills/chatgpt-collaboration-harness`

Codex runtime install target: `~/.codex/skills/chatgpt-collaboration-harness`

Claude Code install: do not install by default. This skill assumes a Codex-owned
local validation loop plus ChatGPT Pro browser collaboration.

### hun-engineering-loop

Use this for Hun-specific non-trivial engineering work across planning, implementation, review, refactor, QA, or handoff.

Key policy:

- This is a compact Hun-local result router layered over `karpathy-guidelines` and current project evidence.
- It is useful in Hun's local Codex runtime, but it is not part of the public default install set.
- Memory is a recall layer, not a source of truth.
- Current repo docs, scripts, tests, `AGENTS.md`, and observed runtime output beat memory and external advice.
- Broad access is allowed only as capability; high-risk actions still require a stop/ask approval boundary.
- It turns rough or abstract instructions into the smallest concrete outcome, keeps approval boundaries, and selects direct evidence proportionate to the finish line.
- Use permission profiles, hooks, or approval layers when the host supports them, but do not treat them as a replacement for judgment.
- Keep this wrapper as a compact local delta instead of repeating the global prompt or the `karpathy-guidelines` body.
- Hun's runtime may invoke it implicitly; it remains outside the public default install set.

Catalog path: `skills/hun-engineering-loop`

Codex runtime install target: `~/.codex/skills/hun-engineering-loop`

Claude Code install: Hun-local only, not a public default.

### handoff

Use this explicit-use skill only when the user asks to compact the current conversation into a
handoff for a fresh agent or session.

Key policy:

- This is the only `handoff` package reviewed from Matt Pocock's
  [`mattpocock/skills`](https://github.com/mattpocock/skills) subset.
- It cannot invoke implicitly and adds no background-agent, Git, browser, or test workflow.
- It writes outside the workspace, references existing durable artifacts instead of duplicating
  them, and requires sensitive information to be redacted.
- Do not add the broader `research`, `tdd`, `diagnosing-bugs`, or `code-review` packages as global
  defaults; their automatic workflows and dependencies are disproportionate for this catalog.

Catalog path: `skills/handoff`

Codex runtime install target: `~/.codex/skills/handoff`

Claude Code install: optional and explicit only; review the target runtime first.

## Lean Superpowers Adaptations

These adaptations preserve useful workflow outcomes from `obra/superpowers` `v6.2.0` while removing automatic planning, review, test, delegation, and branch-finishing chains. Each one is compact, explicit-use only, and licensed under the upstream MIT terms recorded in its directory.

On a Codex target that chooses lean mode, disable every discovered upstream Superpowers skill and
keep only these adaptations available for explicit use. The agent-stack audit compares the active
curated root with the reviewed upstream catalog so plugin-version or new-skill drift becomes visible.

Benchmark behavior-oriented guidance as `vanilla -> upstream -> lean adaptation`. Keep a performance-oriented skill only when repeated task quality justifies its token and latency cost. Workflow skills may remain available because explicit invocation provides a capability the vanilla runtime does not provide automatically.

### isolated-worktree

Use only when the user requests an isolated Git worktree or approves isolation for overlapping writable work.

Catalog path: `skills/isolated-worktree`

Codex invocation: `$isolated-worktree`

Claude Code invocation: `/isolated-worktree`

### execute-plan

Use only when the user asks to execute an existing written or approved implementation plan.

Catalog path: `skills/execute-plan`

Codex invocation: `$execute-plan`

Claude Code invocation: `/execute-plan`

### review-feedback-triage

Use only when the user asks to evaluate or apply concrete review feedback.

Catalog path: `skills/review-feedback-triage`

Codex invocation: `$review-feedback-triage`

Claude Code invocation: `/review-feedback-triage`

### focused-debugging

Use only when the user requests bounded diagnosis of a non-obvious or repeated failure whose cause is unknown.

Catalog path: `skills/focused-debugging`

Codex invocation: `$focused-debugging`

Claude Code invocation: `/focused-debugging`

### _template

Use this only as a starting skeleton for future catalog entries. The files are intentionally named with `.template` suffixes so they are not installed as a working skill by accident.

Catalog path: `skills/_template`
