# Java PR Review Agent

> 输入 Java PR/diff 和仓库上下文，Agent 调用静态检查、读取相关代码与规范，生成带文件和行号证据的评审意见，人工确认后输出草稿；不自动合并、不自动修复。  
> 个人项目，用于 2027 届 Dev AI / Coding Agent / AI 应用 / Java 后端 AI 方向简历。

## 当前状态

- 阶段：**Day 6 已完成**：静态 + LLM 意见合并、同文件同行合并为 `static+llm`、重复静态项合并、按严重级别排序、最多 10 条；真实 LLM 调用已验证成功（bug_01 合并后 1 条，来源 static+llm）。
- 下一步：**Day 7**，人工确认（HITL）：用户选择/编辑/忽略意见，只输出草稿，不自动发布或合并。

## 环境

- Python 3.13.13（已创建 `.venv`）
- Streamlit 1.69.0（已安装到 `.venv`）
- git 2.28
- JDK 11（`D:\Java\JDK`）和 JDK 17（`D:\Java17\JDK`）都可用
- Maven 3.9.6：`D:\Maven\apache-maven-3.9.6-bin\apache-maven-3.9.6\bin\mvn.cmd`（未加入 PATH，工具用绝对路径）
- Checkstyle / SpotBugs：当前未安装；Day 4 先用 Python 规则扫描兜底，接口保留，后续可经 Maven 接入。
- LLM Key：`.env.example` 已准备，真实 Key 只放 `.env`，不要提交。
  - **重要**：`.env` 已存在后，不要再执行 `Copy-Item .env.example .env`，否则会把 Key 覆盖成空模板。
  - 改 Key 只执行 `notepad .env`；保存后用 `tools/check_env.py` 检查是否显示 `LLM_API_KEY: set (len=...)`。
  - 当前 `.env` 的 DeepSeek Key 曾返回 401（无效）；需要换有效 Key。

## 目录

```text
pr-review-agent/
  .venv/                    # 本地虚拟环境（不提交）
  app.py                    # Day 6：解析 + 规则/上下文 + 静态 + LLM + 合并展示
  core.py                   # Day 5：环境、diff 解析、BM25、上下文、LLM 调用与校验
  static_checks.py          # Day 4：Python 规则扫描（Checkstyle/SpotBugs 兜底）
  merge_review.py           # Day 6：静态 + LLM 合并/去重/排序
  tests/
    test_diff_parser.py     # diff 解析单测
    test_retrieval.py       # BM25 规则命中 + 上下文单测
    test_static_checks.py   # 静态扫描命中/误报单测
    test_llm_review.py      # LLM JSON 校验 / 行号过滤 / prompt 约束单测
    test_merge_review.py    # 合并/去重/排序/数量上限单测
  rules/
    CODING_RULES.md         # 团队规范（后续 BM25 检索语料）
  sample_repo/              # 干净的 Java 示例仓库（9 个类）
  fixtures/                 # 10 个 bug + 5 个 clean 的 unified diff
    manifest.json           # 样例清单：id/类型/期望问题
  eval/                     # Day 9 放评测集和结果
  tools/
    build_fixtures.py       # 重新生成样例仓库和补丁
    check_env.py            # 环境自检
  .env.example
  .gitignore
  requirements.txt
  README.md
```

## 快速开始

打开 PowerShell，进入项目后启动页面：

```powershell
cd E:\PythonProjects\pr-review-agent
.\.venv\Scripts\python.exe -m streamlit run app.py
```

浏览器打开：<http://localhost:8501>

页面里会看到：

- 左侧环境信息（Python、Java、Maven、LLM Key 是否配置）；
- 15 个样例的下拉框；
- 4 个指标：变更文件 / hunk / 新增行 / 删除行；
- 每个文件的 3 个 tab：新增行（带新行号）、Hunk 详情、原始 diff；
- Day 3：检索查询、规则命中、上下文文件、Trace；
- Day 4：静态检查结果（规则、行号、级别、消息、证据、来源）与工具状态；
- Day 5：按钮触发 LLM 评审，展示总览、意见表、校验丢弃数与原始输出；
- Day 6：静态 + LLM 合并结果、来源（static / llm / static+llm）、排序与合并 JSON；
- 预期问题（开发阶段可展开）。

也可以单独跑环境自检和解析单测：

```powershell
.\.venv\Scripts\python.exe tools\check_env.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v
```

## 样例数据

- `sample_repo/`：干净的 Java 订单示例（非工业、非公司真实代码）。
- `fixtures/bug_*.patch`：10 个注入缺陷的 diff（空指针、异常吞掉、资源泄漏、SQL 注入、硬编码密钥、日志 PII、N+1、边界、线程不安全日期格式、状态比较 NPE）。
- `fixtures/clean_*.patch`：5 个无明确缺陷的安全改动，用来测误报。
- `fixtures/manifest.json`：样例清单与期望问题。

## 边界

- 不做自动改代码、自动提交、自动合并。
- 不做自动发布评论（GitHub App/Webhook 为后期可选）。
- 不做多 Agent、微服务、Kafka、向量数据库、全语言支持。
- 不使用真实公司代码/PR/敏感数据；全部为合成样例。
- 简历中如实写 Python/Streamlit/LLM/静态分析；Java 后端能力由 HiMES 实习证明。

## 参考文档

- 步骤书：`..\..\DSH\mingyun\CodeReviewAgent_步骤书.md`（工作区外的项目指导文件）
- 交接信息：`..\..\DSH\mingyun\CodeReviewAgent_交接信息.md`
