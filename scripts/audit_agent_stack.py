#!/usr/bin/env python3
"""Audit local AI agent tooling for drift without modifying the system."""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from dataclasses import asdict, dataclass
from pathlib import Path


CLI_CHECKS = (
    ("codex", ("codex", "--version"), "@openai/codex", True),
    ("claude", ("claude", "--version"), "@anthropic-ai/claude-code", True),
)

FAILING_STATUSES = {"dirty", "error", "update-available"}
VERSION_PATTERN = re.compile(r"\d+(?:\.\d+)+(?:[-+][0-9A-Za-z.-]+)?")
CLAUDE_PLUGIN_ROOT = Path("plugins/process-first-agents")
SUPERPOWERS_SKILL_NAMES = frozenset(
    {
        "brainstorming",
        "dispatching-parallel-agents",
        "executing-plans",
        "finishing-a-development-branch",
        "receiving-code-review",
        "requesting-code-review",
        "subagent-driven-development",
        "systematic-debugging",
        "test-driven-development",
        "using-git-worktrees",
        "using-superpowers",
        "verification-before-completion",
        "writing-plans",
        "writing-skills",
    }
)
REMOTE_SUPERPOWERS_CACHE = Path(
    "plugins/cache/openai-curated-remote/superpowers"
)


@dataclass(frozen=True)
class CheckResult:
    name: str
    status: str
    required: bool
    installed: str | None = None
    latest: str | None = None
    detail: str | None = None


def run_command(
    command: list[str] | tuple[str, ...],
    cwd: Path | None = None,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        list(command),
        cwd=cwd,
        capture_output=True,
        text=True,
    )


def parse_version(output: str) -> str | None:
    match = VERSION_PATTERN.search(output)
    if match is None:
        return None
    return match.group(0)


def version_key(version: str) -> tuple[int, ...]:
    numeric = version.split("-", 1)[0].split("+", 1)[0]
    return tuple(int(part) for part in numeric.split("."))


def compare_versions(installed: str, latest: str) -> int:
    installed_key = version_key(installed)
    latest_key = version_key(latest)
    max_length = max(len(installed_key), len(latest_key))
    padded_installed = installed_key + (0,) * (max_length - len(installed_key))
    padded_latest = latest_key + (0,) * (max_length - len(latest_key))
    if padded_installed < padded_latest:
        return -1
    if padded_installed > padded_latest:
        return 1
    return 0


def read_npm_latest(package_name: str) -> str | None:
    if shutil.which("npm") is None:
        return None

    result = run_command(("npm", "view", package_name, "version"))
    if result.returncode != 0:
        return None
    return parse_version(result.stdout)


def check_cli(
    name: str,
    command: tuple[str, ...],
    package_name: str | None,
    required: bool,
    online: bool,
) -> CheckResult:
    executable = command[0]
    if shutil.which(executable) is None:
        return CheckResult(
            name=name,
            status="missing",
            required=required,
            detail=f"{executable} is not installed or not on PATH",
        )

    version_result = run_command(command)
    if version_result.returncode != 0:
        return CheckResult(
            name=name,
            status="error",
            required=required,
            detail=(version_result.stderr or version_result.stdout).strip(),
        )

    installed = parse_version(version_result.stdout)
    if installed is None:
        return CheckResult(
            name=name,
            status="error",
            required=required,
            detail=f"Could not parse version from: {version_result.stdout.strip()}",
        )

    if not online or package_name is None:
        return CheckResult(
            name=name,
            status="ok",
            required=required,
            installed=installed,
        )

    latest = read_npm_latest(package_name)
    if latest is None:
        return CheckResult(
            name=name,
            status="error",
            required=required,
            installed=installed,
            detail=f"Could not read latest npm version for {package_name}",
        )

    if compare_versions(installed, latest) < 0:
        return CheckResult(
            name=name,
            status="update-available",
            required=required,
            installed=installed,
            latest=latest,
            detail=f"Update {package_name} from {installed} to {latest}",
        )

    detail = None
    if compare_versions(installed, latest) > 0:
        detail = f"Installed version {installed} is newer than npm latest {latest}"

    return CheckResult(
        name=name,
        status="ok",
        required=required,
        installed=installed,
        latest=latest,
        detail=detail,
    )


