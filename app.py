"""Day 1 minimal UI: browse review fixtures and view their raw diff."""
from __future__ import annotations

import streamlit as st

import core

st.set_page_config(page_title="Java PR Review Agent", page_icon="🔎", layout="wide")

st.title("Java PR Review Agent")
st.caption("Day 1：先看样例 diff；Day 2 开始解析变更文件和新增行；LLM 评审在 Day 5 接入。")

manifest = core.load_manifest()

with st.sidebar:
    st.header("环境")
    env = core.environment()
    for key, value in env.items():
        st.write(f"**{key}**：{value}")
    st.divider()
    st.header("当前阶段")
    st.write("Day 1：样例浏览")
    st.write("接下来：Day 2 diff 解析 → Day 3 上下文/规则 → Day 4 静态检查 → Day 5 LLM 评审")

st.info(
    "这个页面现在只做两件事：读取 fixtures 里的样例、显示原始 diff。"
    "不会调用模型，也不会假装已经完成评审。"
)

labels = [core.fixture_label(item) for item in manifest]
selected_index = st.selectbox("选择一个评审样例", range(len(labels)), format_func=lambda i: labels[i])
item = manifest[selected_index]
patch = core.load_patch(item["id"])
files = core.changed_files(patch)

left, right = st.columns([2, 1])
with left:
    st.subheader(f"样例：{item['id']}")
    st.write(f"类型：{'带缺陷样例（bug）' if item['kind'] == 'bug' else '干净样例（clean）'}")
    st.write(f"标题：{item['title']}")
    st.write("变更文件：")
    for file in files:
        st.code(file, language="text")
    st.write(f"原始 diff 行数：{len(patch.splitlines())}")
    st.code(patch, language="diff")

with right:
    st.subheader("下一步")
    st.write("Day 2 会把这段 diff 解析成：")
    st.write("- 变更文件列表")
    st.write("- hunk（差异片段）")
    st.write("- 新增行号")
    st.write("然后再进入上下文检索、静态检查和 LLM 评审。")
    st.divider()
    with st.expander("开发阶段：这条样例的预期问题"):
        st.write(item["expected"])
        st.caption("评测时会隐藏；现在只是为了让你理解样例。")

st.divider()
st.caption(
    "说明：这是个人练习项目；sample_repo 和 fixtures 都是合成数据，不是公司代码。"
    "当前没有调用任何 LLM。"
)
