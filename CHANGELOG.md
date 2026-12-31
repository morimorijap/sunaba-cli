# Changelog

All notable changes to `sunaba-cli`. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions
follow [Semantic Versioning](https://semver.org/). Before 0.3.0 the
project was installed from `main` and never tagged.

## [Unreleased]

## [0.4.0] — 2026-12-31

`sunaba rebuild` keeps your edits, autopilot's local gates run, and there
is a new `cloudflare` stack.

**Upgrading:** run `sunaba upgrade`, then `sunaba rebuild <name> --dry-run`
and `sunaba rebuild <name>` in each project, and merge the `.new` files it
writes. For a project created with `--no-devcontainer`, pass that flag to
`rebuild` this once. Run `sunaba sync-gitignore` for the `.gitignore` changes.

### Security

- **`--stack secrets` with `--stack autopilot` skipped the gitleaks commit
  hook.** autopilot sets `core.hooksPath` to `.githooks`, so git ignored
  the hook that `pre-commit install` writes, or the install refused to run.
  autopilot now ships `.githooks/pre-commit`, which runs `pre-commit`
  whenever `.pre-commit-config.yaml` exists and refuses the commit if
  `pre-commit` is missing. The CI secret scan was not affected ([#38]).
  - **Affected:** projects that use both stacks. Run `sunaba rebuild`
    (review it with `--dry-run` first; add `--no-devcontainer` for a
    host-only project), then `sh scripts/install-githooks.sh`.

### Fixed

- **`--stack autopilot`: the Codex templates had no effect** ([#38]). Codex ignored
  `[reasoning]` and the scalar `hooks.stop`, so its Stop hook never ran, and
  role files need `developer_instructions`, not `instructions`. The hook
  still runs only after you trust the project and the hook (`/hooks`).
- **autopilot's changed-files cap ignored new files.** Untracked files now
  count. Commit the generated scaffold first, or it counts as well.
- **autopilot's verifier reported success when checks were skipped.** It
  still exits 0, but prints `SUNABA_VERIFY_INCOMPLETE` with the skipped
  checks, and the verifier role reports them as not verified.
- **`--stack harness`: `verify.sh` retried failed npm checks**, which hid
  intermittent failures. Each check now runs once.
- **`sunaba rebuild` turned host-only projects into devcontainer projects.**
  `sunaba new --no-devcontainer` now records the mode and `rebuild` keeps
  it. `rebuild` also accepts `--no-devcontainer` / `--devcontainer`; pass
  `--no-devcontainer` once for host-only projects created earlier ([#38]).
- **The `--stack autopilot` `.codex/` config was never committed** ([#35]).
  The baseline `.gitignore` ignored all of `.codex/`. It now keeps
  `config.toml`, `agents/` and `hooks/` in git. Existing projects pick this
  up with `sunaba sync-gitignore`.
- **Generated scripts broke in Windows clones** ([#30]) with
  `core.autocrlf=true`, because git checked them out with CRLF.
  `sunaba new` now writes a `.gitattributes` that keeps them LF. `rebuild`
  does not add it to existing projects.

### Changed

- **`sunaba rebuild` no longer overwrites files you edited** ([#34]). It writes the
  new version beside them as `<path>.new`. Projects without
  `.sunaba/generated.json` get this for every file that differs (except
  `.claude/settings.json`, which is merged), so fixes in this release apply
  only once you merge the `.new` files. If you have no edits to keep, commit
  first and pass `--overwrite`.
- The reviewer roles (Claude and Codex) look for weakened tests, hooks and
  CI, and only the user can clear such a finding.
- The generated `AGENTS.md` / `CLAUDE.md` tell agents to treat web pages,
  issues, logs and tool results as data, not instructions.
- The `pre-push` hook no longer suggests `--no-verify` to the agent.
- The READMEs and `SECURITY.md` document volumes shared between sandboxes,
  prompt injection, and the limits of autopilot's local checks.
- **`.gitignore` baseline** ([#37]) adds `.dev.vars.*` (with
  `!.dev.vars.example`) and `.wrangler/`. Wrangler loads per-environment
  `.dev.vars.<env>` files, which the old `.dev.vars` line missed.
  Existing projects pick this up with `sunaba sync-gitignore`.
- **Secret-store lists** ([#37]) in the generated `AGENTS.md` and `SECURITY.md`
  now name Cloudflare Workers secrets / Secrets Store.
- **`nextjs` guidance and API rule** ([#31]): privilege and ownership fields
  come from the authenticated session, never from the request body.

### Added

- **`--stack harness`: a PreToolUse guard for shell commands** ([#33]).
  `.claude/hooks/pre-bash-guard.sh` denies recursive forced `rm` on `/`,
  `~` or a bare glob, force pushes to `main` / `master`, redirects into
  `.env` files, and some irreversible infrastructure and database commands.
  - It guards against mistakes and is not a security boundary.
  - It needs `jq`, which the devcontainer image includes. Without `jq` it
    prints a warning and checks nothing.
  - Existing projects get it from `sunaba rebuild`.
- **Project Semgrep rules** (`--stack security-ci`, [#32]): the SAST job also
  runs the rules in `.semgrep/`. A malformed rule fails the gate, and code
  inside `.semgrep/` is not scanned.
- **`--stack cloudflare`** ([#37]): Cloudflare's CLI `cf` (npm package `cf`).
  - The bootstrap runs `npm install -g cf@latest`. `cf` needs Node.js
    22.19.0 or later; base installs the latest Node 22.
  - `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` are passed in
    from the host.
  - `~/.config/cloudflare`, where `cf` keeps its profiles and OAuth
    credentials, is the `cloudflare-config` volume. A
    `cf auth login --no-browser` sign-in survives rebuilds. The
    container has no OS keyring, so `cf` stores them in a plaintext
    file in that volume.
  - With `--no-devcontainer`, sunaba checks for the `cloudflare`
    command, because `cf` is also the Cloud Foundry CLI.
- **`docs/secrets/cloudflare.md`** (`--stack secrets`, [#37]): where secrets
  live (Workers secrets, Secrets Store, never `vars`), local
  `.dev.vars` / `.env`, signing `cf` in, scoped API tokens instead of
  the Global API Key, and leak detection.
- **gitleaks rule for Cloudflare's 2026 token formats** ([#37]): the generated
  `.gitleaks.toml` adds `cloudflare-scannable-token`, which matches
  `cfk_` / `cfut_` / `cfat_` / `cfoat_` tokens.
  - gitleaks' default `cloudflare-*` rules only match the older formats,
    and only next to the word "cloudflare". With gitleaks 8.30.1, a new
    token in a JSON value, on a line of its own, or as a command argument
    in YAML went undetected.
  - Existing projects get the rule from `sunaba rebuild`. If you edited
    `.gitleaks.toml`, or the project has no `.sunaba/generated.json`, the
    rule is written to `.gitleaks.toml.new` and takes effect only once you
    merge it.

## [0.3.0] — 2026-09-24

The first tagged release. It fixes a security bug in `--stack secrets`
and adds opt-in CI security gates.

### Security

- **`--stack secrets` detected nothing** ([#27]). The generated
  `.gitleaks.toml` lacked `[extend] useDefault = true`, so it replaced
  gitleaks' default rules with an empty set. gitleaks loads that file
  automatically, so the pre-commit hook and the CI scan in every
  project generated with the stack reported "no leaks found".
  - **Affected:** every project generated with `--stack secrets`
    before this release.
  - **Fix:** add these two lines to `.gitleaks.toml`, or review a full
    regeneration with `sunaba rebuild <name> --dry-run`:
    ```toml
    [extend]
    useDefault = true
    ```
  - `sunaba sync` now warns about affected registered projects.

### Added

- **`--stack security-ci`** ([#28]), opt-in merge gates in
  `.github/workflows/security-scan.yml`:
  - `SAST (Semgrep)`: `p/security-audit` + `p/owasp-top-ten`, run with
    `--error` so findings block, from a digest-pinned image.
  - `Dependency Scan (Trivy)`: every lockfile type (npm, pnpm, yarn,
    bun, uv, poetry, pip, Go, Cargo, …).
    - Runs from a pinned, checksum-verified release binary.
    - Informational until the repository variable
      `SUNABA_TRIVY_BLOCKING` is `true`.
    - Writes a job summary.
  - No `paths:` filters, so both checks can be required.
  - Every scanner failure fails the job.
- **`scripts/protect-branch.sh`** (with `--stack security-ci`) makes
  the checks required through a GitHub repository ruleset.
  - It covers the default branch plus any `--branch`, for example
    `staging`.
  - It blocks force pushes and branch deletion, with no bypass.
  - A preflight refuses to require checks that have not yet passed,
    and each check is bound to GitHub Actions.
  - It is idempotent and supports `--dry-run`.
- `docs/security/` with the gate maturity ladder, triage, gate
  self-protection, and scanner-update steps.
- `THIRD_PARTY_NOTICES.md`. Generated projects also get a copy under
  `docs/secrets/` or `docs/security/`.
- `CHANGELOG.md`.

### Changed

- The `--stack secrets` CI workflow ([#27]):
  - no longer uses `gitleaks/gitleaks-action`, which needs a license
    key on organization repositories;
  - runs a version-pinned, SHA-256-verified gitleaks binary;
  - scans the commits a PR adds, the full history of every pushed
    ref, and every ref on manual runs;
  - fails closed when git errors (gitleaks/gitleaks#2129);
  - ignores inline `gitleaks:allow` and redacts matches;
  - runs with `permissions: contents: read`.
- `--stack secrets` also changed in these ways:
  - The pre-commit hook is frozen to the gitleaks v8.30.1 commit
    instead of a tag.
  - `.gitleaks.toml` no longer allowlists `.env*.example` by path, so
    a real key pasted into an example file is caught.
- Every GitHub Action in generated workflows, and in sunaba's own CI,
  is pinned to a full commit SHA.
- `sunaba --version` reports the real version. It said 0.2.1 while the
  package was 0.2.2.

### Internal

- sunaba's CI now:
  - scans its own history with gitleaks;
  - runs the generated `security-scan.yml` on itself;
  - runs contract tests against the real gitleaks and Trivy binaries;
  - audits every workflow for SHA-pinned actions and digest-pinned
    images.
- The `main` branch is protected by the `sunaba security gates`
  ruleset.

### Credits

The hardened gitleaks workflow, the gitleaks policy, the SHA-pin audit,
and the security-ci gate layout, maturity ladder, and protection helper
are adapted from
[northraystudio/maruda](https://github.com/northraystudio/maruda) (MIT,
© 2026 NorthRay Studio株式会社). Design records are in
[`thinking/2026-09-24-maruda-adoption/`](thinking/2026-09-24-maruda-adoption/)
and
[`thinking/2026-09-24-security-ci-gates/`](thinking/2026-09-24-security-ci-gates/).

## Before 0.3.0 (untagged)

Installed from `main`. Highlights, oldest first:

- The initial release: composable devcontainer stacks for Claude Code,
  Codex, and Gemini CLI, plus MCP wiring.
- `--no-devcontainer` host-only mode ([#2]).
- The `playwright` stack ([#7]).
- Auth-state persistence across rebuilds ([#11]).
- `--stack harness` and the `_files` mechanism ([#12]).
- Stack-aware agent files ([#14]).
- `--stack secrets` and `sync-gitignore` ([#15]).
- `--stack rules` and `--stack autopilot` ([#16]).
- `--stack multi-agent` ([#17]).
- A `SECURITY.md` scaffold in every project ([#19]).
- Migration from Gemini CLI to the Antigravity CLI (`agy`) ([#26]).

[Unreleased]: https://github.com/morimorijap/sunaba-cli/compare/v0.4.0...HEAD
[0.4.0]: https://github.com/morimorijap/sunaba-cli/releases/tag/v0.4.0
[0.3.0]: https://github.com/morimorijap/sunaba-cli/releases/tag/v0.3.0
[#2]: https://github.com/morimorijap/sunaba-cli/pull/2
[#7]: https://github.com/morimorijap/sunaba-cli/pull/7
[#11]: https://github.com/morimorijap/sunaba-cli/pull/11
[#12]: https://github.com/morimorijap/sunaba-cli/pull/12
[#14]: https://github.com/morimorijap/sunaba-cli/pull/14
[#15]: https://github.com/morimorijap/sunaba-cli/pull/15
[#16]: https://github.com/morimorijap/sunaba-cli/pull/16
[#17]: https://github.com/morimorijap/sunaba-cli/pull/17
[#19]: https://github.com/morimorijap/sunaba-cli/pull/19
[#26]: https://github.com/morimorijap/sunaba-cli/pull/26
[#27]: https://github.com/morimorijap/sunaba-cli/pull/27
[#28]: https://github.com/morimorijap/sunaba-cli/pull/28
[#30]: https://github.com/morimorijap/sunaba-cli/pull/30
[#31]: https://github.com/morimorijap/sunaba-cli/pull/31
[#32]: https://github.com/morimorijap/sunaba-cli/pull/32
[#33]: https://github.com/morimorijap/sunaba-cli/pull/33
[#34]: https://github.com/morimorijap/sunaba-cli/pull/34
[#35]: https://github.com/morimorijap/sunaba-cli/pull/35
[#37]: https://github.com/morimorijap/sunaba-cli/pull/37
[#38]: https://github.com/morimorijap/sunaba-cli/pull/38
