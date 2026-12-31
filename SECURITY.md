# Security Policy

## Reporting a Vulnerability

If you find a security vulnerability in `sunaba-cli`, please report it privately:

1. **Preferred**: Open a [GitHub Security Advisory](https://github.com/morimorijap/sunaba-cli/security/advisories/new) on this repository.
2. **Alternative**: Open a normal GitHub issue with a minimal reproduction — but **do not** include exploit details for unpatched vulnerabilities.

Please include:

- Affected version / commit
- Steps to reproduce
- Impact (what an attacker can do)
- Suggested fix, if you have one

We aim to acknowledge reports within 72 hours and to ship fixes for
high-severity issues within two weeks.

## Supported versions

Security fixes land on `main` and in the next tagged release. Only the
latest release is supported; before 0.3.0 nothing was tagged.

| Version | Supported |
|---|---|
| 0.4.x | ✅ |
| < 0.4.0 (including untagged installs from `main`) | ❌ — run `sunaba upgrade` |

## Scope

`sunaba-cli` is a scaffolding tool. Its security surface is primarily:

- The CLI itself (path traversal, symlink handling, command injection)
- Generated files (`.devcontainer/`, `.github/`, `.mcp.json`, `.vscode/`)
- The bootstrap shell script run inside the devcontainer

### Out of scope

- Vulnerabilities in upstream AI agent CLIs (`@anthropic-ai/claude-code`,
  `@openai/codex`, Google Antigravity CLI / `agy`) — please report those to the
  respective projects.
- Vulnerabilities in MCP servers fetched via `npx` / `uvx`.
- Vulnerabilities in the base devcontainer image
  (`mcr.microsoft.com/devcontainers/base:jammy`) or in devcontainer features
  (`ghcr.io/devcontainers/features/*`).
- User code written inside a generated sandbox. A `sunaba` sandbox protects
  the **host** from the container, not the container from its own contents.

## Known trade-offs

By design, `sunaba-cli` installs certain tools at `@latest` on every first
container start:

- `@anthropic-ai/claude-code`
- `@openai/codex`
- Antigravity CLI (`agy`) — via the official `antigravity.google` installer
  (`curl … | bash`), which fetches the latest release
- `vercel` (with `--stack nextjs`)
- `neonctl` (with `--stack neon`)

This is an intentional supply-chain / freshness trade-off. If an upstream
package is compromised, a fresh `sunaba` sandbox that starts after the
compromise will execute the malicious version. Users who need deterministic
builds should fork this repository and pin versions in
`src/sunaba_cli/templates/base/bootstrap.sh` and the relevant stack files.

See the `Security notes` section of [README.md](README.md) for the full list
of what `sunaba-cli` does and does not protect against.

## Secrets

`sunaba-cli` ships defense-in-depth for secret hygiene, but each
layer has clear limits:

- The default `.gitignore` excludes the common secret-file family
  (cloud credentials, SSH keys, Firebase admin SDK JSON, agent
  local state, the wider `.env.*` family). It only covers
  *untracked* files. Use `sunaba sync-gitignore <project>` to
  bring an existing project up to the current baseline without
  losing your own additions.
- `--stack secrets` adds `pre-commit` with `gitleaks`, a
  `.gitleaks.toml` that extends gitleaks' default rules, and a CI
  scan of the full git history. This blocks commits with detected
  secrets; it does not protect already-tracked files. Projects
  generated before 0.3.0 received a `.gitleaks.toml` that disabled
  the default rules, so neither the hook nor CI detected anything;
  `sunaba sync` warns about such projects (details in
  [`thinking/2026-09-24-maruda-adoption/`](thinking/2026-09-24-maruda-adoption/)).
- Per-cloud guidance in [`docs/secrets/`](docs/secrets/) (when
  `--stack secrets` is selected) describes where each platform
  expects secrets to live (Vercel env vars, Google Secret
  Manager, AWS Secrets Manager, Azure Key Vault, Cloudflare Workers
  secrets / Secrets Store).

**Limit that no template can fix:** once an API key is in
`os.environ` inside the container, an agent process can read it,
log it, or send it to an attacker-controlled endpoint. The only
architectural mitigation against that failure mode is the
"key behind a proxy" pattern — the agent calls a gateway it has
identity-only access to, and the gateway substitutes the upstream
key. We document the
[Azure Foundry → APIM → Gemini → Cosmos](https://github.com/morimorijap/sunaba-cli/blob/main/thinking/2026-05-09-secrets-management/05-proposal.md)
version of this pattern in detail; equivalent patterns exist on
AWS (API Gateway / Lambda) and GCP (Apigee / API Gateway).

## Merge gates

`--stack security-ci` adds Semgrep (SAST) and Trivy (dependency CVEs)
to CI. Their limits:

- **They block merges only once they are required checks.** Use
  `scripts/protect-branch.sh`, which needs a public repository or a
  paid plan (rulesets are not available on free private repositories).
- **They are pattern and advisory based.** Semgrep does not find
  business-logic or authorization flaws. Trivy only knows published
  advisories in lockfiles, and it skips dev dependencies and
  unfixed vulnerabilities by default.
- **Some inputs float.** Semgrep registry rules and the Trivy
  vulnerability database are fetched at run time; only the engines are
  pinned. Both jobs fail closed when the scanner errors.
- **Scanner supply chain.** Trivy's release channel was compromised in
  March 2026 ([GHSA-69fq-xp46-6x23](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23)).
  The template installs a checksum-verified, immutable release binary
  and pins the Semgrep image by digest. Bump them by hand, never to a
  mutable tag.

## Autonomy

`--stack autopilot` is **autonomous**. The Stop hook re-engages the
agent on verify failure, up to a configured iteration / wall-clock /
changed-file budget:

- `SUNABA_AUTOPILOT_MAX_ITERS` (default 5)
- `SUNABA_AUTOPILOT_MAX_MINUTES` (default 30)
- `SUNABA_AUTOPILOT_MAX_CHANGED_FILES` (default 25)

Budget caps are *defaults* — the user can lift them by setting the
env vars, in which case real money may be spent before a human
intervenes. Branch protection (`.githooks/pre-push`) prevents pushes
to `main` / `master`; it does not prevent `git push` to a feature
branch on a public remote. Treat the autopilot stack as
production-affecting if the project's remote is public.

The agent can edit everything that judges it locally: `verify.sh`, the
budget counters in `.sunaba/autopilot/`, the tests and `.githooks/`. The
changed-files cap counts uncommitted files, so a commit resets it. Treat a
green Stop hook as the agent's own evidence. CI on a protected branch and
human review are the independent checks.

The Antigravity CLI (`agy`, successor to Gemini CLI) ships hooks and
subagents, but its headless Stop-hook re-engage wiring is not yet
templated or verified here — `--stack autopilot` is explicitly Claude-
and Codex-CLI-shaped. See `docs/agents/antigravity-autopilot.md`
in any project that includes the stack.

## Multi-agent

`--stack multi-agent` ships a **cooperative** orchestration
protocol — a shared YAML task list, an `owns:`-based ownership
convention, and a `flock`-protected helper script for atomic
claims. It does **not** enforce ownership; an agent that ignores
the protocol can still overwrite another agent's work. The
defense-in-depth is:

1. The discipline injected into `AGENTS.md` / `CLAUDE.md`
   (via stack-aware fragments).
2. Physical isolation via `git worktree` per shard.
3. The autopilot stack's branch protection (`.githooks/pre-push`)
   and per-shard verifier with budget caps.
4. A reviewer subagent (the autopilot stack's
   `.claude/agents/reviewer.md`) reading `git diff` before merge.

Multi-agent **multiplies token spend** by the cohort size. The
cohort cap (`SUNABA_MULTI_AGENT_MAX`, default 4) is the primary
guard against runaway cost. The default reflects the 2026
industry consensus (4–8 concurrent worktrees per developer
before resource pressure becomes the bottleneck); we ship the
lower bound.
