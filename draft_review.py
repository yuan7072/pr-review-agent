"""Day 7: turn human-confirmed comments into a review draft."""
from __future__ import annotations


def build_draft(item: dict, selected_comments: list[dict], summary: str = "", ignored_count: int = 0) -> dict:
    payload = {
        "status": "draft",
        "fixture": item["id"],
        "title": item["title"],
        "summary": summary,
        "kept_count": len(selected_comments),
        "ignored_count": ignored_count,
        "note": "人工确认后的草稿；未发布、未自动合并、未修改代码。",
        "comments": selected_comments,
    }

    lines = [
        "# Java PR Review 草稿",
        "",
        "> 状态：**DRAFT（草稿）**。人工确认后生成；未发布到 GitHub、未自动合并、未自动修改代码。",
        f"> 样例：`{item['id']}` · {item['title']}",
        f"> 保留意见：{len(selected_comments)} 条 ｜ 忽略：{ignored_count} 条",
        "",
    ]
    if summary:
        lines += ["## 总览", "", summary, ""]
    if not selected_comments:
        lines += ["## 意见", "", "没有保留的意见。", ""]
    else:
        lines += ["## 意见", ""]
        for index, comment in enumerate(selected_comments, start=1):
            lines += [
                f"### {index}. [{comment['severity']}] {comment['file']}:{comment['line']} · {comment.get('category', 'review')}",
                "",
                f"- 规则：{comment.get('rule') or '-'}",
                f"- 来源：{comment.get('source', 'unknown')}",
                f"- 证据：{comment.get('evidence', '')}",
                f"- 建议：{comment.get('suggestion', '')}",
                "",
            ]
    return {"markdown": "\n".join(lines).rstrip() + "\n", "json": payload}
