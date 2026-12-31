# thinking/

Public design notes for `sunaba-cli`.

This folder is where we work in the open: research summaries, design
explorations, and consultation briefs that drive non-trivial changes to the
project. We treat these documents as **harness-as-code**: they go through PR
review like any other artifact, they cite sources, and they record *why* a
design decision was made — not just *what* changed.

The bar for landing a doc here:

- **Self-contained.** A reader who has not seen the conversation can follow it.
- **Sourced.** External claims link to the original article or repo.
- **Decision-oriented.** Every doc ends with a concrete proposal or a
  documented "we considered this and rejected it because…".

## Index

- [`2026-05-09-harness-engineering/`](2026-05-09-harness-engineering/) —
  applying harness-engineering principles (OpenAI, Martin Fowler, HumanLayer,
  Addy Osmani, Red Hat) to sunaba's generated agent scaffolding.
- [`2026-05-09-secrets-management/`](2026-05-09-secrets-management/) —
  expanding the generated `.gitignore`, adding a `pre-commit` /
  `gitleaks` opt-in stack, and documenting the per-cloud "key behind a
  proxy" pattern (Vercel, Firebase, AWS, GCP, plus the
  Azure Foundry → APIM → Gemini → Cosmos flow in detail).
- [`2026-05-09-stack-aware-agent-files/`](2026-05-09-stack-aware-agent-files/) —
  making the generated `AGENTS.md` / `CLAUDE.md` / `GEMINI.md` /
  `skills.md` reflect the stacks the user actually selected, instead
  of shipping a static union of every possible tool. Lands per-stack
  fragments, a `docs/agents/<stack>.md` canonical detail page, an
  optional Claude skills mirror, and a registry-flagged `sync` mode.
- [`2026-05-09-rules-and-autonomy/`](2026-05-09-rules-and-autonomy/) —
  adding two new opt-in stacks: `--stack rules` (multi-target
  path-scoped rule files for Claude / Cursor / Codex / Gemini) and
  `--stack autopilot` (structured Stop-hook re-engage with budget
  caps, branch protection, subagent dispatch protocol, checkpoints).
  Codex CLI gets first-class subagent / hook templates alongside
  Claude; Gemini is the honest gap.
- [`2026-05-09-multi-agent-orchestration/`](2026-05-09-multi-agent-orchestration/) —
  cooperative parallel-agent coordination: shared YAML task list at
  `.agents/multi-agent/tasks.yaml`, hybrid `owns:`-based conflict
  avoidance, default cohort cap = 4, `flock`-protected helper script
  for atomic claims, sharding flowchart that defaults to serial.
  Templates only — coordination is cooperative, not enforced.
- [`2026-05-22-e2e-evidence-artifacts/`](2026-05-22-e2e-evidence-artifacts/) —
  making agent-driven browser verification a durable, committed
  artifact: a dated `evidence/e2e/YYYY-MM-DD-<slug>/` run folder with
  curated screenshots and a schema'd `README.md` run report. Folds
  into the existing `playwright` stack, adds the missing `playwright`
  agent fragment, wires the Playwright MCP `--output-dir` to a
  gitignored scratch path, and caps committed PNGs by curation +
  retention. Cooperative convention — templates only.
- [`2026-05-26-enterprise-development/`](2026-05-26-enterprise-development/) —
  a standalone Japanese essay on doing large-scale enterprise
  system development under AI-driven coding agents. Ships an
  `AGENT.md` skeleton, a task-handoff template, a quality-gate
  pipeline diagram, and a 16-row "minimum documents" list. Now
  under review (see next entry).
- [`2026-05-26-enterprise-development-improvements/`](2026-05-26-enterprise-development-improvements/) —
  second-pass review of the essay above. Codex `gpt-5.5` and
  Gemini `gemini-3-flash-preview` converge on eight decisions:
  reframe the thesis to "context architecture + verification
  architecture", replace §2's waterfall flowchart with a
  four-loop lifecycle, consolidate the three layered-context
  sections into one, add eight inline citations, replace both
  prose tables with a checklist matrix + a `docs/` skeleton,
  add three new quality gates (evals, agent security, agent
  observability), keep the essay project-agnostic with a
  separate sunaba-mapping companion, and translate to English
  with a Japanese mirror.
- [`2026-06-07-antigravity-cli-migration/`](2026-06-07-antigravity-cli-migration/) —
  migrating the scaffold's Gemini CLI integration to Google's
  **Antigravity CLI** (`agy`, the Gemini CLI successor; Gemini CLI
  stops serving on 2026-06-18). Codex `gpt-5.5` and Gemini
  `gemini-3-flash-preview` concur: stop generating `GEMINI.md`
  (agy reads `AGENTS.md`), keep the internal `"gemini"` token for
  back-compat, delegate to agy via headless `agy -p`, swap the
  bootstrap installer, drop the `gemini-cli` MCP server, and rewrite
  the autopilot doc as status-and-caveats. Implemented + tested.
