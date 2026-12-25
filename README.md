# Java PR Review Agent

> 输入 Java PR/diff 和仓库上下文，Agent 调用静态检查、读取相关代码与规范，生成带文件和行号证据的评审意见，人工确认后输出草稿；不自动合并、不自动修复。  
> 个人项目，用于 2027 届 Dev AI / Coding Agent / AI 应用 / Java 后端 AI 方向简历。

## 当前状态

- 阶段：**Day 0 已完成**（环境、目录、样例 Java 仓库、15 条 diff 样例、规范文档）。
- 下一步：**Day 1**，搭最小 Streamlit 页面并接通 LLM / 无 Key 降级。

## 环境

- Python 3.13.13（已创建 `.venv`）
- Streamlit 1.69.0（已安装到 `.venv`）
- git 2.28
- JDK 11（`javac` 可用）
- Maven / Checkstyle / SpotBugs：当前未安装；Day 4 先用 Python 规则扫描兜底，接口保留。
- LLM Key：当前未配置；`.env.example` 已准备，真实 Key 只放 `.env`，不要提交。

## 目录

```text
pr-review-agent/
  .venv/                    # 本地虚拟环境（不提交）
  app.py                    # Day 1 开始写
  core.py                   # Day 1 开始写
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

```powershell
cd E:\PythonProjects\pr-review-agent
.\.venv\Scripts\python.exe tools\check_env.py
```

当前还没有可启动的页面；Day 1 会创建 `app.py` 和 `core.py`。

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