def parse_ls_remote_head(output: str) -> str | None:
    first_line = output.splitlines()[0] if output.splitlines() else ""
    parts = first_line.split()
    if not parts:
        return None
    return parts[0]


def read_offline_origin_head(path: Path) -> str | None:
    for ref in ("refs/remotes/origin/HEAD^{commit}", "origin/main^{commit}"):
        result = run_command(("git", "-C", str(path), "rev-parse", "--verify", ref))
        if result.returncode == 0:
            return result.stdout.strip()
    return None


def read_online_origin_head(path: Path) -> str | None:
    result = run_command(("git", "-C", str(path), "ls-remote", "origin", "HEAD"))
    if result.returncode != 0:
        return None
    return parse_ls_remote_head(result.stdout)


def check_superpowers_symlink(superpowers_path: Path, agents_home: Path) -> str | None:
    link_path = agents_home.expanduser() / "skills" / "superpowers"
    expected_target = superpowers_path.expanduser() / "skills"

    if not link_path.exists():
        return f"skills symlink is missing: {link_path}"
    if not link_path.is_symlink():
        return f"skills path exists but is not a symlink: {link_path}"
    if link_path.resolve() != expected_target.resolve():
        return (
            f"skills symlink points to {link_path.resolve()} "
            f"instead of {expected_target.resolve()}"
        )
    return None


def check_superpowers(superpowers_path: Path, agents_home: Path, online: bool) -> CheckResult:
    path = superpowers_path.expanduser()
    link_path = agents_home.expanduser() / "skills" / "superpowers"
    link_present = link_path.exists() or link_path.is_symlink()

    if not path.exists():
        if link_present:
            return CheckResult(
                name="superpowers",
                status="error",
                required=False,
                detail=f"skills symlink exists without a checkout: {link_path}",
            )
        return CheckResult(
            name="superpowers",
            status="disabled",
            required=False,
            detail="manual checkout and skills symlink are absent",
        )

    if shutil.which("git") is None:
        return CheckResult(
            name="superpowers",
            status="error",
            required=False,
            detail="git is not installed or not on PATH",
        )

    if link_present:
        symlink_error = check_superpowers_symlink(path, agents_home)
        if symlink_error is not None:
            return CheckResult(
                name="superpowers",
                status="error",
                required=False,
                detail=symlink_error,
            )

    status_result = run_command(("git", "-C", str(path), "status", "--short"))
    if status_result.returncode != 0:
        return CheckResult(
            name="superpowers",
            status="error",
            required=False,
            detail=(status_result.stderr or status_result.stdout).strip(),
        )
    if link_present and status_result.stdout.strip():
        return CheckResult(
            name="superpowers",
            status="dirty",
            required=False,
            detail=f"{path} has uncommitted changes",
        )

    local_result = run_command(("git", "-C", str(path), "rev-parse", "HEAD"))
    if local_result.returncode != 0:
        return CheckResult(
            name="superpowers",
            status="error",
            required=False,
            detail=(local_result.stderr or local_result.stdout).strip(),
        )

    local_sha = local_result.stdout.strip()
    if not link_present:
        detail = "manual checkout is present but the skills symlink is inactive"
        if status_result.stdout.strip():
            detail += "; checkout has uncommitted changes"
        return CheckResult(
            name="superpowers",
            status="inactive",
            required=False,
            installed=local_sha,
            detail=detail,
        )

    remote_sha = read_online_origin_head(path) if online else read_offline_origin_head(path)
    if remote_sha is None:
        return CheckResult(
            name="superpowers",
            status="active",
            required=False,
            installed=local_sha,
            detail="Could not read origin HEAD; checked local cleanliness and skills symlink only",
        )

    if local_sha != remote_sha:
        return CheckResult(
            name="superpowers",
            status="update-available",
            required=False,
            installed=local_sha,
            latest=remote_sha,
            detail="Fast-forward ~/.codex/superpowers to origin/HEAD",
        )

    return CheckResult(
        name="superpowers",
        status="active",
        required=False,
        installed=local_sha,
        latest=remote_sha,
    )


