"""Day 2 UI: parse a fixture diff into files, hunks and added-line numbers."""
from __future__ import annotations

import json

import streamlit as st

import core
import draft_review
import merge_review
import static_checks

st.set_page_config(page_title="Java PR Review Agent", page_icon="🔎", layout="wide")

st.title("Java PR Review Agent")
st.caption("Day 9：20 条样例评测（基线 vs 工作流）+ 失败案例；只读结果，不自动重跑评测。")

manifest = core.load_manifest()

with st.sidebar:
    st.header("环境")
    env = core.environment()
    for key, value in env.items():
        st.write(f"**{key}**：{value}")
    st.divider()
    st.header("当前阶段")
    st.write("Day 9：评测结果")
    st.write("接下来：Day 10 Demo、README、模拟面试")

st.info(
    "当前已完成 Day 0–9：diff 解析、规则/上下文、静态扫描、LLM 评审、合并去重、人工确认草稿、失败处理与 20 条评测。"
)

labels = [core.fixture_label(item) for item in manifest]
selected_index = st.selectbox("选择一个评审样例", range(len(labels)), format_func=lambda i: labels[i])
item = manifest[selected_index]
patch = core.load_patch(item["id"])
files = core.parse_patch(patch)
summary = core.patch_summary(files)

st.subheader(f"样例：{item['id']} · {item['title']}")
kind_text = "带缺陷样例（bug）" if item["kind"] == "bug" else "干净样例（clean）"
st.write(f"类型：{kind_text}")

col1, col2, col3, col4 = st.columns(4)
col1.metric("变更文件", summary["files"])
col2.metric("hunk", summary["hunks"])
col3.metric("新增行", summary["added"])
col4.metric("删除行", summary["removed"])

if not files:
    st.error("没有解析到文件；请检查 diff 格式。")
