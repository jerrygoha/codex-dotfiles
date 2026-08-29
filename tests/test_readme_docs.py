import re
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
LANGUAGE_SWITCHER = "[English](README.md) | [한국어](README.ko.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md)"


class ReadmeDocsTests(unittest.TestCase):
    def assert_contains_any(
        self,
        contents: str,
        alternatives: tuple[str, ...],
        *,
        message: str,
    ) -> None:
        normalized = " ".join(contents.casefold().split())
        self.assertTrue(
            any(alternative.casefold() in normalized for alternative in alternatives),
            message,
        )

    def assert_codex_superpowers_choice_contract(
        self,
        contents: str,
        *,
        relative: str,
    ) -> None:
        paragraphs = [
            " ".join(paragraph.casefold().split())
            for paragraph in re.split(r"\n\s*\n", contents)
        ]
        context = " ".join(
            paragraph
            for paragraph in paragraphs
            if "superpowers" in paragraph
            or "--superpowers-mode" in paragraph
            or "skip" in paragraph
        )

        self.assertIn("superpowers", context, relative)
        self.assert_contains_any(
            context,
            ("optional", "opt-in", "user choice"),
            message=f"{relative} must describe Superpowers as optional",
        )
        self.assertRegex(
            context,
            r"(default|by default).{0,120}\bskip\b|\bskip\b.{0,120}(default|by default)",
            f"{relative} must make skip the Codex default",
        )
        self.assertIn(
            "--superpowers-mode manual",
            context,
            f"{relative} must document the explicit manual opt-in",
        )
        self.assert_contains_any(
            context,
            (
                "does not deactivate",
                "does not disable",
                "does not remove",
                "leaves existing discovery unchanged",
                "preserves existing discovery",
                "non-mutating",
            ),
            message=(
                f"{relative} must explain that skip does not deactivate existing discovery"
            ),
        )
        self.assertIn("model", context, f"{relative} must mention model selection")
        self.assertIn("reasoning", context, f"{relative} must mention reasoning selection")
        self.assert_contains_any(
            context,
            (
                "independent of the superpowers",
                "independent from the superpowers",
                "superpowers choice does not select",
                "superpowers choice does not pin",
                "superpowers choice does not change",
            ),
            message=(
                f"{relative} must keep model and reasoning selection independent "
                "from the Superpowers choice"
            ),
        )
        for phrase in ("curated", "manual", "duplicate"):
            self.assertIn(
                phrase,
                context,
                f"{relative} must retain the curated/manual duplicate warning",
            )

    def assert_claude_superpowers_choice_contract(
        self,
        contents: str,
        *,
        relative: str,
    ) -> None:
        normalized = " ".join(contents.casefold().split())

        for phrase in ("claude", "superpowers", "process-first-agents"):
            self.assertIn(
                phrase,
                normalized,
                f"{relative} must distinguish the Claude setup surfaces",
            )
        self.assert_contains_any(
            normalized,
            ("optional", "user choice", "ask the user", "user-approved"),
            message=f"{relative} must make Claude Superpowers a user choice",
        )
        self.assert_contains_any(
            normalized,
            (
                "separate from",
                "independent of",
                "independent from",
                "without superpowers",
                "does not require superpowers",
            ),
            message=(
                f"{relative} must separate Claude Superpowers from process-first-agents"
            ),
        )

    def test_main_readme_has_language_switcher_and_value_props(self) -> None:
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")

        self.assertIn(LANGUAGE_SWITCHER, readme)
        self.assertIn("Codex and Claude Code", readme)
        self.assertIn("superpowers", readme)
        self.assertIn("subagents", readme)
        self.assertIn("token-efficient", readme)

    def test_harness_docs_define_adaptive_runtime_model_policy(self) -> None:
        codex = (REPO_ROOT / "docs" / "README.codex.md").read_text(encoding="utf-8")
        claude = (REPO_ROOT / "docs" / "README.claude.md").read_text(encoding="utf-8")

        for phrase in (
            "Existing Codex target",
            "Fresh Codex target",
            "preserves",
            "model_reasoning_effort",
            "no model or effort pin",
        ):
            self.assertIn(phrase, codex)

        for phrase in (
            "`model: inherit`",
            "omits `effort`",
            "session effort",
            "`/model`",
            "`/effort`",
        ):
            self.assertIn(phrase, claude)

    def test_readmes_mark_codex_claude_as_only_first_class_surfaces(self) -> None:
        expectations = {
            "README.md": (
                "Current Supported Surfaces",
                "Codex and Claude Code are the only first-class setup targets",
                "OpenCode and OpenClaw are legacy/reference material, not active service targets",
            ),
            "README.ko.md": (
                "현재 지원 표면",
                "Codex와 Claude Code만 first-class setup target",
                "OpenCode와 OpenClaw는 legacy/reference material이며 active service target이 아닙니다",
            ),
            "README.ja.md": (
                "現在のサポート対象",
                "Codex と Claude Code だけが first-class setup target",
                "OpenCode と OpenClaw は legacy/reference material であり active service target ではありません",
            ),
            "README.zh-CN.md": (
                "当前支持范围",
                "只有 Codex 和 Claude Code 是 first-class setup target",
                "OpenCode 和 OpenClaw 是 legacy/reference material，不是 active service target",
            ),
        }

        for relative, phrases in expectations.items():
            with self.subTest(relative=relative):
                readme = (REPO_ROOT / relative).read_text(encoding="utf-8")
                for phrase in phrases:
                    self.assertIn(phrase, readme)

    def test_main_readme_documents_private_project_skills_stay_local(self) -> None:
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")

        expected_phrases = (
            "Private Project Skills",
            "Do not commit private project skills such as auto-eva",
            "`~/.codex/skills`",
            "`~/.claude/skills`",
            "templates and public-safe process guidance",
        )
        for phrase in expected_phrases:
            self.assertIn(phrase, readme)

    def test_translated_readmes_exist_with_language_switcher(self) -> None:
        for relative in ("README.ko.md", "README.ja.md", "README.zh-CN.md"):
            contents = (REPO_ROOT / relative).read_text(encoding="utf-8")
            self.assertIn(LANGUAGE_SWITCHER, contents)

    def test_public_readmes_share_navigation_pipeline_and_architecture_contract(self) -> None:
        for relative in (
            "README.md",
            "README.ko.md",
            "README.ja.md",
            "README.zh-CN.md",
        ):
            with self.subTest(relative=relative):
                contents = (REPO_ROOT / relative).read_text(encoding="utf-8")
                self.assertGreaterEqual(contents.count("```mermaid"), 2)
                self.assertIn("flowchart LR", contents)
                self.assertIn("flowchart TB", contents)
                for phrase in (
                    "docs/README.codex.md",
                    "docs/README.claude.md",
                    "docs/portable-runtime-adapters.md",
                    "prompts/setup-portable-runtime.md",
                    "docs/agent-bootstrap-structure.md",
                    "shared/agent-core.md",
                    "benchmarks/README.md",
                    "Basic Memory",
                    "Computer Use",
                ):
                    self.assertIn(phrase, contents)

    def test_public_readmes_collapse_long_copy_paste_prompts(self) -> None:
        for relative in (
            "README.md",
            "README.ko.md",
            "README.ja.md",
            "README.zh-CN.md",
        ):
            with self.subTest(relative=relative):
                contents = (REPO_ROOT / relative).read_text(encoding="utf-8")
                self.assertGreaterEqual(contents.count("<details>"), 2)
                self.assertEqual(
                    contents.count("<details>"),
                    contents.count("</details>"),
                )

    def test_copy_paste_prompts_use_risk_proportionate_verification(self) -> None:
        section_bounds = {
            "README.md": (
                "## Target Repository Claude Code Prompt",
                "## When To Use Each Prompt",
            ),
            "README.ko.md": (
                "## 대상 프로젝트용 Claude Code 프롬프트",
                "## 프롬프트별 사용 시점",
            ),
            "README.ja.md": (
                "## 対象プロジェクト用 Claude Code プロンプト",
                "## 各プロンプトを使う場面",
            ),
            "README.zh-CN.md": (
                "## 目标项目 Claude Code 提示词",
                "## 每个提示词的使用场景",
            ),
        }
        forbidden_phrases = {
            "README.md": ("use tdd for behavior changes", "tdd write gate"),
            "README.ko.md": ("behavior change에는 tdd를 사용", "tdd write gate"),
            "README.ja.md": ("behavior change には tdd", "tdd write gate"),
            "README.zh-CN.md": ("行为变更使用 tdd", "tdd write gate"),
        }

        for relative, (start_heading, end_heading) in section_bounds.items():
            with self.subTest(relative=relative):
                contents = (REPO_ROOT / relative).read_text(encoding="utf-8")
                prompt = contents.split(start_heading, 1)[1].split(end_heading, 1)[0]
                normalized = " ".join(prompt.casefold().split())

                for phrase in (
                    "test-first",
                    "invalidated evidence",
                    "full regression",
                    "unrun",
                ):
                    self.assertIn(
                        phrase,
                        normalized,
                        f"{relative} copy/paste prompt must include {phrase!r}",
                    )
                for phrase in forbidden_phrases[relative]:
                    self.assertNotIn(
                        phrase,
                        normalized,
                        f"{relative} copy/paste prompt must not require unconditional TDD",
                    )

    def test_repo_metadata_doc_exists(self) -> None:
        metadata = (REPO_ROOT / "docs" / "repo-metadata.md").read_text(encoding="utf-8")

        self.assertIn("Repository description", metadata)
        self.assertIn("Topics", metadata)
        self.assertIn("Social preview", metadata)

    def test_codex_superpowers_docs_explain_plugin_and_manual_modes(self) -> None:
        expected_phrases = (
            "Codex App curated Superpowers plugin",
            "manual ~/.codex/superpowers fallback",
            "duplicate skill entries",
        )

        for relative in ("README.md", "docs/README.codex.md", ".codex/INSTALL.md"):
            contents = (REPO_ROOT / relative).read_text(encoding="utf-8")
            for phrase in expected_phrases:
                self.assertIn(phrase, contents)

    def test_codex_docs_and_setup_prompts_define_optional_superpowers_policy(self) -> None:
        for relative in (
            "README.md",
            "docs/README.codex.md",
            "docs/global-guardrail-setup.md",
            ".codex/INSTALL.md",
            "prompts/fresh-install.md",
            "prompts/setup-codex-current-harness.md",
        ):
            with self.subTest(relative=relative):
                contents = (REPO_ROOT / relative).read_text(encoding="utf-8")
                self.assert_codex_superpowers_choice_contract(
                    contents,
                    relative=relative,
                )

    def test_shared_setup_prompt_treats_superpowers_as_a_user_choice(self) -> None:
        prompt = (REPO_ROOT / "prompts" / "setup-shared-core.md").read_text(
            encoding="utf-8"
        )

        self.assertIn("superpowers", prompt.casefold())
        self.assert_contains_any(
            prompt,
            ("optional", "ask the user", "user choice", "user-approved"),
            message="the shared setup prompt must not auto-install Superpowers",
        )

    def test_claude_docs_and_setup_prompt_keep_superpowers_separate(self) -> None:
        for relative in (
            "README.md",
            "docs/README.claude.md",
            "docs/global-guardrail-setup.md",
            "prompts/setup-claude-current-harness.md",
        ):
            with self.subTest(relative=relative):
                contents = (REPO_ROOT / relative).read_text(encoding="utf-8")
                self.assert_claude_superpowers_choice_contract(
                    contents,
                    relative=relative,
                )

    def test_current_harness_setup_chooses_a_target_local_skill_mode(self) -> None:
        for relative in (
            "prompts/fresh-install.md",
            "prompts/setup-codex-current-harness.md",
            "prompts/setup-claude-current-harness.md",
            "docs/README.codex.md",
            "docs/README.claude.md",
        ):
            with self.subTest(relative=relative):
                contents = " ".join(
                    (REPO_ROOT / relative).read_text(encoding="utf-8").split()
                )
                for phrase in (
                    "lean catalog skills",
                    "full upstream Superpowers",
                    "neither",
                    "target-supported",
                    "path-specific",
                ):
                    self.assertIn(phrase, contents)

    def test_docs_explain_agent_stack_audit_command(self) -> None:
        for relative in (
            "README.md",
            "README.ko.md",
            "README.ja.md",
            "README.zh-CN.md",
            "docs/README.codex.md",
            "docs/README.claude.md",
        ):
            contents = (REPO_ROOT / relative).read_text(encoding="utf-8")
            self.assertIn("scripts/audit_agent_stack.py", contents)

    def test_translated_readmes_mention_duplicate_superpowers_discovery(self) -> None:
        expected_phrases = {
            "README.ko.md": "중복 skill 항목",
            "README.ja.md": "重複する skill 項目",
            "README.zh-CN.md": "重复的 skill 条目",
        }

        for relative, phrase in expected_phrases.items():
            contents = (REPO_ROOT / relative).read_text(encoding="utf-8")
            self.assertIn(phrase, contents)

    def test_translated_readmes_preserve_optional_superpowers_semantics(self) -> None:
        locale_markers = {
            "README.ko.md": {
                "optional": ("optional", "선택", "선택 사항"),
                "default": ("default", "기본"),
            },
            "README.ja.md": {
                "optional": ("optional", "任意", "選択"),
                "default": ("default", "デフォルト", "既定"),
            },
            "README.zh-CN.md": {
                "optional": ("optional", "可选", "选择"),
                "default": ("default", "默认"),
            },
        }

        for relative, markers in locale_markers.items():
            with self.subTest(relative=relative):
                contents = (REPO_ROOT / relative).read_text(encoding="utf-8")
                normalized = " ".join(contents.casefold().split())

                self.assertIn("superpowers", normalized)
                self.assertIn("skip", normalized)
                self.assertIn("--superpowers-mode manual", normalized)
                self.assert_contains_any(
                    normalized,
                    markers["optional"],
                    message=f"{relative} must preserve optional semantics",
                )
                self.assert_contains_any(
                    normalized,
                    markers["default"],
                    message=f"{relative} must preserve default-skip semantics",
                )

    def test_all_readmes_define_codex_lean_mode_as_full_upstream_disable(self) -> None:
        expectations = {
            "README.md": "every discovered upstream Superpowers skill is disabled",
            "README.ko.md": "발견된 upstream Superpowers skill을 모두 비활성화합니다",
            "README.ja.md": "検出された upstream Superpowers skill をすべて無効化します",
            "README.zh-CN.md": "所有发现的 upstream Superpowers skill 都保持禁用",
        }

        for relative, phrase in expectations.items():
            with self.subTest(relative=relative):
                contents = (REPO_ROOT / relative).read_text(encoding="utf-8")
                self.assertIn("Codex lean mode", contents)
                self.assertIn(phrase, contents)

    def test_readme_links_vibe_coding_guardrails(self) -> None:
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")

        self.assertIn("docs/vibe-coding-guardrails.md", readme)
        self.assertIn("docs/global-guardrail-setup.md", readme)
        self.assertIn("prompts/apply-vibe-coding-guardrails.md", readme)
        self.assertIn("prompts/start-with-vibe-coding-guardrails.md", readme)

    def test_readme_explains_guardrail_workflows_near_the_top(self) -> None:
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        introduction = readme[:7000]

        expected_phrases = (
            "What You Can Ask An Agent To Do",
            "Install global defaults",
            "Apply guardrails to a project",
            "Start feature work inside a guarded project",
            "Update this bootstrap after repository changes",
            "Optional tooling is decision-based",
        )
        for phrase in expected_phrases:
            self.assertIn(phrase, introduction)

    def test_all_readmes_include_public_target_repo_claude_prompt(self) -> None:
        expectations = {
            "README.md": (
                "Target Repository Claude Code Prompt",
                "Reference repository:",
                "https://github.com/hun99999/agent-bootstrap",
                "Apply agent-bootstrap vibe-coding guardrails to this project.",
                "git status --short --branch",
                "optional tool inventory",
                "Obsidian",
                "Lumin Repo Lens",
                "scan range",
                "Do not install optional tools automatically",
            ),
            "README.ko.md": (
                "대상 프로젝트용 Claude Code 프롬프트",
                "참조 레포:",
                "https://github.com/hun99999/agent-bootstrap",
                "이 프로젝트에 agent-bootstrap 기반 vibe-coding guardrails를 적용해줘.",
                "git status --short --branch",
                "optional tool inventory",
                "Obsidian",
                "Lumin Repo Lens",
                "scan range",
                "선택 도구를 자동 설치하지 마라",
            ),
            "README.ja.md": (
                "対象プロジェクト用 Claude Code プロンプト",
                "参照リポジトリ:",
                "https://github.com/hun99999/agent-bootstrap",
                "このプロジェクトに agent-bootstrap ベースの vibe-coding guardrails を適用してください。",
                "git status --short --branch",
                "optional tool inventory",
                "Obsidian",
                "Lumin Repo Lens",
                "scan range",
                "任意ツールを自動インストールしない",
            ),
            "README.zh-CN.md": (
                "目标项目 Claude Code 提示词",
                "参考仓库:",
                "https://github.com/hun99999/agent-bootstrap",
                "请把 agent-bootstrap 的 vibe-coding guardrails 应用到这个项目。",
                "git status --short --branch",
                "optional tool inventory",
                "Obsidian",
                "Lumin Repo Lens",
                "scan range",
                "不要自动安装可选工具",
            ),
        }

        for relative, phrases in expectations.items():
            with self.subTest(relative=relative):
                readme = (REPO_ROOT / relative).read_text(encoding="utf-8")
                for phrase in phrases:
                    self.assertIn(phrase, readme)
                self.assertNotIn("/" + "Users/hooooonje/codex-dotfiles", readme)

    def test_korean_readme_explains_guardrail_workflows_near_the_top(self) -> None:
        readme = (REPO_ROOT / "README.ko.md").read_text(encoding="utf-8")
        introduction = readme[:7000]

        expected_phrases = (
            "에이전트에게 맡길 수 있는 일",
            "전역 기본값 설치",
            "프로젝트에 guardrail 적용",
            "guardrail이 있는 프로젝트에서 기능 작업 시작",
            "이 bootstrap 업데이트/재점검",
            "선택 도구는 판단 후 사용",
        )
        for phrase in expected_phrases:
            self.assertIn(phrase, introduction)

    def test_readme_links_repo_structure_and_update_prompt(self) -> None:
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")

        self.assertIn("docs/agent-bootstrap-structure.md", readme)
        self.assertIn("prompts/update-agent-bootstrap.md", readme)

    def test_readme_routes_explicit_handoffs_through_the_skill_catalog(self) -> None:
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        normalized = " ".join(readme.casefold().split())

        for relative in (
            "skills/README.md",
            "docs/codex-skills.md",
            "prompts/setup-codex-skills.md",
        ):
            self.assertIn(relative.casefold(), normalized)

        handoff_context = " ".join(
            paragraph
            for paragraph in re.split(r"\n\s*\n", normalized)
            if "handoff" in paragraph
        )
        self.assertTrue(handoff_context, "README.md must catalog the handoff skill")
        self.assert_contains_any(
            handoff_context,
            ("explicit-use", "explicit use", "only when explicitly", "use only when"),
            message="README.md must describe handoff as an explicit-use skill",
        )

    def test_korean_readme_links_repo_structure_and_update_prompt(self) -> None:
        readme = (REPO_ROOT / "README.ko.md").read_text(encoding="utf-8")

        self.assertIn("docs/agent-bootstrap-structure.md", readme)
        self.assertIn("prompts/update-agent-bootstrap.md", readme)

    def test_translated_readmes_link_repo_structure_and_update_prompt(self) -> None:
        for relative in ("README.ko.md", "README.ja.md", "README.zh-CN.md"):
            with self.subTest(relative=relative):
                readme = (REPO_ROOT / relative).read_text(encoding="utf-8")

                self.assertIn("docs/agent-bootstrap-structure.md", readme)
                self.assertIn("prompts/update-agent-bootstrap.md", readme)

    def test_all_readmes_put_master_prompt_near_the_top(self) -> None:
        expectations = {
            "README.md": (
                "## Master Prompt",
                "Paste this into Codex or Claude Code",
                "First read AGENTS.md",
                "git status --short --branch",
                "Choose the smallest valid scope",
                "Do not install optional tools just because they are mentioned",
                "run post-write review",
                "verification results",
                "Bootstrap a process-first AI coding environment for Codex and Claude Code",
            ),
            "README.ko.md": (
                "## 마스터 프롬프트",
                "아래를 Codex 또는 Claude Code에 그대로 붙여넣습니다",
                "먼저 AGENTS.md",
                "git status --short --branch",
                "가장 작은 유효 범위",
                "언급됐다는 이유만으로 선택 도구를 설치하지 마십시오",
                "post-write review",
                "검증 결과",
                "Codex와 Claude Code를 위한",
            ),
            "README.ja.md": (
                "## マスタープロンプト",
                "次を Codex または Claude Code にそのまま貼り付けます",
                "まず AGENTS.md",
                "git status --short --branch",
                "最小の有効スコープ",
                "言及されているだけの理由で任意ツールをインストールしないでください",
                "post-write review",
                "検証結果",
                "Codex と Claude Code 向け",
            ),
            "README.zh-CN.md": (
                "## 主提示词",
                "把下面内容原样粘贴给 Codex 或 Claude Code",
                "先阅读 AGENTS.md",
                "git status --short --branch",
                "最小有效范围",
                "不要仅仅因为文档提到某个可选工具就安装它",
                "post-write review",
                "验证结果",
                "面向 Codex 和 Claude Code",
            ),
        }

        for relative, phrases in expectations.items():
            with self.subTest(relative=relative):
                readme = (REPO_ROOT / relative).read_text(encoding="utf-8")
                for phrase in phrases:
                    self.assertIn(phrase, readme)
                self.assertLess(readme.index(phrases[0]), readme.index(phrases[-1]))

    def test_all_readmes_explain_detailed_guardrail_workflow(self) -> None:
        expectations = {
            "README.md": (
                "Quick Start",
                "Choose the scope first",
                "When To Use Each Prompt",
                "What The Guardrails Enforce",
                "Optional Tools And Installation Policy",
                "Maintaining This Repository",
                "Do not install optional tools just because they are mentioned",
            ),
            "README.ko.md": (
                "빠른 시작",
                "먼저 범위를 고릅니다",
                "프롬프트별 사용 시점",
                "Guardrail이 강제하는 것",
                "선택 도구와 설치 정책",
                "이 레포 유지보수",
                "언급됐다는 이유만으로 선택 도구를 설치하지 않습니다",
            ),
            "README.ja.md": (
                "クイックスタート",
                "最初にスコープを選ぶ",
                "各プロンプトを使う場面",
                "Guardrail が強制すること",
                "任意ツールとインストールポリシー",
                "このリポジトリの保守",
                "言及されているだけの理由で任意ツールをインストールしません",
            ),
            "README.zh-CN.md": (
                "快速开始",
                "先选择范围",
                "每个提示词的使用场景",
                "Guardrail 强制的内容",
                "可选工具和安装策略",
                "维护这个仓库",
                "不要仅仅因为文档提到某个可选工具就安装它",
            ),
        }

        for relative, phrases in expectations.items():
            with self.subTest(relative=relative):
                readme = (REPO_ROOT / relative).read_text(encoding="utf-8")
                for phrase in phrases:
                    self.assertIn(phrase, readme)

    def test_agent_bootstrap_structure_doc_covers_boundaries_and_update_flow(self) -> None:
        structure = (REPO_ROOT / "docs" / "agent-bootstrap-structure.md").read_text(
            encoding="utf-8"
        )

        expected_phrases = (
            "Shared Core",
            "Harness Adapters",
            "Generated Artifacts",
            "Source Of Truth",
            "Do not edit generated Claude plugin agents by hand",
            "Update Flow",
            "python3 scripts/render_claude_plugin.py --partner-name",
            "python3 -m unittest discover -s tests -p 'test_*.py'",
            "python3 scripts/audit_agent_stack.py",
            "No private paths",
            "Optional Claude Code skill catalog workflow",
            "docs/claude-skills.md",
        )
        for phrase in expected_phrases:
            self.assertIn(phrase, structure)

    def test_update_prompt_covers_pull_render_install_and_review_loop(self) -> None:
        prompt = (REPO_ROOT / "prompts" / "update-agent-bootstrap.md").read_text(
            encoding="utf-8"
        )

        expected_phrases = (
            "Update agent-bootstrap from the current repository state",
            "git status",
            "git pull --ff-only",
            "docs/agent-bootstrap-structure.md",
            "pre-write lens",
            "python3 scripts/render_claude_plugin.py --partner-name",
            "bash .codex/install.sh --partner-name",
            "python3 scripts/audit_agent_stack.py",
            "post-write review",
            "do not commit private paths",
        )
        for phrase in expected_phrases:
            self.assertIn(phrase, prompt)

    def test_harness_docs_explain_global_guardrail_install_scope(self) -> None:
        expectations = {
            "docs/README.codex.md": ("~/.codex", "user-level defaults", "new Codex sessions"),
            "docs/README.claude.md": (
                "Claude Code plugin",
                "user-level defaults",
                "new Claude Code sessions",
            ),
        }

        for relative, phrases in expectations.items():
            contents = (REPO_ROOT / relative).read_text(encoding="utf-8")
            with self.subTest(relative=relative):
                for phrase in phrases:
                    self.assertIn(phrase, contents)

    def test_claude_docs_explain_public_safe_skill_sync(self) -> None:
        claude_readme = (REPO_ROOT / "docs" / "README.claude.md").read_text(
            encoding="utf-8"
        )
        claude_skills = (REPO_ROOT / "docs" / "claude-skills.md").read_text(
            encoding="utf-8"
        )

        readme_phrases = (
            "Claude Code Skill Catalog",
            "docs/claude-skills.md",
            "~/.claude/skills",
            "karpathy-guidelines",
            "Do not install `hun-engineering-loop` as part of the public Claude Code default",
            "Do not install `chatgpt-collaboration-harness` into Claude Code",
        )
        for phrase in readme_phrases:
            self.assertIn(phrase, claude_readme)

        guide_phrases = (
            "Claude Code Skills",
            "browse, review, select, install",
            "~/.claude/skills/<skill-name>",
            "Do not install every skill automatically",
            "karpathy-guidelines",
            "public Claude Code default skill set",
            "Do not install `hun-engineering-loop` as part of the public default",
            "Do not install `chatgpt-collaboration-harness` into Claude Code",
            "private project skills",
            "quick_validate.py",
            "SKILL_BACKUP_DIR",
            "diff -ru skills/karpathy-guidelines",
        )
        for phrase in guide_phrases:
            self.assertIn(phrase, claude_skills)

        self.assertNotIn("/" + "Users/hooooonje", claude_skills)
        self.assertNotIn("rm -rf", claude_skills)


if __name__ == "__main__":
    unittest.main()