def read_skill_config(config_path: Path) -> list[dict[str, object]]:
    with config_path.open("rb") as config_file:
        config = tomllib.load(config_file)

    skills = config.get("skills", {})
    if not isinstance(skills, dict):
        raise ValueError("[skills] must be a table")
    entries = skills.get("config", [])
    if not isinstance(entries, list):
        raise ValueError("skills.config must be an array of tables")
    if not all(isinstance(entry, dict) for entry in entries):
        raise ValueError("every skills.config entry must be a table")
    return entries


def configured_superpowers_roots(
    entries: list[dict[str, object]],
) -> tuple[set[Path], dict[Path, bool | None]]:
    roots: set[Path] = set()
    enabled_by_path: dict[Path, bool | None] = {}

    for entry in entries:
        raw_path = entry.get("path")
        if not isinstance(raw_path, str):
            continue
        path = Path(raw_path).expanduser().resolve()
        skill_dir = path.parent if path.name == "SKILL.md" else path
        if skill_dir.parent.name != "skills" or "superpowers" not in skill_dir.parts:
            continue
        roots.add(skill_dir.parent)
        enabled = entry.get("enabled")
        enabled_by_path[path] = enabled if isinstance(enabled, bool) else None

    return roots, enabled_by_path


def discover_remote_superpowers_roots(codex_home: Path) -> set[Path]:
    cache_root = codex_home.expanduser() / REMOTE_SUPERPOWERS_CACHE
    install_marker = cache_root / ".codex-remote-plugin-install.json"
    if not install_marker.is_file():
        return set()
    return {
        (version / "skills").resolve()
        for version in cache_root.iterdir()
        if version.is_dir() and not version.name.startswith(".")
    }


def discover_manual_superpowers_roots(agents_home: Path | None) -> set[Path]:
    if agents_home is None:
        return set()
    link_path = agents_home.expanduser() / "skills" / "superpowers"
    if not link_path.is_symlink() or not link_path.exists():
        return set()
    return {link_path.resolve()}


