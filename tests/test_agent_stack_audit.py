import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
AUDIT_SCRIPT = REPO_ROOT / "scripts" / "audit_agent_stack.py"


def load_audit_module():
    spec = importlib.util.spec_from_file_location("audit_agent_stack", AUDIT_SCRIPT)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load audit module from {AUDIT_SCRIPT}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class AgentStackAuditTests(unittest.TestCase):
    def run_git(self, cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", *args],
            cwd=cwd,
            capture_output=True,
            text=True,
            check=True,
        )

    def create_superpowers_checkout(self, root: Path) -> Path:
        remote = root / "superpowers-remote.git"
        working = root / "superpowers-working"
        checkout = root / "superpowers"

        subprocess.run(
            ["git", "init", "--bare", "--initial-branch", "main", str(remote)],
            capture_output=True,
            text=True,
            check=True,
        )
        subprocess.run(
            ["git", "init", "--initial-branch", "main", str(working)],
            capture_output=True,
            text=True,
            check=True,
        )
        self.run_git(working, "config", "user.name", "Codex Tests")
        self.run_git(working, "config", "user.email", "codex-tests@example.com")
        self.run_git(working, "remote", "add", "origin", str(remote))

        skills = working / "skills" / "example"
        skills.mkdir(parents=True)
        (skills / "SKILL.md").write_text("test skill\n", encoding="utf-8")
        self.run_git(working, "add", "skills/example/SKILL.md")
        self.run_git(working, "commit", "-m", "Add skill")
        self.run_git(working, "push", "-u", "origin", "main")

        subprocess.run(
            ["git", "clone", str(remote), str(checkout)],
            capture_output=True,
            text=True,
            check=True,
        )
        return checkout

    def create_agents_symlink(self, root: Path, target: Path) -> Path:
        agents_home = root / ".agents"
        skill_home = agents_home / "skills"
        skill_home.mkdir(parents=True)
        (skill_home / "superpowers").symlink_to(target)
        return agents_home

    def create_curated_superpowers(
        self,
        root: Path,
        audit,
        *,
        version: str = "6.3.0",
        extra_skills: tuple[str, ...] = (),
    ) -> tuple[Path, Path]:
        codex_home = root / ".codex"
        cache_root = codex_home / audit.REMOTE_SUPERPOWERS_CACHE
        cache_root.mkdir(parents=True, exist_ok=True)
        (cache_root / ".codex-remote-plugin-install.json").write_text(
            "{}\n",
            encoding="utf-8",
        )
        skills_root = cache_root / version / "skills"
        for name in (*sorted(audit.SUPERPOWERS_SKILL_NAMES), *extra_skills):
            skill_dir = skills_root / name
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text("test skill\n", encoding="utf-8")
        return codex_home, skills_root

    def write_disabled_skill_config(
        self,
        codex_home: Path,
        skills_root: Path,
        names: set[str] | frozenset[str],
        *,
        enabled_name: str | None = None,
    ) -> None:
        lines = []
        for name in sorted(names):
            enabled = "true" if name == enabled_name else "false"
            lines.extend(
                (
                    "[[skills.config]]",
                    f'path = "{skills_root / name}"',
                    f"enabled = {enabled}",
                    "",
                )
            )
        codex_home.mkdir(parents=True, exist_ok=True)
        (codex_home / "config.toml").write_text("\n".join(lines), encoding="utf-8")

    def test_parse_version_handles_current_cli_formats(self) -> None:
        audit = load_audit_module()

        self.assertEqual(audit.parse_version("codex-cli 0.135.0"), "0.135.0")
        self.assertEqual(audit.parse_version("2.1.159 (Claude Code)"), "2.1.159")
        self.assertEqual(audit.parse_version("tool 1.15.13"), "1.15.13")

    def test_default_cli_checks_only_first_class_surfaces(self) -> None:
        audit = load_audit_module()

        check_names = [check[0] for check in audit.CLI_CHECKS]

        self.assertEqual(check_names, ["codex", "claude"])

    def test_cli_check_reports_installed_version_without_online_latest(self) -> None:
        audit = load_audit_module()

        result = audit.check_cli(
            "python",
            (sys.executable, "--version"),
            package_name=None,
            required=True,
            online=False,
        )

        self.assertEqual(result.name, "python")
        self.assertEqual(result.status, "ok")
        self.assertTrue(result.required)
        self.assertRegex(result.installed, r"^\d+\.\d+\.\d+")
        self.assertIsNone(result.latest)

    def test_missing_optional_tool_is_nonfatal_by_default(self) -> None:
        audit = load_audit_module()
        checks = [
            audit.CheckResult(
                name="opencode",
                status="missing",
                required=False,
                detail="not installed",
            )
        ]

        self.assertFalse(audit.should_fail(checks, strict=False))
        self.assertTrue(audit.should_fail(checks, strict=True))

    def test_missing_required_tool_fails(self) -> None:
        audit = load_audit_module()
        checks = [
            audit.CheckResult(
                name="codex",
                status="missing",
                required=True,
                detail="not installed",
            )
        ]

        self.assertTrue(audit.should_fail(checks, strict=False))

    def test_superpowers_state_table_allows_disabled_inactive_and_active_states(self) -> None:
        audit = load_audit_module()

        with self.subTest(state="disabled"):
            with tempfile.TemporaryDirectory() as tmpdir:
                root = Path(tmpdir)
                checkout = root / "superpowers"
                agents_home = root / ".agents"

                result = audit.check_superpowers(checkout, agents_home, online=False)

                self.assertEqual(result.status, "disabled", msg=result.detail)
                self.assertFalse(result.required)
                self.assertFalse(audit.should_fail([result], strict=False))
                self.assertFalse(audit.should_fail([result], strict=True))

        with self.subTest(state="inactive"):
            with tempfile.TemporaryDirectory() as tmpdir:
                root = Path(tmpdir)
                checkout = self.create_superpowers_checkout(root)
                agents_home = root / ".agents"

                result = audit.check_superpowers(checkout, agents_home, online=False)

                self.assertEqual(result.status, "inactive", msg=result.detail)
                self.assertFalse(result.required)
                self.assertFalse(audit.should_fail([result], strict=False))

        with self.subTest(state="active"):
            with tempfile.TemporaryDirectory() as tmpdir:
                root = Path(tmpdir)
                checkout = self.create_superpowers_checkout(root)
                agents_home = self.create_agents_symlink(root, checkout / "skills")

                result = audit.check_superpowers(checkout, agents_home, online=False)

                self.assertEqual(result.status, "active", msg=result.detail)
                self.assertFalse(result.required)
                self.assertEqual(result.installed, result.latest)
                self.assertFalse(audit.should_fail([result], strict=False))

    def test_inactive_superpowers_checkout_does_not_require_remote_freshness(self) -> None:
        audit = load_audit_module()
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            checkout = self.create_superpowers_checkout(root)
            working = root / "superpowers-working"
            skill = working / "skills" / "example" / "SKILL.md"
            skill.write_text("updated upstream skill\n", encoding="utf-8")
            self.run_git(working, "add", "skills/example/SKILL.md")
            self.run_git(working, "commit", "-m", "Update skill")
            self.run_git(working, "push", "origin", "main")
            agents_home = root / ".agents"

            result = audit.check_superpowers(checkout, agents_home, online=True)

            self.assertEqual(result.status, "inactive", msg=result.detail)
            self.assertFalse(result.required)
            self.assertFalse(audit.should_fail([result], strict=False))

    def test_superpowers_checkout_flags_dangling_and_wrong_skills_symlinks(self) -> None:
        audit = load_audit_module()

        for link_state in ("dangling", "wrong"):
            with self.subTest(link_state=link_state):
                with tempfile.TemporaryDirectory() as tmpdir:
                    root = Path(tmpdir)
                    checkout = self.create_superpowers_checkout(root)
                    wrong_target = root / "wrong-skills"
                    if link_state == "wrong":
                        wrong_target.mkdir()
                    agents_home = self.create_agents_symlink(root, wrong_target)

                    result = audit.check_superpowers(checkout, agents_home, online=False)

                    self.assertEqual(result.status, "error")
                    self.assertIn("skills symlink", result.detail)
                    self.assertTrue(audit.should_fail([result], strict=False))

    def test_active_superpowers_checkout_flags_invalid_and_dirty_checkouts(self) -> None:
        audit = load_audit_module()

        with self.subTest(checkout_state="invalid"):
            with tempfile.TemporaryDirectory() as tmpdir:
                root = Path(tmpdir)
                checkout = root / "superpowers"
                (checkout / "skills").mkdir(parents=True)
                agents_home = self.create_agents_symlink(root, checkout / "skills")

                result = audit.check_superpowers(checkout, agents_home, online=False)

                self.assertEqual(result.status, "error")
                self.assertTrue(audit.should_fail([result], strict=False))

        with self.subTest(checkout_state="dirty"):
            with tempfile.TemporaryDirectory() as tmpdir:
                root = Path(tmpdir)
                checkout = self.create_superpowers_checkout(root)
                agents_home = self.create_agents_symlink(root, checkout / "skills")
                (checkout / "dirty.txt").write_text("dirty\n", encoding="utf-8")

                result = audit.check_superpowers(checkout, agents_home, online=False)

                self.assertEqual(result.status, "dirty")
                self.assertTrue(audit.should_fail([result], strict=False))

    def test_codex_lean_mode_disables_every_reviewed_upstream_skill(self) -> None:
        audit = load_audit_module()
        with tempfile.TemporaryDirectory() as tmpdir:
            codex_home, skills_root = self.create_curated_superpowers(
                Path(tmpdir),
                audit,
                version="9.1.0",
            )
            self.write_disabled_skill_config(
                codex_home,
                skills_root,
                audit.SUPERPOWERS_SKILL_NAMES,
            )

            result = audit.check_codex_superpowers_skills(codex_home)

            self.assertEqual(result.status, "disabled", msg=result.detail)
            self.assertIn("all 14", result.detail)
            self.assertFalse(audit.should_fail([result], strict=True))

    def test_codex_lean_mode_flags_enabled_or_uncovered_upstream_skills(self) -> None:
        audit = load_audit_module()
        for state in ("enabled", "missing"):
            with self.subTest(state=state), tempfile.TemporaryDirectory() as tmpdir:
                codex_home, skills_root = self.create_curated_superpowers(Path(tmpdir), audit)
                names = set(audit.SUPERPOWERS_SKILL_NAMES)
                enabled_name = None
                if state == "enabled":
                    enabled_name = "writing-plans"
                else:
                    names.remove("writing-plans")
                self.write_disabled_skill_config(
                    codex_home,
                    skills_root,
                    names,
                    enabled_name=enabled_name,
                )

                result = audit.check_codex_superpowers_skills(codex_home)

                self.assertEqual(result.status, "error", msg=result.detail)
                self.assertIn("writing-plans", result.detail)
                self.assertTrue(audit.should_fail([result], strict=False))

    def test_codex_lean_mode_flags_new_upstream_skill_after_plugin_update(self) -> None:
        audit = load_audit_module()
        with tempfile.TemporaryDirectory() as tmpdir:
            codex_home, skills_root = self.create_curated_superpowers(
                Path(tmpdir),
                audit,
                extra_skills=("new-upstream-workflow",),
            )
            self.write_disabled_skill_config(
                codex_home,
                skills_root,
                audit.SUPERPOWERS_SKILL_NAMES,
            )

            result = audit.check_codex_superpowers_skills(codex_home)

            self.assertEqual(result.status, "error", msg=result.detail)
            self.assertIn("new-upstream-workflow", result.detail)

    def test_codex_lean_mode_flags_uncovered_plugin_version_root(self) -> None:
        audit = load_audit_module()
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            codex_home, configured_root = self.create_curated_superpowers(root, audit)
            _, updated_root = self.create_curated_superpowers(
                root,
                audit,
                version="6.4.0",
            )
            self.write_disabled_skill_config(
                codex_home,
                configured_root,
                audit.SUPERPOWERS_SKILL_NAMES,
            )

            result = audit.check_codex_superpowers_skills(codex_home)

            self.assertEqual(result.status, "error", msg=result.detail)
            self.assertIn(str(updated_root), result.detail)
            self.assertIn("not disabled", result.detail)

    def test_codex_lean_mode_flags_active_manual_discovery(self) -> None:
        audit = load_audit_module()
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            codex_home, configured_root = self.create_curated_superpowers(root, audit)
            self.write_disabled_skill_config(
                codex_home,
                configured_root,
                audit.SUPERPOWERS_SKILL_NAMES,
            )
            manual_root = root / "manual-superpowers" / "skills"
            for name in audit.SUPERPOWERS_SKILL_NAMES:
                skill_dir = manual_root / name
                skill_dir.mkdir(parents=True)
                (skill_dir / "SKILL.md").write_text("test skill\n", encoding="utf-8")
            agents_home = self.create_agents_symlink(root, manual_root)

            result = audit.check_codex_superpowers_skills(codex_home, agents_home)

            self.assertEqual(result.status, "error", msg=result.detail)
            self.assertIn(str(manual_root), result.detail)
            self.assertIn("not disabled", result.detail)

    def test_codex_full_upstream_mode_remains_a_valid_optional_state(self) -> None:
        audit = load_audit_module()
        with tempfile.TemporaryDirectory() as tmpdir:
            codex_home, _ = self.create_curated_superpowers(Path(tmpdir), audit)

            result = audit.check_codex_superpowers_skills(codex_home)

            self.assertEqual(result.status, "active", msg=result.detail)
            self.assertFalse(audit.should_fail([result], strict=True))

    def test_claude_generated_bundle_matches_renderer(self) -> None:
        audit = load_audit_module()

        result = audit.check_claude_generated_bundle(REPO_ROOT)

        self.assertEqual(result.status, "ok", msg=result.detail)
        self.assertTrue(result.required)

    def test_repo_only_audit_skips_local_cli_and_superpowers_checks(self) -> None:
        audit = load_audit_module()

        checks = audit.run_audit(
            REPO_ROOT,
            Path("/missing/superpowers"),
            Path("/missing/agents"),
            online=False,
            repo_only=True,
        )

        self.assertEqual([check.name for check in checks], ["claude-generated-bundle"])


if __name__ == "__main__":
    unittest.main()