- [`2026-09-24-maruda-adoption/`](2026-09-24-maruda-adoption/) —
  adopting ideas from [northraystudio/maruda](https://github.com/northraystudio/maruda)
  (MIT) in phases. Phase 1 (implemented) fixes a critical bug: the
  generated `.gitleaks.toml` disabled gitleaks' default rules, so
  `--stack secrets` detected nothing. It also replaces
  `gitleaks-action` (license key required on org repos) with a
  checksum-verified binary, SHA-pins every action, scans PR ranges and
  full history on push, fails closed when git errors (gitleaks#2129),
  and adds real-binary tests, a SHA-pin audit, and a `sunaba sync`
  warning for affected projects. Codex `gpt-5.5` and fugu
  `fugu-ultra-v1.1` reviewed. Phase 2 is the next entry; Phase 3
  (security-review skills) is planned.
- [`2026-09-24-security-ci-gates/`](2026-09-24-security-ci-gates/) —
  opt-in `--stack security-ci`: Semgrep SAST that actually blocks
  (maruda's lacked `--error`), from a digest-pinned image; Trivy for
  every lockfile type from a checksum- and Sigstore-verified binary
  (after the March 2026 Trivy compromise), informational until the
  `SUNABA_TRIVY_BLOCKING` repository variable is set; and
  `scripts/protect-branch.sh`, which requires the checks through a
  ruleset on the default and integration branches only after a
  preflight shows they passed, bound to GitHub Actions. sunaba runs
  the workflow on itself. fugu `fugu-ultra-v1.1` and Codex `gpt-5.5`
  reviewed.
- [`2026-11-21-maruda-followup/`](2026-11-21-maruda-followup/) —
  what changed in maruda (to 0.4.6) and sakuda since the adoption, and
  what sunaba takes: LF-pinned scripts in generated projects, guidance
  against mass assignment in the Next.js rules, and project Semgrep
  rules in `.semgrep/` for the security-ci gate (fixtures excluded with
  `--exclude`, not a generated `.semgrepignore`). Records why maruda's
  shared mass-assignment rule is not bundled, and what to start
  Phases 3–4 from.
- [`2026-12-31-aivss-review/`](2026-12-31-aivss-review/) —
  what sunaba takes from OWASP AIVSS v1.0: none of the scoring, but its
  questions exposed autopilot gates that never ran or passed without
  checking anything. Records what was deferred and rejected.

## Implementation order

The four proposals interlock. Recommended landing order:

1. **harness-engineering** — introduces the `_files` mechanism, the
   `--stack harness` itself, and the rebuild-orphan reporting code
   path. Everything else depends on this.
2. **stack-aware-agent-files** — adds `_build_agent_files()` and
   per-stack Markdown fragments. Uses `_files` ideas; introduces the
   registry `agent_files` mode.
3. **secrets-management** — adds `--stack secrets` (gitleaks +
   per-cloud docs) and a new `sunaba sync-gitignore` subcommand.
4. **rules-and-autonomy** — adds `--stack rules` (multi-target rule
   renderer with a new `_rules` key) and `--stack autopilot`
   (structured Stop-hook loop, branch protection, subagent dispatch).

Steps 2, 3, and 4 are mostly independent of each other once step 1
lands. Step 4 uses ideas from step 2 (fragment-style templates) but
doesn't strictly require it.

The recommended user invocation once everything has shipped:

```bash
sunaba new myapp \
  --stack python --stack agents \
  --stack harness --stack rules --stack autopilot \
  --stack secrets
```

(Stack order matters: `harness` before `autopilot` so the autopilot
PR's operational planner / reviewer / verifier role files override
the harness PR's roleplay seeds. The harness PR's `_files`
collision rule is "later wins.")

## How `sunaba sync` evolves across these proposals

Three independent modifications, none in conflict:

- **harness PR** — `sync` is **not** changed. Harness files only
  land via `sunaba new --stack harness` or `sunaba rebuild --add
  harness`.
- **stack-aware-agent-files PR** — `sync` learns a registry mode
  (`agent_files: "static" | "stack-aware"`). Legacy projects keep
  the static-copy path; new projects (and projects opted-in via
  `sync --agent-files stack-aware`) get delimiter-preserving
  regeneration.
- **secrets PR** — adds a sibling subcommand
  `sunaba sync-gitignore` for one-shot, opt-in `.gitignore`
  baseline upgrades on existing projects.

In aggregate: existing users see no surprises on `sunaba sync`;
each new behavior is opt-in via either a new flag, a registry
field, or a new subcommand.
