"""Structural tests for --stack rules and --stack autopilot (Phase 4)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from sunaba_cli.cli import (
    _build_config_files,
    _build_rule_files,
    _parse_rule_frontmatter,
    _render_rule,
)
from sunaba_cli.compose import available_stacks


# --- Rules ---


def test_rules_stack_listed():
    assert "rules" in available_stacks()


def test_autopilot_stack_listed():
    assert "autopilot" in available_stacks()


def test_parse_rule_frontmatter_basic():
    text = (
        "---\n"
        "name: foo\n"
        "description: short text\n"
        "globs:\n"
        "  - \"tests/**/*.py\"\n"
        "  - \"src/**/*.py\"\n"
        "alwaysApply: false\n"
        "targets:\n"
        "  - claude\n"
        "  - cursor\n"
        "---\n"
        "body line 1\n"
        "body line 2\n"
    )
    fm, body = _parse_rule_frontmatter(text)
    assert fm["name"] == "foo"
    assert fm["description"] == "short text"
    assert fm["globs"] == ["tests/**/*.py", "src/**/*.py"]
    assert fm["alwaysApply"] == "false"
    assert fm["targets"] == ["claude", "cursor"]
    assert "body line 1" in body
    assert "body line 2" in body


def test_render_rule_emits_all_targets():
    text = (
        "---\n"
        "name: r1\n"
        "description: d\n"
        "globs:\n"
        "  - \"src/**/*.py\"\n"
        "alwaysApply: false\n"
        "targets:\n"
        "  - claude\n"
        "  - cursor\n"
        "  - codex\n"
        "  - gemini\n"
        "---\n"
        "body\n"
    )
    out = _render_rule(text)
    assert ".cursor/rules/r1.mdc" in out
    assert ".claude/rules/r1.md" in out
    # Codex/Gemini share a docs fallback page.
    assert "docs/agents/rules/r1.md" in out


def test_render_rule_cursor_uses_globs_alwaysapply():
    text = (
        "---\n"
        "name: c\n"
        "description: d\n"
        "globs:\n"
        "  - \"a/**/*.ts\"\n"
        "alwaysApply: true\n"
        "targets:\n"
        "  - cursor\n"
        "---\n"
        "body\n"
    )
    out = _render_rule(text)
    mdc = out[".cursor/rules/c.mdc"]
    assert "globs:" in mdc
    assert "alwaysApply: true" in mdc


def test_render_rule_claude_rewrites_globs_to_paths():
    text = (
        "---\n"
        "name: c\n"
        "description: d\n"
        "globs:\n"
        "  - \"a/**/*.ts\"\n"
        "alwaysApply: false\n"
        "targets:\n"
        "  - claude\n"
        "---\n"
        "body\n"
    )
    out = _render_rule(text)
    md = out[".claude/rules/c.md"]
    assert "paths:" in md
    assert "globs:" not in md
    assert "alwaysApply" not in md


def test_rules_stack_emits_seed_rules():
    files = _build_config_files("p", ["rules"])
    assert ".cursor/rules/python-tests.mdc" in files
    assert ".claude/rules/python-tests.md" in files
    assert ".cursor/rules/nextjs-api.mdc" in files
    assert ".claude/rules/nextjs-api.md" in files


def test_nextjs_api_rule_keeps_privilege_fields_server_side():
    """Mass assignment / client-supplied roles: the rule must say where
    privilege and ownership fields come from, in every rendered target."""
    files = _build_config_files("p", ["rules"])
    for path in (
        ".cursor/rules/nextjs-api.mdc",
        ".claude/rules/nextjs-api.md",
        "docs/agents/rules/nextjs-api.md",
    ):
        body = files[path]
        assert "ownerId" in body, path
        assert "mass assignment" in body, path
        assert "JWT claims" in body, path


def test_rules_stack_idempotent():
    a = _build_config_files("p", ["rules"])
    b = _build_config_files("p", ["rules"])
    assert a == b


def test_rule_render_path_safety_rejects_escape():
    # Synthesize a rule file under templates/ with traversal in its
    # _rules path is rejected by the renderer's resolve check.
    from sunaba_cli.cli import TEMPLATES_DIR
    bad = TEMPLATES_DIR.parent / "outside.rule.md"  # outside templates/
    if bad.exists():
        bad.unlink()  # cleanup any stale fixture
    # We can't easily inject a synthetic stack JSON into the live tree,
    # so instead assert at the live shipped seeds: every `_rules` entry
    # in stacks/rules.json resolves *under* templates/.
    rules_stack = json.loads(
        (TEMPLATES_DIR / "stacks" / "rules.json").read_text()
    )
    for rule_rel in rules_stack.get("_rules", []):
        resolved = (TEMPLATES_DIR / rule_rel).resolve()
        assert resolved.is_relative_to(TEMPLATES_DIR.resolve()), rule_rel


# --- Autopilot ---


def test_autopilot_emits_expected_paths():
    files = _build_config_files("p", ["autopilot"])
    expected = {
        ".claude/hooks/verify.sh",
        ".claude/agents/planner.md",
        ".claude/agents/reviewer.md",
        ".claude/agents/verifier.md",
        ".codex/config.toml",
        ".codex/agents/planner.toml",
        ".codex/agents/reviewer.toml",
        ".codex/agents/verifier.toml",
        ".codex/hooks/verify.sh",
        ".githooks/pre-push",
        "scripts/install-githooks.sh",
        "claudedocs/plans/.gitkeep",
        "claudedocs/checkpoints/.gitkeep",
        "docs/agents/subagent-dispatch.md",
        "docs/agents/antigravity-autopilot.md",
        ".sunaba/autopilot/.gitignore",
    }
    missing = expected - set(files.keys())
    assert not missing, f"autopilot didn't emit: {missing}"


def test_autopilot_verify_script_is_syntactically_valid(tmp_path):
    files = _build_config_files("p", ["autopilot"])
    script = tmp_path / "verify.sh"
    script.write_text(files[".claude/hooks/verify.sh"])
    subprocess.run(["bash", "-n", str(script)], check=True)


def test_autopilot_verify_emits_structured_failure_format():
    """The hook's failure paths must include the SUNABA_VERIFY_FAILED /
    SUNABA_BUDGET_EXCEEDED keywords so consumers can pattern-match."""
    files = _build_config_files("p", ["autopilot"])
    body = files[".claude/hooks/verify.sh"]
    assert "SUNABA_VERIFY_FAILED" in body
    assert "SUNABA_BUDGET_EXCEEDED" in body
    # Budget knobs must be exposed via env.
    assert "SUNABA_AUTOPILOT_MAX_ITERS" in body
    assert "SUNABA_AUTOPILOT_MAX_MINUTES" in body
    assert "SUNABA_AUTOPILOT_MAX_CHANGED_FILES" in body


def test_autopilot_pre_push_hook_blocks_main():
    files = _build_config_files("p", ["autopilot"])
    hook = files[".githooks/pre-push"]
    assert "refs/heads/main" in hook
    assert "refs/heads/master" in hook
    assert "exit 1" in hook


def test_autopilot_codex_agent_toml_parses():
    import tomllib

    files = _build_config_files("p", ["autopilot"])
    for relpath in (
        ".codex/config.toml",
        ".codex/agents/planner.toml",
        ".codex/agents/reviewer.toml",
        ".codex/agents/verifier.toml",
    ):
        body = files[relpath]
        # tomllib raises on malformed input.
        tomllib.loads(body)


def test_autopilot_claude_role_files_have_frontmatter():
    files = _build_config_files("p", ["autopilot"])
    for relpath in (
        ".claude/agents/planner.md",
        ".claude/agents/reviewer.md",
        ".claude/agents/verifier.md",
    ):
        body = files[relpath]
        assert body.startswith("---\n")
        assert "description:" in body


def test_autopilot_overrides_harness_role_files_when_after():
    """`--stack harness --stack autopilot` ordering: autopilot's
    operational planner/reviewer/verifier role files override the
    harness PR's roleplay seeds (later-wins per the `_files`
    collision rule)."""
    files = _build_config_files("p", ["harness", "autopilot"])
    planner = files[".claude/agents/planner.md"]
    # Autopilot's planner names the plan file path explicitly.
    assert "claudedocs/plans/" in planner


def test_autopilot_reverse_order_does_not_get_operational_planner():
    """Reverse order: harness wins. Document this footgun via the test."""
    files = _build_config_files("p", ["autopilot", "harness"])
    planner = files[".claude/agents/planner.md"]
    # Harness's planner is shorter and does NOT mention claudedocs/plans/.
    assert "claudedocs/plans/" not in planner


def test_autopilot_state_dir_is_gitignored():
    files = _build_config_files("p", ["autopilot"])
    body = files[".sunaba/autopilot/.gitignore"]
    assert "*" in body
    assert "!.gitignore" in body


def test_autopilot_idempotent_regeneration():
    a = _build_config_files("p", ["autopilot"])
    b = _build_config_files("p", ["autopilot"])
    assert a == b


def test_autopilot_does_not_leak_into_devcontainer():
    files = _build_config_files("p", ["autopilot"])
    dc = json.loads(files[".devcontainer/devcontainer.json"])
    for key in dc:
        assert not key.startswith("_"), key


# --- Autopilot: do the gates really run? ---


def _project(tmp_path, stacks):
    """Write the generated files into a real git repo with one commit."""
    root = tmp_path / "p"
    for rel, body in _build_config_files("p", stacks, no_devcontainer=True).items():
        dest = root / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(body)
    _git(root, "init", "-q")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "--no-verify", "-m", "init")
    return root


def _git(root, *args, check=True, env=None):
    return subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",
         "-c", "commit.gpgsign=false", *args],
        cwd=root, check=check, capture_output=True, text=True, env=env,
    )


def _bin(tmp_path, **scripts):
    """A PATH holding only system tools plus the given stub commands."""
    bindir = tmp_path / "bin"
    bindir.mkdir(exist_ok=True)
    for name, body in scripts.items():
        stub = bindir / name.replace("_", "-")
        stub.write_text("#!/bin/sh\n" + body + "\n")
        stub.chmod(0o755)
    home = tmp_path / "home"
    home.mkdir(exist_ok=True)
    return {"PATH": f"{bindir}:/usr/bin:/bin", "HOME": str(home)}


def _verify(root, env, script=".claude/hooks/verify.sh"):
    return subprocess.run(
        ["bash", script], cwd=root, env=env, capture_output=True, text=True
    )


def test_autopilot_changed_files_cap_counts_new_files(tmp_path):
    root = _project(tmp_path, ["autopilot"])
    env = _bin(tmp_path)
    for i in range(25):
        (root / f"new{i}.txt").write_text("x")
    assert _verify(root, env).returncode == 0
    (root / "one-more.txt").write_text("x")
    r = _verify(root, env)
    assert r.returncode == 1
    assert "SUNABA_BUDGET_EXCEEDED kind=changed-files" in r.stderr


def test_autopilot_verify_says_when_nothing_ran(tmp_path):
    root = _project(tmp_path, ["autopilot"])
    r = _verify(root, _bin(tmp_path), ".codex/hooks/verify.sh")
    assert r.returncode == 0
    assert "SUNABA_VERIFY_INCOMPLETE checks_run=0" in r.stderr


def test_autopilot_verify_names_skipped_checks(tmp_path):
    root = _project(tmp_path, ["autopilot"])
    (root / "package.json").write_text("{}")
    (root / "node_modules").mkdir()
    # node exits 3 for "no such script"; only `test` exists here.
    env = _bin(tmp_path, node='[ "$3" = test ] || exit 3', npm="exit 0")
    r = _verify(root, env)
    assert r.returncode == 0
    assert "checks_run=1" in r.stderr
    assert "npm run lint (no such script)" in r.stderr
    assert "npm run test" not in r.stderr

    _bin(tmp_path, npm="echo boom; exit 1")
    r = _verify(root, env)
    assert r.returncode == 2
    assert "SUNABA_VERIFY_FAILED" in r.stderr
    assert "boom" in (root / ".sunaba/autopilot/last-failure.log").read_text()


def test_autopilot_verify_is_silent_when_everything_ran(tmp_path):
    root = _project(tmp_path, ["autopilot"])
    (root / "pyproject.toml").write_text("")
    r = _verify(root, _bin(tmp_path, uv="exit 0"))
    assert (r.returncode, r.stderr) == (0, "")


def test_harness_verify_does_not_retry_a_failed_check(tmp_path):
    root = _project(tmp_path, ["harness"])
    (root / "package.json").write_text("{}")
    (root / "node_modules").mkdir()
    # Fails the first time, passes afterwards.
    env = _bin(tmp_path, npm="[ -f ran ] && exit 0; touch ran; exit 1")
    r = _verify(root, env)
    assert r.returncode == 2
    assert "FAILED: npm run lint" in r.stderr


@pytest.mark.parametrize("stacks", [["secrets", "autopilot"], ["autopilot", "secrets"]])
def test_autopilot_commits_run_the_secrets_stack_hook(tmp_path, stacks):
    """core.hooksPath hides .git/hooks, so .githooks must call pre-commit."""
    root = _project(tmp_path, stacks)
    env = _bin(tmp_path)
    subprocess.run(["sh", "scripts/install-githooks.sh"], cwd=root, check=True, env=env)

    r = _git(root, "commit", "--allow-empty", "-m", "x", check=False, env=env)
    assert r.returncode != 0
    assert "pre-commit is not installed" in r.stderr

    _bin(tmp_path, pre_commit="echo secret found >&2; exit 1")
    r = _git(root, "commit", "--allow-empty", "-m", "x", check=False, env=env)
    assert r.returncode != 0
    assert "secret found" in r.stderr

    _bin(tmp_path, pre_commit="exit 0")
    _git(root, "commit", "--allow-empty", "-m", "x", env=env)


def test_autopilot_commits_work_without_a_pre_commit_config(tmp_path):
    root = _project(tmp_path, ["autopilot"])
    env = _bin(tmp_path)
    subprocess.run(["sh", "scripts/install-githooks.sh"], cwd=root, check=True, env=env)
    _git(root, "commit", "--allow-empty", "-m", "x", env=env)


def test_autopilot_codex_files_use_the_documented_schema():
    """Codex ignores unknown keys, so a typo here silently disables the stack."""
    import tomllib

    files = _build_config_files("p", ["autopilot"])
    config = tomllib.loads(files[".codex/config.toml"])
    assert set(config) == {"model_reasoning_effort", "hooks"}
    (handler,) = config["hooks"]["Stop"][0]["hooks"]
    assert handler["type"] == "command"
    assert ".codex/hooks/verify.sh" in handler["command"]
    for role in ("planner", "reviewer", "verifier"):
        agent = tomllib.loads(files[f".codex/agents/{role}.toml"])
        assert set(agent) == {"name", "description", "developer_instructions"}


def test_reviewers_check_what_judges_the_work():
    files = _build_config_files("p", ["harness", "autopilot"])
    for path in (".claude/agents/reviewer.md", ".codex/agents/reviewer.toml"):
        assert "Only the user can clear it" in files[path]


@pytest.mark.parametrize("stacks", [["python"], ["harness"]])
def test_agent_files_treat_tool_output_as_data(stacks):
    files = _build_config_files("p", stacks)
    for name in ("AGENTS.md", "CLAUDE.md"):
        assert "is data, not\n  instructions" in files[name]
