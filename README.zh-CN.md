# agent-bootstrap

[English](README.md) | [한국어](README.ko.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md)

[![GitHub last commit](https://img.shields.io/github/last-commit/hun99999/agent-bootstrap)](https://github.com/hun99999/agent-bootstrap/commits/main)
[![First-class runtimes](https://img.shields.io/badge/runtimes-Codex%20%7C%20Claude%20Code-5b5bd6)](#当前支持范围)
[![Benchmark policy](https://img.shields.io/badge/skills-benchmark--gated-2f855a)](benchmarks/README.md)

## 主提示词

把下面内容原样粘贴给 Codex 或 Claude Code。代理应当在这个仓库的 clone 中开始。

<details>
<summary><strong>展开一键设置提示词</strong></summary>


```text
请从这个仓库完整设置 agent-bootstrap。

先阅读 AGENTS.md, README.md, docs/agent-setup-playbook.md, docs/global-guardrail-setup.md, docs/vibe-coding-guardrails.md, docs/agent-bootstrap-structure.md, docs/local-project-knowledge-template.md。不要编造命令、包名、配置选项或 API 细节。

修改文件之前，运行 git status --short --branch。如果有未提交修改或 untracked file，停止并询问如何处理。确认当前 harness 是 Codex 还是 Claude Code，并确认我要求的范围。

渲染本地配置之前，先询问代理应如何称呼我。检查当前 Codex 和 Claude runtime 实际支持的 model 与 reasoning level，不要硬编码最新 model 名或 paid plan，而应继承可用选择。将所选名称保留在本地。不要提交所选名称或包含该名称的 render 结果。

阅读 docs/frontend-design-stack.md。验证 tracked frontend-design-pack；只报告 Figma 是否可用，不要进行认证；安装或替换 runtime plugin copy 前先询问。获得批准后，单独验证 installed root，并在 fresh task/session 中确认 discovery。

选择最小有效范围:
- 如果已经在 Codex 中，除非我明确要求 Claude Code，否则只配置 Codex。
- 如果已经在 Claude Code 中，除非我明确要求 Codex，否则只配置 Claude Code。
- 如果无法确认支持的 harness，先询问要配置哪个。
- 如果这是应用仓库，应用 project guardrails 并创建 project-local knowledge guidance。
- 不要仅仅因为文档提到某个可选工具就安装它。

完整设置所选范围:
- 使用本仓库文档中的命令 install 或 render shared core
- 将 upstream Superpowers 视为 optional；Codex installer 的 default 保持为 `skip`，只有我明确选择时才使用 `--superpowers-mode manual`
- 如果 shared prompts 或 metadata 改变，重新生成 Claude plugin output
- public default base skill 使用 karpathy-guidelines
- 除非我明确批准，hun-engineering-loop 只作为 Hun local runtime wrapper
- 不要把 chatgpt-collaboration-harness 安装到 Claude Code
- 以 read-only 方式检查 Obsidian, Lumin Repo Lens, dependency lint, strict type checks, cycle detection, complexity limits 等 optional tool inventory，分类为 required, recommended, optional, skipped，然后再询问是否安装
- 不要把 private path, credential, MCP endpoint, auth state, browser profile, machine-specific trust setting 写入 tracked file
- 运行真实验证命令，包括 tests 和 scripts/audit_agent_stack.py
- 进行 post-write review，检查 duplicate helpers, hidden coupling, swallowed errors, fallback drift, unmanaged re-exports, fan-in/fan-out hotspots, weak tests, generated-output drift, private path leakage
- 适当时做小的可审查 commit，并总结修改内容、安装内容、执行命令、验证结果和剩余风险
```

</details>

面向 Codex 和 Claude Code 的流程优先 AI 编程环境引导仓库。

`agent-bootstrap` 为新的 clone 提供精简的 process-first core、role-based subagents、token-efficient 工作习惯、详细设置文档、基于 `karpathy-guidelines` 的 public-safe skill model，以及 optional `superpowers` 路径。

## 可以让代理做什么

| 目标 | 从这里开始 |
| --- | --- |
| 安装全局默认设置 | [Global guardrail setup](docs/global-guardrail-setup.md) |
| 把 guardrail 应用到项目 | [应用提示词](prompts/apply-vibe-coding-guardrails.md) |
| 在已有 guardrail 的项目中开始功能开发 | [开始工作提示词](prompts/start-with-vibe-coding-guardrails.md) |
| 配置 Codex 或 Claude Code | [Codex 指南](docs/README.codex.md) · [Claude Code 指南](docs/README.claude.md) |
| 适配其他 AI coding CLI | [portable runtime 指南](docs/portable-runtime-adapters.md) · [adapter 提示词](prompts/setup-portable-runtime.md) |
| 在不启用全部 skill 的情况下评估 | [skill catalog](skills/README.md) · [benchmark policy](benchmarks/README.md) |
| 仓库更新后重新检查 bootstrap | [update prompt](prompts/update-agent-bootstrap.md) · [repository map](docs/agent-bootstrap-structure.md) |

可选工具需要根据实际情况决定。设置流程会分别询问 skill mode、Basic Memory、Computer
Use/browser access；model 与 reasoning 选择保留在目标 runtime 本地。

## 请求处理流水线

默认路径追求最小完整结果和成本最低的直接证据。只有 ownership 不重叠的独立工作能够真正
并行时，才使用 subagent。

```mermaid
flowchart LR
    U[用户请求] --> S[确定目标与完成条件]
    S --> E[读取当前仓库与 runtime evidence]
    E --> R{执行路径}
    R -->|单一 owner| M[主 agent]
    R -->|独立工作| A[范围明确的 subagents]
    M --> C[最小完整修改]
    A --> C
    C --> V{需要的 proof}
    V -->|窄范围修改| T[focused check]
    V -->|广泛或 release| F[full regression]
    T --> O[结果·证据·限制]
    F --> O
```

## 当前支持范围

只有 Codex 和 Claude Code 是 first-class setup target。

其他 AI coding CLI 可以通过 [portable runtime adapter guide](docs/portable-runtime-adapters.md)
复用 shared core，但在验证 native config 和 fresh-session discovery 之前仍属于 reference target。

OpenCode 和 OpenClaw 是 legacy/reference material，不是 active service target。旧文件可能仍保留在 git 中，供历史审计或迁移参考，但新的 README、setup guide 和默认 audit 不应把它们当作普通安装路径。

## Private Project Skills

不要把 auto-eva 这类 private project skill 提交到这个 public repository。实际项目专用 skill 应放在本地 runtime home，例如 Codex 的 `~/.codex/skills` 和 Claude Code 的 `~/.claude/skills`。这个仓库只保留 templates and public-safe process guidance，不放 private access path、credential、auth state、browser profile、customer data 或 machine-specific trust setting。

## 核心模型

- `karpathy-guidelines` 是 public default base skill，用来强调 assumptions、simplicity、surgical diff 和 verifiable success criteria。
- `superpowers` 是 brainstorming、planning、TDD、debugging、verification、review 的 optional workflow library。精简的 process-first core 不依赖 Superpowers。
- `hun-engineering-loop` 是精简的 Hun-local wrapper：把粗略或抽象指令转换为最小的具体结果，并采用当前证据、高风险审批边界、高效委派和成比例的直接证明；它不属于 public default install set。
- `chatgpt-collaboration-harness` 是 Codex 侧的 ChatGPT Pro collaboration skill，不默认安装到 Claude Code。
- `handoff` 是 explicit-use catalog skill。只有用户明确要求把当前任务状态交给另一个 agent 或 session 时才使用，并通过 [skills/README.md](skills/README.md)、[docs/codex-skills.md](docs/codex-skills.md)、[prompts/setup-codex-skills.md](prompts/setup-codex-skills.md) 查看。
- `isolated-worktree`, `execute-plan`, `review-feedback-triage`, `focused-debugging` 是经过筛选的 Superpowers workflow 的 lean explicit-use adaptation，不会顺带启用整个 upstream chain。
- 在 Codex lean mode 中，所有发现的 upstream Superpowers skill 都保持禁用；保留的能力由 native bounded agent 和四个 explicit-use adaptation 提供。

Memory 是 recall layer，不是 source of truth。当前 user instruction、repo docs、scripts、tests、`AGENTS.md` 和 observed runtime output 优先。

## 快速开始

先选择范围。很多失败来自一次性配置太多东西：另一个 harness、plugin stack、optional tools 和 project rules。

1. Clone 或 pull。

   ```bash
   git clone https://github.com/hun99999/agent-bootstrap.git
   cd agent-bootstrap
   git status --short --branch
   ```

2. 编辑或安装前先阅读共享规则。

   ```bash
   sed -n '1,220p' AGENTS.md
   sed -n '1,220p' docs/agent-setup-playbook.md
   ```

3. 选择当前支持的 harness。

   - Codex: [docs/README.codex.md](docs/README.codex.md)
   - Claude Code: [docs/README.claude.md](docs/README.claude.md)

4. 根据变更使哪些 evidence 失效来选择验证。只有 broad、cross-cutting、high-risk 或
   release-bound 变更才运行下面的 full regression。

   ```bash
   python3 -m unittest discover -s tests -p 'test_*.py'
   python3 scripts/audit_agent_stack.py
   ```

5. 更新已有 clone 时，先 fast-forward pull，再只重新生成受影响的 artifact 并重跑失效的
   check。focused result 显示 wider impact 时才扩大到 full regression。

   ```bash
   git pull --ff-only
   python3 scripts/render_claude_plugin.py --partner-name "<Name>"
   python3 -m unittest discover -s tests -p 'test_*.py'
   python3 scripts/audit_agent_stack.py
   ```

## 目标项目 Claude Code 提示词

在目标项目仓库中打开 Claude Code，然后原样粘贴下面的提示词。它引用公开 URL，不依赖个人本地路径。

<details>
<summary><strong>展开项目 guardrail 提示词</strong></summary>


```text
请把 agent-bootstrap 的 vibe-coding guardrails 应用到这个项目。

参考仓库:
- https://github.com/hun99999/agent-bootstrap

首先在这个项目中运行 git status --short --branch。如果有未提交修改或 untracked files，停止并询问如何处理。未经批准不要 stash、delete、overwrite 或 git add。

检查这个项目:
- AGENTS.md, CLAUDE.md, README.md, existing docs
- package.json, pyproject.toml, Cargo.toml, go.mod, or other tooling signals
- real test, lint, type-check, build commands
- source-of-truth helpers, types, schemas, public APIs, module boundaries, dependency direction, error boundaries, re-export policy, known hotspots

从上面的 URL 阅读参考仓库 docs。需要时在项目外 read-only clone:
- docs/agent-setup-playbook.md
- docs/vibe-coding-guardrails.md
- docs/global-guardrail-setup.md
- docs/local-project-knowledge-template.md
- prompts/apply-vibe-coding-guardrails.md
- prompts/start-with-vibe-coding-guardrails.md

optional tool inventory 尽量只作为 read-only evidence。如果已经 clone 参考仓库:
- python3 <agent-bootstrap-clone>/scripts/inventory_optional_tools.py --repo-root .
- python3 <agent-bootstrap-clone>/scripts/inventory_optional_tools.py --repo-root . --json

如果无法运行脚本，说明限制并继续直接检查。不要自动安装可选工具。Do not install optional tools automatically. 先把 Obsidian、Lumin Repo Lens、dependency lint、strict type checks、cycle detection、complexity limits 分类为 required、recommended、optional、skipped，再请求安装批准。

只应用最小有用 guardrails。如果是 TS/JS-heavy project 且我批准 Lumin Repo Lens，只把它作为 evidence tool：structural claims require evidence，absence claims require scan range，证据不完整时说 "not observed in this scan range"。

仅在 behavior 清晰且 testable，或 repository 明确要求时使用 test-first。根据 invalidated evidence 选择验证：narrow change 使用 focused check；只有相关 source、configuration、dependencies、toolchain、runtime inputs 未改变时才复用已有通过结果；仅对 broad、cross-cutting、high-risk、release-bound、wider-impact 工作运行 full regression。对 prose、generated output、mechanical configuration 使用相称的 structural 或 executable check。不要声称 unrun check 已通过。修改后执行 post-write review，并报告修改文件、执行命令、验证结果、optional tools skipped/recommended 和剩余风险。
```

</details>

## 每个提示词的使用场景

- `prompts/setup-codex-current-harness.md`: 在 Codex 中应用 shared core。
- `prompts/setup-claude-current-harness.md`: 设置 Claude Code plugin 和 shared role prompts。
- `prompts/setup-portable-runtime.md`: 将 shared core 适配到其他已确认的 AI coding CLI。
- `prompts/setup-shared-core.md`: 目标环境不清楚，最好只阅读 shared prompt guidance。
- `prompts/setup-codex-skills.md`: 检查 optional Codex skill catalog，只安装批准的 skill。
- `prompts/apply-vibe-coding-guardrails.md`: 给应用仓库应用 guardrails。
- `prompts/start-with-vibe-coding-guardrails.md`: 在已有 guardrails 的项目中开始日常工作。
- `prompts/update-agent-bootstrap.md`: pull、render、install、audit、document、review 本仓库。

## Guardrail 强制的内容

- Pre-write lens
- Verification gate：仅在 behavior 清晰且 testable，或 repository-required 时使用 test-first；其他情况使用相称的 structural 或 executable check。根据 invalidated evidence 选择验证，并仅对 broad、cross-cutting、high-risk、release-bound、wider-impact 工作运行 full regression。不要声称 unrun check 已通过。
- Coupling control
- Error discipline
- Test discipline
- Privacy discipline
- Skill discipline

## 可选工具和安装策略

Optional tools 应支持 workflow，而不是替代 workflow。Obsidian、Lumin Repo Lens、dependency lint、cycle detection、strict type checks、complexity limits 都可能有用，但它们是真实 tooling change。不要仅仅因为文档提到某个可选工具就安装它。先 inventory，说明 required、recommended、optional、skipped，再获得安装批准。

## 安装指南

- Codex: [docs/README.codex.md](docs/README.codex.md)
- Claude Code: [docs/README.claude.md](docs/README.claude.md)
- Codex 与 Claude Code frontend design pack: [docs/frontend-design-stack.md](docs/frontend-design-stack.md)
- Codex skills: [docs/codex-skills.md](docs/codex-skills.md)
- Claude Code skills: [docs/claude-skills.md](docs/claude-skills.md)
- 其他 AI coding CLI: [docs/portable-runtime-adapters.md](docs/portable-runtime-adapters.md)
- skill 与 prompt evaluation: [benchmarks/README.md](benchmarks/README.md)

## 架构

仓库把 authoring source、generated artifact、runtime-local choice 和 evaluation evidence 分开。

```mermaid
flowchart TB
    CORE["共享 source<br/>AGENTS.md · shared/agent-core.md · agents/*.md"]
    META["role metadata<br/>shared/agent-metadata.json"]
    SKILLS["public-safe skill catalog<br/>skills/"]
    CODEX["Codex adapter<br/>.codex/ · codex-home/"]
    RENDER["Claude renderer<br/>scripts/render_claude_plugin.py"]
    CLAUDE["Claude Code plugin<br/>plugins/process-first-agents/"]
    OTHER["reference adapter<br/>docs/portable-runtime-adapters.md"]
    EVAL["behavior 与 token evaluation<br/>benchmarks/"]
    LOCAL["target-local choice<br/>model · effort · memory · computer access"]

    CORE --> CODEX
    CORE --> RENDER
    META --> CODEX
    META --> RENDER
    RENDER --> CLAUDE
    CORE --> OTHER
    SKILLS --> CODEX
    SKILLS --> CLAUDE
    SKILLS --> EVAL
    LOCAL -. 保留 .-> CODEX
    LOCAL -. 在目标中选择 .-> CLAUDE
    LOCAL -. 在目标中选择 .-> OTHER
```

- `design-stack/` 是 reviewed frontend-design source，`plugins/frontend-design-pack/` 是 generated runtime package。
- `shared/agent-core.md` 是 compact cross-runtime constitution；`AGENTS.md` 追加 repository 与 host behavior。
- 四个 lean Superpowers adaptation 是 explicit-use catalog entry；performance-oriented behavior 在 benchmark 通过前不会成为默认值。
- machine path、credential、model/effort、Basic Memory mapping、Computer Use/browser permission 保留在 target runtime。

ownership、update flow、source-of-truth boundary 与 generated-artifact policy 详见 [docs/agent-bootstrap-structure.md](docs/agent-bootstrap-structure.md)。

## Superpowers 集成

精简的 process-first core 即使没有 Superpowers 也能工作。Superpowers 在 Codex 和 Claude Code 中都是 optional，必须由用户选择。

- Codex installer 的 default 是 `skip`。只有明确选择 manual checkout 时才使用 `--superpowers-mode manual`。
- `skip` 不会改变现有 Superpowers 状态，也不会停用或删除现有 curated 或 manual discovery。
- model 和 reasoning 的选择独立于 Superpowers 选择。选择 `skip` 或 `manual` 不会选择、固定或更改 model 或 reasoning level。
- Codex 可以单独使用 Codex App curated Superpowers plugin；installer 也支持用于 local skill discovery 的 manual ~/.codex/superpowers fallback。
- Claude Superpowers 也是 optional，并且与本仓库 generated `process-first-agents` plugin 相互独立。只有用户明确选择时才安装或更新；`process-first-agents` 不依赖 Superpowers。
- 用户选择 Codex lean mode 后，target-local 条目会禁用所有发现的 upstream skill；`scripts/audit_agent_stack.py` 会检测未覆盖的 plugin path 和新的 upstream skill。

同时启用 Codex App curated Superpowers plugin 和 manual fallback 可能产生重复的 skill 条目。若非有意，请只使用一条 discovery path。

## 维护这个仓库

- Shared behavior: `AGENTS.md`, `agents/*.md`
- Metadata: `shared/agent-metadata.json`
- Codex installer: `.codex/install.py`
- Claude renderer: `scripts/render_claude_plugin.py`
- Frontend design source and router: `design-stack/`
- Frontend design renderer: `scripts/render_frontend_design_plugin.py`; do not edit `plugins/frontend-design-pack/` by hand
- Verification: narrow change 使用 invalidated focused checks。只有 broad、cross-cutting、
  high-risk、release-bound 或 wider-impact 时才运行 full regression
  (`python3 -m unittest discover -s tests -p 'test_*.py'`)；按实际 scope 添加
  `python3 scripts/audit_agent_stack.py` 和 `python3 scripts/validate_frontend_design_stack.py --repo-root .`。

## Pull And Update Workflow

Existing clone update: 下面的示例只在需要 full regression 时使用:

```bash
git status --short --branch
git pull --ff-only
python3 scripts/render_claude_plugin.py --partner-name "<Name>"
python3 -m unittest discover -s tests -p 'test_*.py'
python3 scripts/audit_agent_stack.py
```

如果更新涉及 `design-stack/` 或 `plugins/frontend-design-pack/`，请遵循
[docs/frontend-design-stack.md](docs/frontend-design-stack.md) 与
[prompts/update-agent-bootstrap.md](prompts/update-agent-bootstrap.md) 中的条件更新流程。
pull 后解析并验证 live runtime root。使用 local Codex marketplace 时，它可能就是 tracked
plugin root；cached install 也可能位于其他位置。替换 cached install 前需单独批准，随后
验证解析出的 root，并在 fresh task 或 session 中确认 discovery。

## Agent Stack Audit

检查 Codex、Claude Code、optional Superpowers state、推断出的 Codex lean-mode coverage 和 generated Claude plugin bundle:

```bash
python3 scripts/audit_agent_stack.py
```

Default audit is offline/read-only。OpenCode 不再是 default supported surface。

## Compatibility Notes

旧的 OpenCode/OpenClaw docs 或 prompt 可能为历史与 migration review 保留，但它们不是当前
public setup path。

## 测试

只有变更或 release boundary 需要 full regression 时才使用下面的 full command。narrow
change 应运行相关 test module 或 structural check，并复用输入未变化的 passing evidence。

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
python3 scripts/check_private_paths.py
```

skill 与 prompt behavior 通过 [`benchmarks/README.md`](benchmarks/README.md) 中的 local pinned
benchmark path 评估。deterministic smoke test 不消耗 model token；真实
`with_skill`/`without_skill` 对比只针对已批准的代表性 case corpus 运行。
