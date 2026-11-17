import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch


REPO_ROOT = Path(__file__).resolve().parents[1]
INSTALLER = REPO_ROOT / ".codex" / "install.py"
LEGACY_INSTALLER = REPO_ROOT / "scripts" / "install.py"


class InstallScriptTests(unittest.TestCase):
    def run_installer(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                sys.executable,
                str(INSTALLER),
                "--repo-root",
                str(REPO_ROOT),
                *args,
            ],
            capture_output=True,
            text=True,
        )

    def run_legacy_installer(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                sys.executable,
                str(LEGACY_INSTALLER),
                "--repo-root",
                str(REPO_ROOT),
                *args,
            ],
            capture_output=True,
            text=True,
        )

    def run_git(self, cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", *args],
            cwd=cwd,
            capture_output=True,
            text=True,
            check=True,
        )

    def create_superpowers_remote(self, root: Path) -> tuple[Path, Path]:
        remote = root / "superpowers-remote.git"
        working = root / "superpowers-working"
        remote_result = subprocess.run(
            ["git", "init", "--bare", "--initial-branch", "main", str(remote)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(remote_result.returncode, 0, msg=remote_result.stderr)

        working_result = subprocess.run(
            ["git", "init", "--initial-branch", "main", str(working)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(working_result.returncode, 0, msg=working_result.stderr)

        self.run_git(working, "config", "user.name", "Codex Tests")
        self.run_git(working, "config", "user.email", "codex-tests@example.com")
        self.run_git(working, "remote", "add", "origin", str(remote))
        return remote, working

    def commit_superpowers_change(self, working: Path, relative_path: str, content: str, message: str) -> str:
        destination = working / relative_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(content, encoding="utf-8")
        self.run_git(working, "add", relative_path)
        self.run_git(working, "commit", "-m", message)
        self.run_git(working, "push", "origin", "main")
        return self.run_git(working, "rev-parse", "HEAD").stdout.strip()

    def create_legacy_codex_template_repo(self, root: Path) -> Path:
        repo_root = root / "codex-template-repo"
        (repo_root / ".codex" / "templates").mkdir(parents=True)
        (repo_root / "agents").mkdir()
        (repo_root / "AGENTS.md").write_text("Hello {{PARTNER_NAME}}\n", encoding="utf-8")
        (repo_root / ".codex" / "templates" / "local.md").write_text(
            "Local {{PARTNER_NAME}}\n",
            encoding="utf-8",
        )
        (repo_root / ".codex" / "templates" / "config.toml").write_text(
            'model_instructions_file = "{{CODEX_HOME_ABS}}/agents/eng-lead.md"\n',
            encoding="utf-8",
        )
        (repo_root / "agents" / "eng-lead.md").write_text("Lead {{PARTNER_NAME}}\n", encoding="utf-8")
        return repo_root

    def modify_legacy_codex_template_repo(self, repo_root: Path) -> None:
        (repo_root / "AGENTS.md").write_text("Changed {{PARTNER_NAME}}\n", encoding="utf-8")
        (repo_root / ".codex" / "templates" / "local.md").write_text(
            "Changed local {{PARTNER_NAME}}\n",
            encoding="utf-8",
        )
        (repo_root / ".codex" / "templates" / "config.toml").write_text(
            'changed_model_instructions_file = "{{CODEX_HOME_ABS}}/agents/eng-lead.md"\n',
            encoding="utf-8",
        )
        (repo_root / "agents" / "eng-lead.md").write_text(
            "Changed lead {{PARTNER_NAME}}\n",
            encoding="utf-8",
        )

    def assert_legacy_codex_install_unchanged(self, codex_home: Path) -> None:
        self.assertEqual((codex_home / "AGENTS.md").read_text(encoding="utf-8"), "Hello Hun\n")
        self.assertEqual((codex_home / "local.md").read_text(encoding="utf-8"), "Local Hun\n")
        self.assertEqual(
            (codex_home / "config.toml").read_text(encoding="utf-8"),
            f'model_instructions_file = "{codex_home.resolve()}/agents/eng-lead.md"\n',
        )
        self.assertEqual(
            (codex_home / "agents" / "eng-lead.md").read_text(encoding="utf-8"),
            "Lead Hun\n",
        )

    def test_dry_run_reports_managed_files_without_writing(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            codex_home = Path(tmpdir) / ".codex"
            agents_home = Path(tmpdir) / ".agents"
            resolved_codex_home = codex_home.resolve()
            resolved_agents_home = agents_home.resolve()
            result = self.run_installer(
                "--partner-name",
                "Hun",
                "--codex-home",
                str(codex_home),
                "--agents-home",
                str(agents_home),
                "--superpowers-mode",
                "manual",
                "--dry-run",
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("Dry run:", result.stdout)
            self.assertIn(str(resolved_codex_home / "config.toml"), result.stdout)
            self.assertIn(str(resolved_codex_home / "superpowers"), result.stdout)
            self.assertIn(str(resolved_agents_home / "skills" / "superpowers"), result.stdout)
            self.assertFalse(codex_home.exists())
            self.assertFalse(agents_home.exists())

    def test_install_dry_run_uses_codex_home_unless_overridden(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            env_home = Path(tmpdir) / "env-home"
            explicit_home = Path(tmpdir) / "explicit-home"
            with patch.dict(os.environ, CODEX_HOME=str(env_home)):
                for args, target in (
                    ([], env_home),
                    (["--codex-home", str(explicit_home)], explicit_home),
                ):
                    with self.subTest(target=target):
                        run = self.run_installer("--partner-name", "Hun", "--dry-run", *args)
                        self.assertEqual(run.returncode, 0, msg=run.stderr)
                        self.assertIn(str(target.resolve() / "config.toml"), run.stdout)
                        self.assertFalse(target.exists())

    def test_reinstall_preserves_modern_and_explicit_v1_agent_controls(self) -> None:
        for enabled, legacy in ((True, None), (False, False)):
            with self.subTest(enabled=enabled, legacy=legacy), tempfile.TemporaryDirectory() as tmpdir:
                home = Path(tmpdir) / "codex"
                home.mkdir()
                config = home / "config.toml"
                existing = (
                    f"[agents]\nenabled = {str(enabled).lower()}\n"
                    "[features]\nmemories = false\n"
                )
                if legacy is not None:
                    existing += f"multi_agent = {str(legacy).lower()}\n"
                config.write_text(existing, encoding="utf-8")
                run = self.run_installer(
                    "--partner-name", "Hun", "--codex-home", str(home),
                    "--agents-home", str(Path(tmpdir) / "agents"),
                )
                self.assertEqual(run.returncode, 0, msg=run.stderr)
                result = tomllib.loads(config.read_text(encoding="utf-8"))
                self.assertIs(result["agents"]["enabled"], enabled)
                self.assertEqual(result["features"], tomllib.loads(existing)["features"])

    def test_legacy_installer_delegates_to_codex_adapter(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            codex_home = Path(tmpdir) / ".codex"
            agents_home = Path(tmpdir) / ".agents"
            result = self.run_legacy_installer(
                "--partner-name",
                "Hun",
                "--codex-home",
                str(codex_home),
                "--agents-home",
                str(agents_home),
                "--superpowers-mode",
                "manual",
                "--dry-run",
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn(str(codex_home.resolve() / "config.toml"), result.stdout)
            self.assertIn(str(agents_home.resolve() / "skills" / "superpowers"), result.stdout)

    def test_install_writes_codex_agent_role_configs(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            codex_home = root / ".codex"
            agents_home = root / ".agents"
            remote, working = self.create_superpowers_remote(root)
            self.commit_superpowers_change(
                working,
                "skills/example/SKILL.md",
                "version 1\n",
                "Add initial skill",
            )

            result = self.run_installer(
                "--partner-name",
                "Hun",
                "--codex-home",
                str(codex_home),
                "--agents-home",
                str(agents_home),
                "--superpowers-mode",
                "manual",
                "--superpowers-remote",
                str(remote),
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            config_text = (codex_home / "config.toml").read_text(encoding="utf-8")
            self.assertIn('config_file = "agents/eng-lead.toml"', config_text)
            eng_lead_config = codex_home / "agents" / "eng-lead.toml"
            self.assertTrue(eng_lead_config.exists())
            eng_lead_text = eng_lead_config.read_text(encoding="utf-8")
            self.assertIn(
                f'model_instructions_file = "{codex_home.resolve()}/agents/eng-lead.md"',
                eng_lead_text,
            )
            self.assertNotIn("model =", eng_lead_text)

    def test_install_inherits_runtime_codex_model_policy(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            codex_home = root / ".codex"
            agents_home = root / ".agents"
            remote, working = self.create_superpowers_remote(root)
            self.commit_superpowers_change(
                working,
                "skills/example/SKILL.md",
                "version 1\n",
                "Add initial skill",
            )

            result = self.run_installer(
                "--partner-name",
                "Hun",
                "--codex-home",
                str(codex_home),
                "--agents-home",
                str(agents_home),
                "--superpowers-mode",
                "manual",
                "--superpowers-remote",
                str(remote),
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            config_text = (codex_home / "config.toml").read_text(encoding="utf-8")
            role_texts = [
                path.read_text(encoding="utf-8")
                for path in sorted((codex_home / "agents").glob("*.toml"))
            ]
            forbidden_assignments = (
                "model",
                "model_reasoning_effort",
                "model_reasoning_summary",
                "model_verbosity",
                "plan_mode_reasoning_effort",
            )

            for text in [config_text, *role_texts]:
                for key in forbidden_assignments:
                    self.assertNotRegex(text, rf"(?m)^\s*{key}\s*=")
            self.assertIn('personality = "pragmatic"', config_text)
            self.assertIn("[agents]", config_text)
            self.assertIn("[features]", config_text)

    def test_install_preserves_machine_local_runtime_policy_and_unmanaged_sections(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            codex_home = root / ".codex"
            agents_home = root / ".agents"
            role_dir = codex_home / "agents"
            role_dir.mkdir(parents=True)
            (codex_home / "config.toml").write_text(
                'model = "local-model"\n'
                'model_reasoning_effort = "medium"\n'
                'model_reasoning_summary = "concise"\n'
                'model_verbosity = "medium"\n'
                'plan_mode_reasoning_effort = "medium"\n'
                'future_runtime_key = "keep-me"\n\n'
                'projects."/repo".trust_level = "trusted"\n'
                'future.flag = true\n'
                '"future.key" = "keep"\n\n'
                '[profiles.fast]\n'
                'model = "local-fast-model"\n'
                'model_reasoning_effort = "low"\n\n'
                '[features]\n'
                'multi_agent = false\n'
                'memories = true\n\n'
                '[[skills.config]]\n'
                'path = "/local/skill/SKILL.md"\n'
                'enabled = false\n\n'
                '[marketplaces.local]\n'
                'source_type = "local"\n'
                'source = "/runtime-owned/plugin"\n',
                encoding="utf-8",
            )
            (role_dir / "worker.toml").write_text(
                'model = "local-worker-model"\n'
                'model_reasoning_effort = "max"\n',
                encoding="utf-8",
            )
            (role_dir / "reviewer.toml").write_text(
                "model = 'local-review-model' # selected locally\n"
                "model_reasoning_effort = 'ultra' # retained on reinstall\n",
                encoding="utf-8",
            )

            result = self.run_installer(
                "--partner-name",
                "Hun",
                "--codex-home",
                str(codex_home),
                "--agents-home",
                str(agents_home),
                "--superpowers-mode",
                "skip",
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            worker = (role_dir / "worker.toml").read_text(encoding="utf-8")
            reviewer = (role_dir / "reviewer.toml").read_text(encoding="utf-8")
            config = (codex_home / "config.toml").read_text(encoding="utf-8")
            self.assertIn('model = "local-worker-model"', worker)
            self.assertIn("model = 'local-review-model'", reviewer)
            self.assertIn('model_reasoning_effort = "max"', worker)
            self.assertIn("model_reasoning_effort = 'ultra'", reviewer)
            self.assertIn('model = "local-model"', config)
            self.assertIn('model_reasoning_summary = "concise"', config)
            self.assertIn('future_runtime_key = "keep-me"', config)
            self.assertIn('projects."/repo".trust_level = "trusted"', config)
            self.assertIn('future.flag = true', config)
            self.assertIn('"future.key" = "keep"', config)
            self.assertIn('[profiles.fast]', config)
            self.assertIn('model = "local-fast-model"', config)
            self.assertIn('memories = true', config)
            self.assertIn('multi_agent = true', config)
            self.assertIn('path = "/local/skill/SKILL.md"', config)
            self.assertIn('[marketplaces.local]', config)
            self.assertIn('source = "/runtime-owned/plugin"', config)
            self.assertIn("[agents]", config)

    def test_install_refuses_dirty_superpowers_checkout(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            codex_home = root / ".codex"
            agents_home = root / ".agents"
            repo_root = self.create_legacy_codex_template_repo(root)
            remote, working = self.create_superpowers_remote(root)
            self.commit_superpowers_change(
                working,
                "skills/example/SKILL.md",
                "version 1\n",
                "Add initial skill",
            )
            first_result = self.run_installer(
                "--partner-name",
                "Hun",
                "--codex-home",
                str(codex_home),
                "--agents-home",
                str(agents_home),
                "--superpowers-mode",
                "manual",
                "--superpowers-remote",
                str(remote),
                "--repo-root",
                str(repo_root),
            )
            self.assertEqual(first_result.returncode, 0, msg=first_result.stderr)
            self.assert_legacy_codex_install_unchanged(codex_home)
            self.modify_legacy_codex_template_repo(repo_root)
            dirty_skill = codex_home / "superpowers" / "skills" / "example" / "SKILL.md"
            dirty_content = "local user edits\n"
            dirty_skill.write_text(dirty_content, encoding="utf-8")

            result = self.run_installer(
                "--partner-name",
                "Hun",
                "--codex-home",
                str(codex_home),
                "--agents-home",
                str(agents_home),
                "--superpowers-mode",
                "manual",
                "--superpowers-remote",
                str(remote),
                "--repo-root",
                str(repo_root),
            )

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("dirty superpowers checkout", result.stderr)
            self.assert_legacy_codex_install_unchanged(codex_home)
            self.assertEqual(dirty_skill.read_text(encoding="utf-8"), dirty_content)

    def test_install_refuses_superpowers_branch_mismatch_before_writing_managed_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            codex_home = root / ".codex"
            agents_home = root / ".agents"
            repo_root = self.create_legacy_codex_template_repo(root)
            remote, working = self.create_superpowers_remote(root)
            self.commit_superpowers_change(
                working,
                "skills/example/SKILL.md",
                "version 1\n",
                "Add initial skill",
            )
            first_result = self.run_installer(
                "--partner-name",
                "Hun",
                "--codex-home",
                str(codex_home),
                "--agents-home",
                str(agents_home),
                "--superpowers-mode",
                "manual",
                "--superpowers-remote",
                str(remote),
                "--repo-root",
                str(repo_root),
            )
            self.assertEqual(first_result.returncode, 0, msg=first_result.stderr)
            self.assert_legacy_codex_install_unchanged(codex_home)
            self.run_git(codex_home / "superpowers", "checkout", "-b", "feature")
            self.modify_legacy_codex_template_repo(repo_root)

            result = self.run_installer(
                "--partner-name",
                "Hun",
                "--codex-home",
                str(codex_home),
                "--agents-home",
                str(agents_home),
                "--superpowers-mode",
                "manual",
                "--superpowers-remote",
                str(remote),
                "--repo-root",
                str(repo_root),
            )

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("superpowers checkout is on", result.stderr)
            self.assertIn("expected", result.stderr)
            self.assert_legacy_codex_install_unchanged(codex_home)

    def test_install_refuses_different_superpowers_remote_before_writing_managed_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            codex_home = root / ".codex"
            agents_home = root / ".agents"
            repo_root = self.create_legacy_codex_template_repo(root)
            remote, working = self.create_superpowers_remote(root)
            self.commit_superpowers_change(
                working,
                "skills/example/SKILL.md",
                "version 1\n",
                "Add initial skill",
            )
            first_result = self.run_installer(
                "--partner-name",
                "Hun",
                "--codex-home",
                str(codex_home),
                "--agents-home",
                str(agents_home),
                "--superpowers-mode",
                "manual",
                "--superpowers-remote",
                str(remote),
                "--repo-root",
                str(repo_root),
            )
            self.assertEqual(first_result.returncode, 0, msg=first_result.stderr)
            self.assert_legacy_codex_install_unchanged(codex_home)
            other_root = root / "other"
            other_root.mkdir()
            other_remote, _ = self.create_superpowers_remote(other_root)
            superpowers_root = codex_home / "superpowers"
            self.run_git(superpowers_root, "remote", "set-url", "origin", str(other_remote))
            existing_commit = self.run_git(superpowers_root, "rev-parse", "HEAD").stdout.strip()
            self.modify_legacy_codex_template_repo(repo_root)

            result = self.run_installer(
                "--partner-name",
                "Hun",
                "--codex-home",
                str(codex_home),
                "--agents-home",
                str(agents_home),
                "--superpowers-mode",
                "manual",
                "--superpowers-remote",
                str(remote),
                "--repo-root",
                str(repo_root),
            )

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("superpowers remote mismatch", result.stderr)
            self.assert_legacy_codex_install_unchanged(codex_home)
            self.assertEqual(
                self.run_git(superpowers_root, "remote", "get-url", "origin").stdout.strip(),
                str(other_remote),
            )
            self.assertEqual(
                self.run_git(superpowers_root, "rev-parse", "HEAD").stdout.strip(),
                existing_commit,
            )

    def test_install_refuses_non_git_superpowers_path_before_writing_managed_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            codex_home = root / ".codex"
            agents_home = root / ".agents"
            repo_root = self.create_legacy_codex_template_repo(root)
            remote, working = self.create_superpowers_remote(root)
            self.commit_superpowers_change(
                working,
                "skills/example/SKILL.md",
                "version 1\n",
                "Add initial skill",
            )
            first_result = self.run_installer(
                "--partner-name",
                "Hun",
                "--codex-home",
                str(codex_home),
                "--agents-home",
                str(agents_home),
                "--superpowers-mode",
                "manual",
                "--superpowers-remote",
                str(remote),
                "--repo-root",
                str(repo_root),
            )
            self.assertEqual(first_result.returncode, 0, msg=first_result.stderr)
            self.assert_legacy_codex_install_unchanged(codex_home)
            superpowers_root = codex_home / "superpowers"
            shutil.rmtree(superpowers_root)
            superpowers_root.mkdir()
            owned_file = superpowers_root / "owned.txt"
            owned_content = "user managed\n"
            owned_file.write_text(owned_content, encoding="utf-8")
            self.modify_legacy_codex_template_repo(repo_root)

            result = self.run_installer(
                "--partner-name",
                "Hun",
                "--codex-home",
                str(codex_home),
                "--agents-home",
                str(agents_home),
                "--superpowers-mode",
                "manual",
                "--superpowers-remote",
                str(remote),
                "--repo-root",
                str(repo_root),
            )

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("refusing to replace existing superpowers path", result.stderr)
            self.assert_legacy_codex_install_unchanged(codex_home)
            self.assertEqual(owned_file.read_text(encoding="utf-8"), owned_content)
            self.assertFalse((superpowers_root / ".git").exists())

    def test_install_refuses_nested_non_git_superpowers_path_before_writing_managed_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            codex_home = root / ".codex"
            agents_home = root / ".agents"
            remote, working = self.create_superpowers_remote(root)
            self.commit_superpowers_change(
                working,
                "skills/example/SKILL.md",
                "version 1\n",
                "Add initial skill",
            )
            clone_result = subprocess.run(
                ["git", "clone", str(remote), str(codex_home)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(clone_result.returncode, 0, msg=clone_result.stderr)
            superpowers_root = codex_home / "superpowers"
            superpowers_root.mkdir()

            result = self.run_installer(
                "--partner-name",
                "Hun",
                "--codex-home",
                str(codex_home),
                "--agents-home",
                str(agents_home),
                "--superpowers-mode",
                "manual",
                "--superpowers-remote",
                str(remote),
            )

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("refusing to replace existing superpowers path", result.stderr)
            self.assertFalse((codex_home / "AGENTS.md").exists())
            self.assertFalse((codex_home / "config.toml").exists())
            self.assertTrue(superpowers_root.exists())
            self.assertFalse((superpowers_root / ".git").exists())

    def test_install_refuses_diverged_superpowers_checkout_before_writing_managed_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            codex_home = root / ".codex"
            agents_home = root / ".agents"
            repo_root = self.create_legacy_codex_template_repo(root)
            remote, working = self.create_superpowers_remote(root)
            self.commit_superpowers_change(
                working,
                "skills/example/SKILL.md",
                "version 1\n",
                "Add initial skill",
            )
            first_result = self.run_installer(
                "--partner-name",
                "Hun",
                "--codex-home",
                str(codex_home),
                "--agents-home",
                str(agents_home),
                "--superpowers-mode",
                "manual",
                "--superpowers-remote",
                str(remote),
                "--repo-root",
                str(repo_root),
            )
            self.assertEqual(first_result.returncode, 0, msg=first_result.stderr)
            self.assert_legacy_codex_install_unchanged(codex_home)
            superpowers_root = codex_home / "superpowers"
            self.run_git(superpowers_root, "config", "user.name", "Codex Tests")
            self.run_git(superpowers_root, "config", "user.email", "codex-tests@example.com")
            local_skill = superpowers_root / "skills" / "local" / "SKILL.md"
            local_content = "local commit\n"
            local_skill.parent.mkdir(parents=True)
            local_skill.write_text(local_content, encoding="utf-8")
            self.run_git(superpowers_root, "add", "skills/local/SKILL.md")
            self.run_git(superpowers_root, "commit", "-m", "Add local skill")
            local_commit = self.run_git(superpowers_root, "rev-parse", "HEAD").stdout.strip()
            self.commit_superpowers_change(
                working,
                "skills/example/SKILL.md",
                "version 2\n",
                "Update skill",
            )
            self.modify_legacy_codex_template_repo(repo_root)

            result = self.run_installer(
                "--partner-name",
                "Hun",
                "--codex-home",
                str(codex_home),
                "--agents-home",
                str(agents_home),
                "--superpowers-mode",
                "manual",
                "--superpowers-remote",
                str(remote),
                "--repo-root",
                str(repo_root),
            )

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("cannot fast-forward superpowers checkout", result.stderr)
            self.assert_legacy_codex_install_unchanged(codex_home)
            self.assertEqual(
                self.run_git(superpowers_root, "rev-parse", "HEAD").stdout.strip(),
                local_commit,
            )
            self.assertEqual(local_skill.read_text(encoding="utf-8"), local_content)

    def test_install_refuses_to_replace_existing_superpowers_skills_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            codex_home = root / ".codex"
            agents_home = root / ".agents"
            repo_root = self.create_legacy_codex_template_repo(root)
            remote, working = self.create_superpowers_remote(root)
            self.commit_superpowers_change(
                working,
                "skills/example/SKILL.md",
                "version 1\n",
                "Add initial skill",
            )
            first_result = self.run_installer(
                "--partner-name",
                "Hun",
                "--codex-home",
                str(codex_home),
                "--agents-home",
                str(agents_home),
                "--superpowers-mode",
                "manual",
                "--superpowers-remote",
                str(remote),
                "--repo-root",
                str(repo_root),
            )
            self.assertEqual(first_result.returncode, 0, msg=first_result.stderr)
            self.assert_legacy_codex_install_unchanged(codex_home)
            self.modify_legacy_codex_template_repo(repo_root)
            existing_skills = agents_home / "skills" / "superpowers"
            existing_skills.unlink()
            existing_skills.mkdir()
            owned_file = existing_skills / "owned.txt"
            owned_content = "user managed\n"
            owned_file.write_text(owned_content, encoding="utf-8")

            result = self.run_installer(
                "--partner-name",
                "Hun",
                "--codex-home",
                str(codex_home),
                "--agents-home",
                str(agents_home),
                "--superpowers-mode",
                "manual",
                "--superpowers-remote",
                str(remote),
                "--repo-root",
                str(repo_root),
            )

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("refusing to replace existing superpowers skills path", result.stderr)
            self.assert_legacy_codex_install_unchanged(codex_home)
            self.assertEqual(owned_file.read_text(encoding="utf-8"), owned_content)

    def test_install_syncs_superpowers_repo_to_latest_remote_commit(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            codex_home = root / ".codex"
            agents_home = root / ".agents"
            remote, working = self.create_superpowers_remote(root)

            first_commit = self.commit_superpowers_change(
                working,
                "skills/example/SKILL.md",
                "version 1\n",
                "Add initial skill",
            )

            first_result = self.run_installer(
                "--partner-name",
                "Hun",
                "--codex-home",
                str(codex_home),
                "--agents-home",
                str(agents_home),
                "--superpowers-mode",
                "manual",
                "--superpowers-remote",
                str(remote),
            )
            self.assertEqual(first_result.returncode, 0, msg=first_result.stderr)
            self.assertEqual(
                (codex_home / "superpowers" / "skills" / "example" / "SKILL.md").read_text(encoding="utf-8"),
                "version 1\n",
            )
            self.assertEqual(
                self.run_git(codex_home / "superpowers", "rev-parse", "HEAD").stdout.strip(),
                first_commit,
            )
            skills_symlink = agents_home / "skills" / "superpowers"
            self.assertTrue(skills_symlink.is_symlink())
            self.assertEqual(skills_symlink.resolve(), (codex_home / "superpowers" / "skills").resolve())

            second_commit = self.commit_superpowers_change(
                working,
                "skills/example/SKILL.md",
                "version 2\n",
                "Update skill",
            )

            second_result = self.run_installer(
                "--partner-name",
                "Hun",
                "--codex-home",
                str(codex_home),
                "--agents-home",
                str(agents_home),
                "--superpowers-mode",
                "manual",
                "--superpowers-remote",
                str(remote),
            )
            self.assertEqual(second_result.returncode, 0, msg=second_result.stderr)
            self.assertEqual(
                (codex_home / "superpowers" / "skills" / "example" / "SKILL.md").read_text(encoding="utf-8"),
                "version 2\n",
            )
            self.assertEqual(
                self.run_git(codex_home / "superpowers", "rev-parse", "HEAD").stdout.strip(),
                second_commit,
            )
            self.assertTrue(skills_symlink.is_symlink())
            self.assertEqual(skills_symlink.resolve(), (codex_home / "superpowers" / "skills").resolve())

    def test_install_defaults_to_skipping_manual_superpowers_install(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            codex_home = root / ".codex"
            agents_home = root / ".agents"
            remote, working = self.create_superpowers_remote(root)
            self.commit_superpowers_change(
                working,
                "skills/example/SKILL.md",
                "version 1\n",
                "Add initial skill",
            )

            result = self.run_installer(
                "--partner-name",
                "Hun",
                "--codex-home",
                str(codex_home),
                "--agents-home",
                str(agents_home),
                "--superpowers-remote",
                str(remote),
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("Superpowers: skipped manual checkout and symlink", result.stdout)
            self.assertFalse((codex_home / "superpowers").exists())
            self.assertFalse((agents_home / "skills" / "superpowers").exists())

    def test_install_can_skip_manual_superpowers_install(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            codex_home = root / ".codex"
            agents_home = root / ".agents"

            result = self.run_installer(
                "--partner-name",
                "Hun",
                "--codex-home",
                str(codex_home),
                "--agents-home",
                str(agents_home),
                "--superpowers-mode",
                "skip",
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("Superpowers: skipped manual checkout and symlink", result.stdout)
            self.assertFalse((codex_home / "superpowers").exists())
            self.assertFalse((agents_home / "skills" / "superpowers").exists())

    def test_skip_preserves_existing_manual_superpowers_state(self) -> None:
        for label, skip_args in (
            ("default", ()),
            ("explicit", ("--superpowers-mode", "skip")),
        ):
            with self.subTest(mode=label), tempfile.TemporaryDirectory() as tmpdir:
                root = Path(tmpdir)
                codex_home = root / ".codex"
                agents_home = root / ".agents"
                remote, working = self.create_superpowers_remote(root)
                expected_head = self.commit_superpowers_change(
                    working,
                    "skills/example/SKILL.md",
                    "version 1\n",
                    "Add initial skill",
                )

                install_result = self.run_installer(
                    "--partner-name",
                    "Hun",
                    "--codex-home",
                    str(codex_home),
                    "--agents-home",
                    str(agents_home),
                    "--superpowers-mode",
                    "manual",
                    "--superpowers-remote",
                    str(remote),
                )
                self.assertEqual(
                    install_result.returncode,
                    0,
                    msg=install_result.stderr,
                )

                checkout = codex_home / "superpowers"
                skills_symlink = agents_home / "skills" / "superpowers"
                sentinel = checkout / "local-sentinel.txt"
                sentinel_bytes = b"preserve local state\n"
                sentinel.write_bytes(sentinel_bytes)
                original_raw_target = skills_symlink.readlink()
                original_resolved_target = skills_symlink.resolve()

                skip_result = self.run_installer(
                    "--partner-name",
                    "Hun",
                    "--codex-home",
                    str(codex_home),
                    "--agents-home",
                    str(agents_home),
                    "--superpowers-remote",
                    str(remote),
                    *skip_args,
                )

                self.assertEqual(
                    skip_result.returncode,
                    0,
                    msg=skip_result.stderr,
                )
                self.assertIn(
                    "Superpowers: skipped manual checkout and symlink",
                    skip_result.stdout,
                )
                self.assertEqual(
                    self.run_git(checkout, "rev-parse", "HEAD").stdout.strip(),
                    expected_head,
                )
                self.assertEqual(sentinel.read_bytes(), sentinel_bytes)
                self.assertTrue(skills_symlink.is_symlink())
                self.assertEqual(skills_symlink.readlink(), original_raw_target)
                self.assertEqual(
                    skills_symlink.resolve(),
                    original_resolved_target,
                )


if __name__ == "__main__":
    unittest.main()
