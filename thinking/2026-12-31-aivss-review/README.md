# OWASP AIVSS v1.0: what sunaba adopts

**Decision:** adopt none of the scoring. Use its questions to find weak
spots in the generated templates, and fix those.

[OWASP AIVSS v1.0](https://aivss.owasp.org) (22 December 2026) extends CVSS
v4.0 with five agentic metrics. It scores one exploit path in one deployed
system. sunaba generates templates and has no such evidence, and the
lookup values are policy settings still to be calibrated (§9.4).

The spec was reviewed against the templates by Claude Opus, Claude Fable
and Codex CLI (`gpt-6.3-astra`). Fable and Codex reached their own
conclusions before they saw the first proposal.

## What the metrics pointed at

| Metric | Weak spot in sunaba | Outcome |
|---|---|---|
| RH, reward hacking (§6.4) | The agent can edit what judges it; `verify.sh` passed when nothing ran, retried failures, and missed new files | Fixed, except that the files stay editable: documented |
| CP, context persistence (§6.2) | Volumes with fixed names carry `~/.claude` and `~/.codex` into every sandbox | Documented |
| LC, language-mediated control (§6.1) | No template said that fetched text is data | One rule in the agent files, plus an honest README note |
| ES, extension binding (§6.5) | `.mcp.json` registers four servers whatever the stacks | Deferred |
| AP, control propagation (§6.3) | Sub-agents run under one user and one policy | Nothing to do |

Checking the verifier also showed that two gates never ran: autopilot's
Codex Stop hook (confirmed with codex-cli 0.179.0: the old template ran it 0
times, the new form blocked and re-engaged the turn), and the gitleaks
commit hook when `secrets` and `autopilot` are combined.

## Deferred

- **Per-project credential volumes.** The reviewers disagreed: Codex
  proposed an opt-in stack that adds `${devcontainerId}` to the volume
  names, Fable preferred to wait. It costs a login per project.
- **Fewer MCP servers by default.** This removes servers from existing
  projects, so it needs its own change and a migration note.

## Rejected

- **The calculator, CI gates on AIVSS scores, KEV/SSVC/BOD timelines.** They
  need per-deployment evidence and human judgement.
- **Tamper detection inside `verify.sh`.** A script the agent can edit cannot
  vouch for itself.
- **Hiding check output from the agent** (Codex's proposal, because test
  output can carry injected text). The agent runs the same tests itself, and
  without the output it cannot fix the failure.
- **Pinning MCP versions.** It contradicts the `@latest` policy for agent
  tools, and Dependabot does not update `.mcp.json`.
