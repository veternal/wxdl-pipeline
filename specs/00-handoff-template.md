# 00-handoff-template.md — HANDOFF 交接卡统一模板（v1.2.0 起，v1.3.8 改指纹口径）

> **单一来源**：六份报告（01 验证 / 02 评审 / 03 产品 / 04 架构 / 05 施工计划 / 06 实施）末尾都必须附一个 `## HANDOFF` 块，格式照抄本模板。各 worker spec 只引用本文件，不重复定义 schema。
> 卡的定位：**下游快速索引 + 结论载体**，不是替代报告。01/02 的下游（评审）仍须读报告全文；03–06 的下游默认只读卡，按需回原文。

## 模板（原样复制到报告末尾）

```markdown
## HANDOFF

- artifact: <RUN_DIR/<文件名>｜多份用 ` + ` 连写（如 `RUN_DIR/04-architecture-design.md + RUN_DIR/04b-architecture-lean-execution.md`）>
  <!-- v1.3.16：这里必须带 RUN_DIR 前缀（或直接写绝对路径），不许只写裸文件名、更不许写 specs/ 前缀。
       理由：下游按本字段定位文件；写成裸名或 specs/xxx 会让下游去定义区找产物，2026-12-09 的 04b 事故就是这么发生的。
       写之前先按 specs/00-run-dir.md §四.1 第 ③ 步 ls 复核，路径粘贴输出原文。 -->

- stage: 01-requirement | 02-review | 03-product | 04-architecture | 05-development-plan | 06-implementation
- round: <轮次号，无轮次写 1>
- verdict: GO | NO-GO | READY | NOT_READY | PLAN_READY | IMPL_DONE
- requirement_digest: <规范化全文 sha256 前 8 位，覆盖 raw_text + 全部追加/勘误/最终基线小节>
- requirement_revision: <rev N，取自 RUN_DIR/00-requirement.md「修订登记」最后一行>
- dispatch_id: <产出本报告的 platform Dispatch ID；非 worker 产出的写 none>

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

1. **`requirement_digest` 是全文摘要，不是 raw_text 前 60 字**（v1.3.8 改，起因 C-01）。计算口径见 `specs/00-run-dir.md` §三：覆盖 `00-requirement.md` **整个文件**（raw_text + 所有 `## 追加/勘误/修订/最终基线` 小节），规范化（去 BOM、统一 `\n`、去行尾空白）后取 sha256 前 8 位。
   - **为什么改**：raw_text 前 60 字在"减少录入次数 → 减数据行"这种改口径下**完全不变**，旧 GO 会一直"有效"。实测一个 Run 的最终基线写在 `00-requirement.md` **第 132 行**，前 60 字根本覆盖不到。
2. **`requirement_revision` 必须与 `RUN_DIR/run.json` 的 `requirement_revision` 相等**。低于它 = 本报告基于旧口径，**下游停手回报**；高于它 = 报告比登记还新，说明漏登记修订，同样停手回报。
3. **`dispatch_id` 填平台 ID，不填 worker 自称**。它是"这份报告确实由那个 dispatch 产出"的唯一锚点；填不出就写 `none`（非 worker 产出，例如主聊里手写的报告），不许编。
4. **`verdict` 只填英文枚举，每种 stage 的取值是唯一确定的**（v1.3.11 修 C-03；此前写成"03 产品用 READY 或未就绪、04 用已就绪/未就绪"，中文值不在枚举里，同句自相矛盾）：

   | stage | 通过时 | 不通过时 | 中文结论写哪 |
   |---|---|---|---|
   | `01-requirement` | `READY`（取证完成、需求成立或已定"需产品先决定什么"） | `NOT_READY`（缺关键取证 / 需求不成立） | 报告正文末句 |
   | `02-review` | `GO` | `NO-GO` | 报告正文末句 |
   | `03-product` | `READY`（产品边界已就绪） | `NOT_READY`（边界未就绪，需先补 X） | 报告正文末句 |
   | `04-architecture` | `READY`（架构方案已就绪，可进开发） | `NOT_READY`（需先补 X） | 报告正文末句 |
   | `05-development-plan` | `PLAN_READY` | `NOT_READY`（机读结论 `can_start_dev=no`） | 报告正文末句 |
   | `06-implementation` | `IMPL_DONE` | `NOT_READY`（门禁未过 / 超授权） | 报告正文末句 |

   **中文结论（"已就绪 / 未就绪 / 可以进开发"）一律写报告正文的末句，不进 `verdict`**。枚举之外的值（含旧版的 `DONE`）一律视为**无效卡**，下游按"卡缺失"处理；`verdict: DONE` 是 v1.3.10 及之前的历史写法，读到就按 `IMPL_DONE` 理解但记 `low`。
5. `inherited_constraints` 每条必须有 `source`，不许写"经验判断"；本轮新增的约束标 `source: 本报告 §x`。
6. `pitfalls` 恰好 3 条，写本轮具体坑，不套通用模板；架构阶段已有的 3 坑可直接继承，但 source 要标清。
7. `downstream_must_read` 是"卡不够用时回原文哪里找"的导航，3–5 条，带文件名 + 小节名。
8. 存量旧报告没有 HANDOFF 块：下游改读该报告结论段 + "给下游的开工必读小节"，不强制回头补卡。

## 兼容：v1.3.8 之前的旧卡

旧卡写的是 `requirement_fingerprint: <raw_text 前 60 字> | sha256:<8位>`，**语义与现在的 `requirement_digest` 不同**（旧=前 60 字，新=全文）。

| 读到什么 | 怎么处理 |
|---|---|
| 卡上有 `requirement_digest` | 按本模板校验，正常流程 |
| 卡上只有 `requirement_fingerprint` | 按**旧口径**理解：能证明"raw_text 没换"，**不能证明"口径没改"**。可继承其结论，但必须在报告里标 `upstream_card: legacy-fingerprint`，并对该结论回原文复核一次 |
| 两个都没有 | 按"卡缺失"处理（02 评审记 `medium`） |

## 配对：按产物读，不按"轮次最大"猜

- 下游读上游产物时，**优先按上游任务实际产出的文件名 / 卡上的 `artifact` 字段定位**。
- 只有在拿不到上游任务产物、也没有卡的情况下，才允许退到 `RUN_DIR/0N-*.md` 按轮次取最新；此时**必须在报告里写明"取了哪个文件、round 是多少、为什么兜底"**，不许静默取一个就开始干活。
- 文件名里的 `round`、卡的 `round`、报告正文写的"基于第 N 轮"三者必须一致；不一致 → 停手回报"轮次对不上，疑似串轮"。
