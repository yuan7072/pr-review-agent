# Java PR Review Agent

> 输入 Java PR/diff 和仓库上下文，Agent 调用静态检查、读取相关代码与团队规范，生成**带文件和行号证据**的评审意见；人工确认后输出草稿。**不自动合并、不自动修复、不自动发布。**

个人项目，用于 2027 届 Dev AI / Coding Agent / AI 应用 / Java 后端 AI 方向简历。

GitHub 仓库：<https://github.com/yuan7072/pr-review-agent>

## 当前状态

- **Day 0–10 已完成**：代码、25 条单元测试、20 条真实评测、失败案例、README、3 分钟 Demo 流程、简历素材和面试追问清单均已收口。
- **下一步由你完成**：按 [DEMO.md](DEMO.md) 录 3 分钟视频；按 [RESUME.md](RESUME.md) 放简历；按 [INTERVIEW_PREP.md](INTERVIEW_PREP.md) 做 1–2 次模拟面试。项目不再加新功能。

## 项目亮点

- **受控 Agent 工作流**：diff 解析 → 上下文读取 → BM25 规则检索 → 静态检查 → LLM 评审 → 校验/合并/排序 → 人工确认 → 草稿。
- **静态 + LLM 混合**：确定性规则负责可验证问题；LLM 负责语义、边界、并发、异常处理等上下文判断。
- **证据可追溯**：每条意见校验文件路径、新行号、证据和建议；行号不合法/无证据的意见会被丢弃。
- **失败可降级**：超时、网络错误、429/5xx、非法 JSON 自动重试 1 次；401/400/403 不重试；最终失败保留静态结果。
- **人工确认（HITL）**：逐条采纳/忽略、调整级别、编辑建议；只生成 Markdown/JSON 草稿，不写回 GitHub、不改代码。
- **可复现评测**：20 条合成样例（10 bug + 10 clean）+ 单 Prompt 基线；指标、失败案例与限制均落盘。

## 架构

```text
Streamlit UI
  → diff 解析（文件 / hunk / 新旧行号）
  → 上下文读取（当前文件 + 被引用类）
  → BM25 规则检索（CODING_RULES.md）
  → 静态规则扫描（Python 兜底；Maven/Checkstyle 接口预留）
  → LLM 评审（JSON 校验 / 行号校验 / 重试 / 降级）
  → 合并、去重、排序（static + llm → static+llm）
  → 人工确认（采纳/忽略/级别/建议）
  → Markdown / JSON 草稿 + Trace
```

## 当前结果（真实运行）

20 条样例（10 bug + 10 clean）；基线 = 单 Prompt 直接看 diff，工作流 = 完整链路。

| 指标 | 工作流 | 基线 |
|---|---|---|
| bug 命中期望规则 / 关键词 | 10/10（规则） | 10/10（关键词） |
| clean 无意见 | **10/10** | 9/10 |
| 错误数 | 0 | 0 |
| 平均 LLM 耗时 | 约 967 ms | 约 847 ms |

说明：关键词命中是粗评估，不是人工准确率；工作流规则命中由静态检查保证；详见 [eval/results.md](eval/results.md) 与 [eval/failure_cases.md](eval/failure_cases.md)。真实案例：基线在 `clean_09` 上误报 2 条，工作流 0 条；同一样例复跑基线又返回 0 条，说明 LLM 输出有波动。

## 快速开始

```powershell
cd E:\PythonProjects\pr-review-agent
.\.venv\Scripts\python.exe -m streamlit run app.py
```

浏览器打开：<http://localhost:8501>。

环境：

- Python 3.13.13（`.venv`）
- Streamlit 1.69.0
- JDK 11 / JDK 17 可用（`D:\Java\JDK`、`D:\Java17\JDK`）
- Maven 3.9.6：`D:\Maven\apache-maven-3.9.6-bin\apache-maven-3.9.6\bin\mvn.cmd`（未加入 PATH）
- Checkstyle / SpotBugs 尚未接入；当前用 Python 规则扫描兜底
- LLM：DeepSeek / OpenAI 兼容接口；真实 Key 只放 `.env`

**Key 管理：** `.env` 已存在后不要再运行 `Copy-Item .env.example .env`（会覆盖 Key）。改 Key 只运行 `notepad .env`，保存后用 `tools/check_env.py` 检查是否显示 `LLM_API_KEY: set (len=...)`。不要把 Key 发到对话或提交到 Git。

```powershell
.\.venv\Scripts\python.exe tools\check_env.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v
```

当前 25 条单元测试通过，覆盖：diff 解析、BM25/上下文、静态扫描、LLM JSON/行号校验、合并/去重/排序、HITL 草稿、重试/401 不重试/无 Key 不调用。

## 目录

```text
pr-review-agent/
  app.py                    # Streamlit 全流程页面（Day 1–9）
  core.py                   # 环境、diff 解析、BM25、上下文、LLM 调用/重试/校验
  static_checks.py          # Python 规则扫描（Checkstyle/SpotBugs 兜底）
  merge_review.py           # 静态 + LLM 合并/去重/排序
  draft_review.py           # 人工确认后的 Markdown/JSON 草稿
  rules/CODING_RULES.md     # 12 条 Java 评审规则（BM25 语料）
  sample_repo/              # 9 个类的合成 Java 订单示例
  fixtures/                 # 10 bug + 10 clean diff + manifest.json
  eval/                     # 评测脚本、结果、失败案例
  tools/                    # 样例生成、环境检查
  tests/                    # 25 条单元测试
  DEMO.md                   # 3 分钟 Demo 操作流程
  RESUME.md                 # 简历项目表述（事实版）
  INTERVIEW_PREP.md         # 项目追问清单与证据指向
```

## 页面各阶段

- **Day 2**：diff 解析、4 个指标、新增行/Hunk/原始 diff。
- **Day 3**：BM25 规则命中、上下文文件、Trace。
- **Day 4**：静态扫描结果与工具状态。
- **Day 5**：按钮触发 LLM 评审，显示尝试次数/耗时/总览/意见。
- **Day 6**：静态 + LLM 合并、来源（static / llm / static+llm）、排序。
- **Day 7**：人工确认，生成并下载 Markdown/JSON 草稿。
- **Day 8**：重试/降级/护栏 Trace。
- **Day 9**：20 条评测结果与失败案例（只读已保存结果，不自动重跑）。

## 限制与边界

- 不使用真实公司代码/PR/敏感数据；全部为合成样例。
- Checkstyle/SpotBugs 尚未经 Maven 接入；静态扫描只覆盖 R01–R10 的已知模式，不能替代完整静态分析。
- 当前样例均为单文件 diff；多文件、大 PR、跨文件调用链尚未验证。
- LLM 输出有波动；关键词指标粗糙，不能宣称“准确率 100%”。
- 不做自动改代码、自动提交、自动合并、自动发布评论。
- 不提供实时面试代答或与项目无关的 AI 能力。

## 诚实说明

- 项目为个人项目，**AI 辅助开发**；需求、流程、实现取舍、调试、测试和评测由我负责并验证。
- 简历中如实写 Python / Streamlit / LLM / BM25 / 静态分析；不要写成 Java 项目。
- Java 后端能力由 HiMES 实习证明；这个项目用于展示 Dev AI / AI 应用能力。
- 详细 Demo、简历素材和面试追问见 [DEMO.md](DEMO.md)、[RESUME.md](RESUME.md)、[INTERVIEW_PREP.md](INTERVIEW_PREP.md)。
