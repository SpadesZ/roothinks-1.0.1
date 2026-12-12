# Roothinks agent instructions

## Onboarding order (start here)

1. Read `docs/SAI.md` (active spec v1.1.0 + v1.1.1 + v1.1.2; §8 lists proposals, including the commercial-grade v1.2.0 candidate, which is PROPOSED and not active).
2. Read `PROJECT_STATE.md` (the single dynamic status entry point: branch, SHA, CI, reviews, pending Owner decisions, write ownership, handoff).
3. Verify the branch and SHA against `PROJECT_STATE.md`; report and reconcile any difference with evidence.
4. Do only the next authorized task. Never merge, push to `main`, activate a proposed spec, or lower acceptance criteria.

If the CodeGraph or Rickie Second Brain tools below are not available in your environment (for example a fresh cloud agent), do not stop: use `rg` and direct file reads instead, and say in your report that those tools were not available.

## CodeGraph-first code exploration

- Before non-trivial code analysis, debugging, refactoring, or editing, check the CodeGraph index and use `codegraph_context` for the first structural lookup.
- Use `codegraph_trace` for end-to-end call paths and `codegraph_impact` before changing shared symbols. Use raw `rg`/file reads only for exact confirmation, unindexed templates/static assets, or runtime evidence.
- After source edits, allow the watcher to catch up or run `codegraph sync` before trusting graph results. CodeGraph supplements tests; it does not replace them.
- `.codegraph/` is a local, rebuildable cache and must never be committed.

## Rickie Second Brain

- Before non-trivial planning, architecture, debugging, review, research, or consequential decisions, call Rickie `brain_context` with the current task, repository path, and facets covering mechanism, trade-offs, pitfalls, and verification.
- Treat returned memories as prior evidence. Verify drift-prone repository and deployment facts against live source/runtime state.
- Respect the MCP privacy gate: do not bypass blocked content or read raw/sourcecard/review material directly. Second Brain access is read-only unless the user explicitly requests a separate curation workflow.

## Repository safety

- Preserve the dirty worktree and unrelated user changes.
- Do not index, copy, commit, or expose `.env`, `data/`, runtime databases, papers, logs, model files, or other ignored local artifacts.
