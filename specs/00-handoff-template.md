# 00-handoff-template.md — HANDOFF 交接卡统一模板（v1.2.0）

> **单一来源**：六份报告（01 验证 / 02 评审 / 03 产品 / 04 架构 / 05 施工计划 / 06 实施）末尾都必须附一个 `## HANDOFF` 块，格式照抄本模板。各 worker spec 只引用本文件，不重复定义 schema。
> 卡的定位：**下游快速索引 + 结论载体**，不是替代报告。01/02 的下游（评审）仍须读报告全文；03–06 的下游默认只读卡，按需回原文。

## 模板（原样复制到报告末尾）

```markdown
## HANDOFF

- artifact: <本轮产物文件名>
- stage: 01-requirement | 02-review | 03-product | 04-architecture | 05-development-plan | 06-implementation
- round: <轮次号，无轮次写 1>
- verdict: GO | NO-GO | READY | DONE | PLAN_READY | IMPL_DONE
- requirement_fingerprint: <RUN_DIR/00-requirement.md raw_text 前 60 字 + sha256 前 8 位>

### inherited_constraints（3–8 条，每条带出处）
| # | 约束 | source |
|---|---|---|
| 1 | | RUN_DIR/00-requirement.md / RUN_DIR/00-interview.md / RUN_DIR/00-decisions-hits.md:L\<n\> / specs/00-conventions.md:\<id\> / 报告原文 §x / file:line |

### open_questions
| # | 问题 | impact_if_wrong | 是否阻塞下游 |
|---|---|---|---|

### pitfalls（恰好 3 条，写本轮真会卡住的）
| # | 卡死信号 | 绕行动作 | source |
|---|---|---|---|

### downstream_must_read（3–5 条，给下游的回查导航）
| # | 文件 + 小节 | 为什么下游必须读这段 |
|---|---|---|

derived_from: [上游 HANDOFF 卡文件名列表]
```

## 填写规则

1. `requirement_fingerprint` 必须与本轮 `00-requirement.md` 一致；下游会对校验，不一致即停手。
2. `verdict` 只填枚举值；02 评审用 GO/NO-GO，03 产品用 READY 或"未就绪"，04 架构用"已就绪/未就绪"，05 用 PLAN_READY，06 用 IMPL_DONE。
3. `inherited_constraints` 每条必须有 `source`，不许写"经验判断"；本轮新增的约束标 `source: 本报告 §x`。
4. `pitfalls` 恰好 3 条，写本轮具体坑，不套通用模板；架构阶段已有的 3 坑可直接继承，但 source 要标清。
5. `downstream_must_read` 是"卡不够用时回原文哪里找"的导航，3–5 条，带文件名 + 小节名。
6. 存量旧报告没有 HANDOFF 块：下游改读该报告结论段 + "给下游的开工必读小节"，不强制回头补卡。