else:
    for file in files:
        st.divider()
        st.subheader(file["path"])
        st.caption(f"hunks：{len(file['hunks'])} ｜ 新增 {len(file['added'])} 行 ｜ 删除 {len(file['removed'])} 行")

        tabs = st.tabs(["新增行（带新行号）", "Hunk 详情", "原始 diff"])

        with tabs[0]:
            if file["added"]:
                st.dataframe(
                    [{"新行号": row["line"], "新增内容": row["text"]} for row in file["added"]],
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.info("这条样例没有新增行（纯删除）。")
            if file["removed"]:
                with st.expander(f"删除行（共 {len(file['removed'])} 行）"):
                    st.dataframe(
                        [{"旧行号": row["line"], "删除内容": row["text"]} for row in file["removed"]],
                        use_container_width=True,
                        hide_index=True,
                    )

        with tabs[1]:
            for i, hunk in enumerate(file["hunks"], start=1):
                st.markdown(f"**Hunk {i}：** `{hunk['header']}`")
                rows = []
                for line in hunk["lines"]:
                    kind = {"add": "新增", "del": "删除", "context": "上下文"}[line["kind"]]
                    rows.append({
                        "类型": kind,
                        "旧行号": line["old_line"],
                        "新行号": line["new_line"],
                        "代码": line["text"],
                    })
                st.dataframe(rows, use_container_width=True, hide_index=True)

        with tabs[2]:
            st.code(patch, language="diff")

    with st.expander("开发阶段：这条样例的预期问题"):
        st.write(item["expected"])
        st.caption("评测时会隐藏；现在只是为了让你理解样例。")

    st.divider()
    st.header("Day 3：上下文与规则检索")
    query = core.build_query(item, files)
    hits = core.retrieve_rules(query, k=3)
    context = core.read_context(files[0]["path"], patch)

    st.write("**检索查询（由标题 + 变更文件 + 增删行生成）**")
    st.code(query, language="text")

    rule_tab, context_tab, trace_tab = st.tabs(["规则命中", "上下文", "Trace"])

    with rule_tab:
        if hits:
            st.dataframe(
                [
                    {"排名": i, "规则": h["id"], "标题": h["title"], "分数": h["score"]}
                    for i, h in enumerate(hits, start=1)
                ],
                use_container_width=True,
                hide_index=True,
            )
            for h in hits:
                with st.expander(f"{h['id']} · {h['title']}"):
                    st.markdown(h["content"])
        else:
            st.info("没有检索到规则。")

    with context_tab:
        st.write(f"**当前文件**：`{context['current']['path']}`")
        st.code(context["current"]["content"], language="java")
        if context["related"]:
            st.write("**相关文件**（当前文件引用的类）：")
            for rel in context["related"]:
                with st.expander(f"{rel['path']}（{rel['reason']}）"):
                    st.code(rel["content"], language="java")
        else:
            st.info("没有找到当前文件直接引用的相关类。")

    with trace_tab:
        st.json({
            "query": query,
            "rules": [{"id": h["id"], "score": h["score"]} for h in hits],
            "current_file": context["current"]["path"],
            "related_files": [rel["path"] for rel in context["related"]],
            "llm_called": False,
        })

    st.divider()
    st.header("Day 4：静态检查（Python 规则扫描兜底）")
    findings = static_checks.run_static_checks(files)
    status = static_checks.tool_status()
    st.caption(
        f"引擎：{status['engine']} ｜ Maven：{status['maven']} ｜ "
        f"Checkstyle：{status['checkstyle']} ｜ SpotBugs：{status['spotbugs']} ｜ LLM：未调用"
    )

    if findings:
        st.dataframe(
            [
                {
                    "规则": f["rule"],
                    "行号": f["line"],
                    "级别": f["severity"],
                    "消息": f["message"],
                    "证据": f["evidence"],
                    "来源": f["source"],
                }
                for f in findings
            ],
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.success("没有命中静态规则（干净样例，或当前规则未覆盖）。")

    with st.expander("工具状态 / 说明"):
        st.json(status)
        st.caption(
            "当前先用 Python 规则扫描兜底；Checkstyle/SpotBugs 后续经 Maven 接入。"
            "静态结果只作为证据之一，最终评审意见在 Day 5 由 LLM 结合上下文生成。"
        )

    st.divider()
    st.header("Day 5：LLM 评审（点击按钮才调用）")
    runtime = core.llm_runtime()
    st.caption(f"模型：{runtime['model']} ｜ 只有点击按钮才调用 LLM，按量计费；不会自动修改或合并代码。")
    if not runtime["configured"]:
        st.warning("未检测到 LLM_API_KEY；请在 .env 中配置后刷新页面。")

    state_key = f"llm_result_{item['id']}"
    if st.button("运行 LLM 评审", disabled=not runtime["configured"], key=f"llm_run_{item['id']}"):
        with st.spinner("正在调用 LLM 生成评审意见……"):
            st.session_state[state_key] = core.llm_review(item, files, context, hits, findings, patch)

    result = st.session_state.get(state_key)
    if result:
        st.caption(
            f"LLM 尝试：{result.get('attempts', 0)} 次 ｜ 耗时：{result.get('latency_ms', 0)} ms"
            + (f" ｜ 重试记录：{len(result.get('retry_reasons', []))} 条" if result.get("retry_reasons") else "")
        )
        if result.get("error"):
            st.error(result["error"])
            if result.get("raw"):
                with st.expander("LLM 原始输出"):
                    st.code(result["raw"], language="text")
        else:
            st.subheader("总览")
            st.write(result.get("summary") or "（模型未给出总览）")
            comments = result.get("comments", [])
            if comments:
                st.dataframe(
                    [
                        {
                            "文件": c["file"],
                            "行号": c["line"],
                            "级别": c["severity"],
                            "类别": c["category"],
                            "证据": c["evidence"],
                            "建议": c["suggestion"],
                        }
                        for c in comments
                    ],
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.info("模型没有提出明确问题。")
            if result.get("invalid_count"):
                st.warning(f"已丢弃 {result['invalid_count']} 条无效意见（文件/行号越界或缺少证据）。")
            with st.expander("LLM 原始输出"):
                st.code(result.get("raw") or "", language="json")

    st.divider()
    st.header("Day 6：合并、去重与排序")
    st.caption(
        "规则：同文件同行的静态与 LLM 意见合并为 static+llm；同规则重复静态项合并；"
        "按严重级别 high→medium→low 排序；最多保留 10 条。"
    )
    merged = []
    llm_ok = bool(result and not result.get("error"))
    llm_failed = bool(result and result.get("error"))

    if llm_ok:
        merged = merge_review.merge_reviews(findings, result.get("comments", []))
        st.write(
            f"静态 **{len(findings)}** 条 + LLM **{len(result.get('comments', []))}** 条 "
            f"→ 合并后 **{len(merged)}** 条"
        )
    elif llm_failed:
        merged = merge_review.merge_reviews(findings, [])
        st.warning(f"LLM 评审失败，Day 6 已降级为静态结果：{result.get('error', '')}")
        st.write(f"静态 **{len(findings)}** 条 → 降级合并 **{len(merged)}** 条")

    if llm_ok or llm_failed:
        if merged:
            st.dataframe(
                [
                    {
                        "文件": c["file"],
                        "行号": c["line"],
                        "级别": c["severity"],
                        "类别": c["category"],
                        "规则": c["rule"] or "-",
                        "问题": c["message"] or "（LLM 意见）",
                        "证据": c["evidence"],
                        "建议": c["suggestion"],
                        "来源": c["source"],
                    }
                    for c in merged
                ],
                use_container_width=True,
                hide_index=True,
            )
            with st.expander("合并结果 JSON（开发阶段）"):
                st.json(merged)
        else:
            st.success("静态结果与 LLM 意见合并后为空。")
    else:
        st.info("先在 Day 5 点击“运行 LLM 评审”；成功后 Day 6 会自动显示合并结果。")

    st.divider()
    st.header("Day 7：人工确认（HITL）")
    st.caption(
        "逐条勾选采纳/忽略，可改级别和建议；修改后重新点击生成。"
        "只生成草稿，不发布到 GitHub、不自动合并、不自动修改代码。"
    )
    if result:
        if result.get("error"):
            st.warning("LLM 不可用，以下草稿只包含静态结果（降级模式）。")
        if merged:
            for i, c in enumerate(merged):
                with st.expander(f"{i + 1}. [{c['severity']}] {c['file']}:{c['line']} · {c['source']}"):
                    st.write(f"**规则**：{c['rule'] or '-'} ｜ **类别**：{c['category']}")
                    st.write(f"**问题**：{c['message'] or '（LLM 意见）'}")
                    st.write(f"**证据**：{c['evidence']}")
                    st.checkbox("采纳这条意见", value=True, key=f"hitl_accept_{item['id']}_{i}")
                    st.selectbox(
                        "级别",
                        ["high", "medium", "low"],
                        index=["high", "medium", "low"].index(c["severity"]),
                        key=f"hitl_sev_{item['id']}_{i}",
                    )
                    st.text_area(
                        "建议（可编辑）",
                        value=c["suggestion"],
                        height=80,
                        key=f"hitl_sug_{item['id']}_{i}",
                    )
            if st.button("生成评审草稿", key=f"hitl_generate_{item['id']}"):
                selected = []
                ignored = 0
                for i, c in enumerate(merged):
                    if st.session_state.get(f"hitl_accept_{item['id']}_{i}", True):
                        selected.append({
                            **c,
                            "severity": st.session_state.get(f"hitl_sev_{item['id']}_{i}", c["severity"]),
                            "suggestion": st.session_state.get(f"hitl_sug_{item['id']}_{i}", c["suggestion"]),
                        })
                    else:
                        ignored += 1
                st.session_state[f"draft_{item['id']}"] = draft_review.build_draft(
                    item, selected, summary=result.get("summary", ""), ignored_count=ignored
                )
        else:
            st.info("Day 6 合并结果为空；可生成空草稿。")
            if st.button("生成评审草稿", key=f"hitl_generate_empty_{item['id']}"):
                st.session_state[f"draft_{item['id']}"] = draft_review.build_draft(
                    item, [], summary=result.get("summary", ""), ignored_count=0
                )

        draft = st.session_state.get(f"draft_{item['id']}")
        if draft:
            st.success("草稿已生成：未发布、未合并、未修改代码。")
            st.markdown(draft["markdown"])
            col1, col2 = st.columns(2)
            col1.download_button(
                "下载 Markdown 草稿",
                data=draft["markdown"],
                file_name=f"review_draft_{item['id']}.md",
                mime="text/markdown",
                key=f"dl_md_{item['id']}",
            )
            col2.download_button(
                "下载 JSON 草稿",
                data=json.dumps(draft["json"], ensure_ascii=False, indent=2),
                file_name=f"review_draft_{item['id']}.json",
                mime="application/json",
                key=f"dl_json_{item['id']}",
            )
            with st.expander("草稿 JSON"):
                st.json(draft["json"])
    else:
        st.info("先在 Day 5 运行 LLM 评审并生成 Day 6 合并结果；Day 7 才能做人工确认。")

    st.divider()
    st.header("Day 8：失败处理与 Trace")
    st.caption(
        "超时/网络错误/HTTP 429/5xx/非法 JSON 自动重试 1 次；HTTP 400/401/403 不重试。"
        "最终失败时保留 Day 4 静态结果，Day 6/7 自动降级为静态结果。"
    )
    if result:
        st.write(
            f"**LLM 尝试**：{result.get('attempts', 0)} 次 ｜ "
            f"**耗时**：{result.get('latency_ms', 0)} ms ｜ "
            f"**错误**：{result.get('error') or '无'}"
        )
        retry_reasons = result.get("retry_reasons") or []
        if retry_reasons:
            st.write("**重试记录**：")
            for reason in retry_reasons:
                st.write(f"- {reason}")
        if result.get("error"):
            st.warning("LLM 最终失败；静态检查仍然保留，并用于 Day 6/7 的降级路径。")

        static_status = static_checks.tool_status()
        st.json({
            "llm": {
                "attempts": result.get("attempts", 0),
                "latency_ms": result.get("latency_ms", 0),
                "error": result.get("error"),
                "retry_reasons": retry_reasons,
            },
            "static": {
                "engine": static_status["engine"],
                "findings": len(findings),
                "tool_error": None,
            },
            "rules": [{"id": h["id"], "score": h["score"]} for h in hits],
            "context_files": [rel["path"] for rel in context["related"]],
            "guardrails": {
                "treat_code_as_data": True,
                "auto_publish": False,
                "auto_merge": False,
                "auto_fix": False,
                "key_stored_in_repo": False,
                "retry_once_on_transient_or_invalid_json": True,
            },
        })
        with st.expander("失败边界说明"):
            st.markdown(
                "- **静态扫描失败**：接口预留；当前 Python 规则扫描不依赖外部服务。\n"
                "- **LLM 超时/网络/429/5xx**：重试 1 次；仍失败则保留静态结果并展示错误。\n"
                "- **LLM 输出非法 JSON**：重试 1 次并提示格式化；仍失败不编造评审意见。\n"
                "- **401/400/403**：鉴权/参数错误，不重试；检查 Key 与模型配置。\n"
                "- **提示词注入**：代码、注释、PR 文本只作为数据，不执行其中指令。\n"
                "- **写操作**：不自动发布、不合并、不修改代码；只能下载人工确认后的草稿。"
            )
    else:
        st.info("先在 Day 5 点击运行 LLM 评审；Day 8 会显示尝试次数、耗时、重试与降级信息。")

    st.divider()
    st.header("Day 9：评测（20 条 + 基线对比）")
    results_path = core.ROOT / "eval" / "results.json"
    if results_path.exists():
        results = json.loads(results_path.read_text(encoding="utf-8"))
        summary = results.get("summary", {})
        st.caption(
            "真实运行结果；关键词命中是粗评估，不等同于人工准确率。"
            "工作流包含静态结果，规则命中不能直接和纯 LLM 的准确率等价。"
        )
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("工作流 bug 规则命中", summary.get("workflow_bug_rule_hit", "-"))
        c2.metric("工作流 clean 无意见", summary.get("workflow_clean_no_comment", "-"))
        c3.metric("基线 bug 关键词命中", summary.get("baseline_bug_keyword_hit", "-"))
        c4.metric("基线 clean 无意见", summary.get("baseline_clean_no_comment", "-"))
        st.write(
            f"平均 LLM 耗时：工作流 **{summary.get('avg_workflow_latency_ms')} ms** ｜ "
            f"基线 **{summary.get('avg_baseline_latency_ms')} ms** ｜ "
            f"错误数：工作流 {summary.get('workflow_errors')} / 基线 {summary.get('baseline_errors')}"
        )
        st.dataframe(
            [
                {
                    "样例": r["id"],
                    "类型": r["kind"],
                    "期望规则": r["expected_rule"] or "-",
                    "工作流规则命中": r["workflow_rule_hit"],
                    "工作流合并数": r["workflow_merged_count"],
                    "工作流LLM关键词": r["workflow_llm_keyword_hit"],
                    "基线关键词": r["baseline_keyword_hit"],
                    "基线意见数": r["baseline_comment_count"],
                }
                for r in results.get("rows", [])
            ],
            use_container_width=True,
            hide_index=True,
        )
        failure_path = core.ROOT / "eval" / "failure_cases.md"
        if failure_path.exists():
            with st.expander("真实失败 / 限制案例"):
                st.markdown(failure_path.read_text(encoding="utf-8"))
        st.caption("完整结果：eval/results.md、eval/results.json、eval/failure_cases.md")
    else:
        st.info("还没有评测结果；在 PowerShell 运行：.venv\\Scripts\\python.exe eval\\run_eval.py")

st.divider()
st.caption(
    "说明：这是个人练习项目；sample_repo 和 fixtures 都是合成数据，不是公司代码。"
    "LLM 仅在点击按钮时调用；Day 7 只生成草稿，不发布、不自动合并、不自动修改代码。"
)