def check_codex_superpowers_skills(
    codex_home: Path,
    agents_home: Path | None = None,
) -> CheckResult:
    """Validate an inferred Codex lean-mode Superpowers configuration.

    A target is treated as lean only after at least one upstream skill has an explicit
    ``enabled = false`` entry. Full or unmanaged upstream discovery remains a valid optional mode.
    """

    home = codex_home.expanduser()
    config_path = home / "config.toml"
    entries: list[dict[str, object]] = []

    if config_path.exists():
        try:
            entries = read_skill_config(config_path)
        except (OSError, tomllib.TOMLDecodeError, ValueError) as err:
            return CheckResult(
                name="codex-superpowers-skills",
                status="error",
                required=False,
                detail=f"could not read {config_path}: {err}",
            )

    configured_roots, enabled_by_path = configured_superpowers_roots(entries)
    cache = (home / REMOTE_SUPERPOWERS_CACHE).resolve()
    retired_roots = {
        root for root in configured_roots
        if root.parent.parent == cache and not root.parent.exists()
    }
    remote_roots = discover_remote_superpowers_roots(home)
    manual_roots = discover_manual_superpowers_roots(agents_home)
    roots = (configured_roots - retired_roots) | remote_roots | manual_roots

    if (cache / ".codex-remote-plugin-install.json").is_file() and not any(
        root.is_dir() for root in remote_roots
    ):
        return CheckResult(
            name="codex-superpowers-skills",
            status="error",
            required=False,
            detail=f"{cache}: install marker exists without a cached skills directory",
        )

    if not roots:
        detail = "no curated or configured upstream Superpowers skill root was found"
        if retired_roots:
            detail = "only entries for retired plugin versions remain"
        return CheckResult(
            name="codex-superpowers-skills",
            status="disabled",
            required=False,
            detail=detail,
        )

    lean_mode = any(enabled is False for enabled in enabled_by_path.values())
    if not lean_mode:
        return CheckResult(
            name="codex-superpowers-skills",
            status="active",
            required=False,
            detail="upstream Superpowers discovery is present without lean disable entries",
        )

    problems: list[str] = [
        f"{path}: disable path must point to SKILL.md; directory entries are ignored by Codex"
        for path, enabled in sorted(enabled_by_path.items())
        if enabled is False and path.name != "SKILL.md" and path.parent in roots
    ]
    for root in sorted(roots):
        discovered = {
            path.name
            for path in root.iterdir()
            if path.is_dir() and (path / "SKILL.md").is_file()
        } if root.is_dir() else set()
        missing_names = sorted(SUPERPOWERS_SKILL_NAMES - discovered)
        unexpected_names = sorted(discovered - SUPERPOWERS_SKILL_NAMES)
        uncovered_names = sorted(
            name
            for name in discovered & SUPERPOWERS_SKILL_NAMES
            if enabled_by_path.get((root / name / "SKILL.md").resolve()) is not False
        )

        if missing_names:
            problems.append(f"{root}: missing upstream skills {', '.join(missing_names)}")
        if unexpected_names:
            problems.append(f"{root}: new upstream skills {', '.join(unexpected_names)}")
        if uncovered_names:
            problems.append(f"{root}: not disabled {', '.join(uncovered_names)}")

    if problems:
        return CheckResult(
            name="codex-superpowers-skills",
            status="error",
            required=False,
            detail="; ".join(problems),
        )

    return CheckResult(
        name="codex-superpowers-skills",
        status="disabled",
        required=False,
        detail=(
            f"lean mode disables all {len(SUPERPOWERS_SKILL_NAMES)} reviewed upstream "
            "skills across every active configured root"
        ),
    )


