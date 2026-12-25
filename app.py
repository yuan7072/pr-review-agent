"""Day 2 UI: parse a fixture diff into files, hunks and added-line numbers."""
from __future__ import annotations

import streamlit as st

import core
import static_checks

st.set_page_config(page_title="Java PR Review Agent", page_icon="🔎", layout="wide")

st.title("Java PR Review Agent")
st.caption("Day 4：diff 解析 + 上下文读取 + BM25 规则检索 + 静态扫描；Day 5 才接 LLM 评审。")

manifest = core.load_manifest()

with st.sidebar:
    st.header("环境")
    env = core.environment()
    for key, value in env.items():
        st.write(f"**{key}**：{value}")
    st.divider()
    st.header("当前阶段")
    st.write("Day 4：静态检查")
    st.write("接下来：Day 5 LLM 评审 → Day 6 合并/去重/排序")

st.info(
    "当前已完成 diff 解析、规则检索、上下文读取和静态规则扫描；还没有调用模型，也不会假装已经完成评审。"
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
st.caption(
    "说明：这是个人练习项目；sample_repo 和 fixtures 都是合成数据，不是公司代码。"
    "当前没有调用任何 LLM。"
)
