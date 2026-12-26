# Day 9 评测结果

> 基线：单 Prompt 直接看 diff（无上下文、无规则、无静态检查、无 JSON 重试）。
> 工作流：diff 解析 + 上下文 + BM25 规则 + 静态检查 + LLM（重试/校验）+ 合并。
> 注意：关键词命中是粗评估，不等同于人工准确率；数字来自本次真实运行，不能复用。

## 汇总

| 指标 | 结果 |
|---|---|
| 样例数 | 20（10 bug + 10 clean） |
| 工作流 bug 命中期望规则 | 10/10 |
| 工作流 clean 无意见 | 10/10 |
| 工作流 LLM 意见关键词命中 | 10/10 |
| 基线 bug 关键词命中 | 10/10 |
| 基线 clean 无意见 | 9/10 |
| 工作流错误数 | 0 |
| 基线错误数 | 0 |
| 平均 LLM 耗时（工作流） | 966.7 ms |
| 平均耗时（基线） | 847.2 ms |

## 逐条结果

| id | 类型 | 期望规则 | 工作流规则命中 | 工作流合并数 | 工作流LLM关键词 | 基线关键词 | 基线意见数 | 工作流错误 | 基线错误 |
|---|---|---|---|---|---|---|---|---|---|
| bug_01_null_cancel | bug | R01 | True | 1 | True | True | 1 | - | - |
| bug_02_n_plus_one | bug | R07 | True | 1 | True | True | 1 | - | - |
| bug_03_swallow_exception | bug | R02 | True | 1 | True | True | 1 | - | - |
| bug_04_hardcoded_key | bug | R05 | True | 1 | True | True | 1 | - | - |
| bug_05_resource_leak | bug | R03 | True | 1 | True | True | 1 | - | - |
| bug_06_log_pii | bug | R06 | True | 1 | True | True | 1 | - | - |
| bug_07_sql_injection | bug | R04 | True | 1 | True | True | 1 | - | - |
| bug_08_boundary | bug | R08 | True | 1 | True | True | 1 | - | - |
| bug_09_thread_unsafe_formatter | bug | R09 | True | 1 | True | True | 2 | - | - |
| bug_10_null_status | bug | R10 | True | 1 | True | True | 1 | - | - |
| clean_01_require_non_null | clean | - | None | 0 | None | None | 0 | - | - |
| clean_02_use_signum | clean | - | None | 0 | None | None | 0 | - | - |
| clean_03_refund_guard | clean | - | None | 0 | None | None | 0 | - | - |
| clean_04_nio_reader | clean | - | None | 0 | None | None | 0 | - | - |
| clean_05_iso_formatter | clean | - | None | 0 | None | None | 0 | - | - |
| clean_06_require_order_id | clean | - | None | 0 | None | None | 0 | - | - |
| clean_07_sql_constant | clean | - | None | 0 | None | None | 0 | - | - |
| clean_08_notify_null_guard | clean | - | None | 0 | None | None | 0 | - | - |
| clean_09_order_require_fields | clean | - | None | 0 | None | None | 2 | - | - |
| clean_10_date_null_guard | clean | - | None | 0 | None | None | 0 | - | - |

## 说明

- 工作流规则命中由静态检查保证；LLM 关键词命中用于观察 LLM 是否也识别出问题。
- 基线没有静态检查/规则/上下文，结果用于对比，不应把关键词命中当成精确准确率。
- 所有指标来自本次真实运行；请结合人工复核和失败案例阅读。