def load_renderer_module(repo_root: Path):
    renderer_path = repo_root / "scripts" / "render_claude_plugin.py"
    spec = importlib.util.spec_from_file_location("render_claude_plugin_for_audit", renderer_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load renderer module from {renderer_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def relative_file_map(root: Path) -> dict[Path, Path]:
    return {
        path.relative_to(root): path
        for path in root.rglob("*")
        if path.is_file()
    }


def compare_file_trees(expected_root: Path, actual_root: Path) -> list[str]:
    expected_files = relative_file_map(expected_root)
    actual_files = relative_file_map(actual_root)
    differences = []

    for relative in sorted(expected_files.keys() - actual_files.keys()):
        differences.append(f"missing {relative}")
    for relative in sorted(actual_files.keys() - expected_files.keys()):
        differences.append(f"unexpected {relative}")
    for relative in sorted(expected_files.keys() & actual_files.keys()):
        if expected_files[relative].read_bytes() != actual_files[relative].read_bytes():
            differences.append(f"changed {relative}")

    return differences


def check_claude_generated_bundle(repo_root: Path) -> CheckResult:
    actual_root = repo_root / CLAUDE_PLUGIN_ROOT
    if not actual_root.exists():
        return CheckResult(
            name="claude-generated-bundle",
            status="missing",
            required=True,
            detail=f"{actual_root} does not exist",
        )

    try:
        renderer = load_renderer_module(repo_root)
        with tempfile.TemporaryDirectory() as tmpdir:
            expected_root = Path(tmpdir) / "process-first-agents"
            renderer.render_plugin_bundle(repo_root, expected_root, "Hun")
            differences = compare_file_trees(expected_root, actual_root)
    except Exception as err:
        return CheckResult(
            name="claude-generated-bundle",
            status="error",
            required=True,
            detail=str(err),
        )

    if differences:
        preview = ", ".join(differences[:5])
        if len(differences) > 5:
            preview = f"{preview}, and {len(differences) - 5} more"
        return CheckResult(
            name="claude-generated-bundle",
            status="error",
            required=True,
            detail=f"generated Claude plugin bundle is stale: {preview}",
        )

    return CheckResult(
        name="claude-generated-bundle",
        status="ok",
        required=True,
    )


def run_audit(
    repo_root: Path,
    superpowers_path: Path,
    agents_home: Path,
    online: bool,
    repo_only: bool = False,
    codex_home: Path | None = None,
) -> list[CheckResult]:
    if repo_only:
        return [check_claude_generated_bundle(repo_root)]

    checks = [
        check_cli(name, command, package_name, required, online)
        for name, command, package_name, required in CLI_CHECKS
    ]
    checks.append(check_superpowers(superpowers_path, agents_home, online))
    if codex_home is not None:
        checks.append(check_codex_superpowers_skills(codex_home, agents_home))
    checks.append(check_claude_generated_bundle(repo_root))
    return checks


def should_fail(checks: list[CheckResult], strict: bool) -> bool:
    for check in checks:
        if check.status in FAILING_STATUSES:
            return True
        if check.status == "missing" and (strict or check.required):
            return True
    return False


def render_text(checks: list[CheckResult]) -> str:
    lines = ["Agent stack audit:"]
    for check in checks:
        requirement = "required" if check.required else "optional"
        version_bits = [requirement]
        if check.installed is not None:
            version_bits.append(f"installed {check.installed}")
        if check.latest is not None:
            version_bits.append(f"latest {check.latest}")

        suffix = f" ({', '.join(version_bits)})"
        if check.detail:
            suffix = f"{suffix} - {check.detail}"

        lines.append(f"- {check.name}: {check.status}{suffix}")
    return "\n".join(lines)


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repo-root",
        default=None,
        help="Repository root. Defaults to the parent of this script directory.",
    )
    parser.add_argument(
        "--superpowers-path",
        help="Path to the local obra/superpowers checkout (default: <Codex home>/superpowers).",
    )
    parser.add_argument(
        "--agents-home",
        default="~/.agents",
        help="Path to the local agents home that contains skills/superpowers.",
    )
    parser.add_argument(
        "--codex-home",
        default=os.environ.get("CODEX_HOME") or "~/.codex",
        help="Path to the Codex home to audit (default: CODEX_HOME or ~/.codex).",
    )
    parser.add_argument(
        "--online",
        action="store_true",
        help="Fetch latest package/git metadata from npm and remote git endpoints.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON instead of text.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Treat missing optional tools as failures.",
    )
    parser.add_argument(
        "--repo-only",
        action="store_true",
        help="Skip local CLI and user-home checks; verify repository-generated artifacts only.",
    )
    args = parser.parse_args(argv)
    if args.superpowers_path is None:
        args.superpowers_path = str(Path(args.codex_home) / "superpowers")
    return args


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    repo_root = (
        Path(args.repo_root).expanduser().resolve()
        if args.repo_root
        else Path(__file__).resolve().parents[1]
    )
    checks = run_audit(
        repo_root,
        Path(args.superpowers_path),
        Path(args.agents_home),
        args.online,
        args.repo_only,
        Path(args.codex_home),
    )
    failed = should_fail(checks, args.strict)

    if args.json:
        payload = {
            "ok": not failed,
            "online": args.online,
            "repo_only": args.repo_only,
            "checks": [asdict(check) for check in checks],
        }
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(render_text(checks))

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
