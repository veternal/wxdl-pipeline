# 00-context-routing.md — 开工必读分流规则（v1.2.0）

> **文档性质**：本文件是分流规则的**总说明**（为什么分流、怎么分、每阶段读什么、省在哪、踩过什么坑），供人查阅和交接。
> **执行口径**：规则的执行细则以 `SKILL.md` §开工必读 与各 spec 的「输入」段为准；HANDOFF 字段 schema 以 `specs/00-handoff-template.md` 为单一来源；本文件不新增规则、不重复定义 schema。三处若不一致，以 `SKILL.md` 和模板的实际内容为准，并回报修正本文件。
> **适用版本**：wxdl-pipeline v1.2.0 起。v1.2.0 之前的历史产物不受本规则约束，按本文第 8 节降级处理。

---

## 1. 为什么分流

原规则是「每个 worker 开工全量读 7 份报告 + 4 份约定 + 翻三仓代码核对行号」。实测体积：

| 材料 | 体积 | 谁在反复读 |
|---|---|---|
| 7 份报告（01–06 + 历史架构） | ~2400 行 | 每个 worker 一轮全吞 |
| `C:\wxdl\AGENT.MD`（单数大写） | 223 行 | 每个 worker |
| 三仓 `AGENTS.md` | 261 行 | 每个 worker |
| `C:\wxdl\DECISIONS.md` | 1889 行 | 每个 worker |
| **合计** | **~4800 行 / 660 KB** | **每轮、每个 worker** |

结论：慢在主因是**同一批证据被不同阶段重复全读**，不是读得不够细。但证据本身不能砍——所以按「信息类型」分流，而不是按阶段一刀切压缩。

---

## 2. 分流总原则：按信息类型，不按阶段一刀切

| 信息类型 | 判据 | 读法 | 适用阶段 |
|---|---|---|---|
| **证据链类** | 要逐条核对、独立判断真伪 | **全文读** | 第 0/1/2 阶段：访谈、需求验证、需求评审 |
| **结论继承类** | 只要边界、约束、定案 | **HANDOFF 卡** | 第 3/4 阶段：产品分析、架构设计 |
| **行动清单类** | 要照着一条条做 | **行动版全文 + 上游卡** | 第 5/6 阶段：施工计划、实施 |

### 一条铁律（第一版做错、被纠正的地方）

**不是「全部改交接卡」。** 需求分析和需求评审必须用全量报告：

- 评审必须独立看验证报告原文，只看被审者自己写的摘要，等于失去评审意义。
- 访谈要拿到原始需求语境，卡装不下逐条证据。

正确做法是把信息分三类分别对待；卡只用于**结论继承**，且卡的定位始终是「下游索引 + 结论载体」，不是报告的替代品。

---

## 3. 逐阶段速查表：开工到底读什么

| 阶段 | 必读材料 | 明确不读 | 本阶段产出末尾 |
|---|---|---|---|
| **0 访谈** | `AGENT.MD` 全文 + 三仓 `AGENTS.md` + `DECISIONS.md` 一次性检索落卡 + GitNexus + 确认数据库 MCP | — | `00-interview.md`（问题/答案/默认值/假设/理解度自评） |
| **1 需求验证** | `00-requirement.md` + `00-interview.md` + L0 约定卡（导航）+ DECISIONS 命中卡 + **证据链原文全文** + GitNexus 实测 + 库实测 | `DECISIONS.md` 原文（1889 行，第 0 步已检索落卡） | 验证报告全文 + `## HANDOFF` 块 |
| **2 需求评审** | **验证报告全文** + 上游证据链（独立判断）+ L0 约定卡 + DECISIONS 命中卡 + GitNexus 实测 | 被审者的自写摘要（不能替代原文） | 评审报告全文 + `## HANDOFF` 块（GO/NO-GO） |
| **3 产品分析** | L0 约定卡 + DECISIONS 命中卡 + 01/02 的 HANDOFF 卡；不够用时按卡的 `downstream_must_read` 定点回原文 | 验证/评审报告全文（默认不读） | 产品报告 + `## HANDOFF` 块 |
| **4 架构设计** | L0 约定卡 + DECISIONS 命中卡 + 03 的 HANDOFF 卡 + 定点回查架构所需段落 | 837 行架构完整版默认不通读，按导航定点回查 | 架构文档 + 精简执行版，均附 `## HANDOFF` |
| **5 施工计划** | L0 约定卡 + DECISIONS 命中卡 + 04 的 HANDOFF 卡 + **05 行动版全文** + 目标文件 `file:line` 实测 | — | 施工计划全文 + `## HANDOFF` 块（`PLAN_READY`） |
| **6 实施** | L0 约定卡 + DECISIONS 命中卡 + 05/06 行动版全文 + 目标文件 `file:line` 实测 + 开工闸（回滚点） | — | 实施报告全文 + `## HANDOFF` 块（`IMPL_DONE`） |

---

## 4. 三张机制卡

三张卡都是 `specs/` 下的独立文件，单一来源，各 worker spec 只引用、不重复定义。

| 卡 | 文件 | 作用 | 生命周期 | 与原文关系 |
|---|---|---|---|---|
| **L0 常驻约定卡** | `00-conventions.md` | 从 `AGENT.MD` + 三仓 `AGENTS.md` 提炼 16 条硬约定，每条带 `source: file:line` | 换需求或原文更新后重提炼并升版本 | **提炼件**，冲突以原文为准，立即停手回报 |
| **L0 DECISIONS 命中卡** | `00-decisions-hits.md` | 第 0 步用本次需求关键词一次性检索 1889 行 `DECISIONS.md`，落盘命中条目 + 落地状态 + 行号 | 每次需求**覆盖重写**，下游校验 `requirement_fingerprint` | 禁止通读原文；关键词从 `00-requirement.md` 的 `raw_text` 提取，不套固定词表 |
| **L1 HANDOFF 模板** | `00-handoff-template.md` | 统一六份报告末尾的 `## HANDOFF` 块格式 | 每轮随报告产出 | schema 单一来源，各 spec 只引用 |

### DECISIONS 命中卡的处理规则

| 命中情况 | 处理方式 |
|---|---|
| 已有决策 | 直接继承，作 ⚪ 已知项，不当开放问题重复问用户 |
| 与本需求冲突 | 显式列出，作 🔴 阻塞问题抛用户裁决，不静默忽略 |
| 无命中 | 写「无命中」，不编造，也不因此跳过决策日志检查这一步 |
| 指纹对不上 | 下游立即停手回报，不拿旧卡办新事 |

---

## 5. HANDOFF 卡字段 schema

每份报告末尾的 `## HANDOFF` 块必须含以下字段（完整模板见 `00-handoff-template.md`）：

| 字段 | 约束 | 作用 |
|---|---|---|
| `artifact` | 本轮产物文件名 | 定位产物 |
| `stage` | `01-requirement / 02-review / 03-product / 04-architecture / 05-development-plan / 06-implementation` | 标明阶段 |
| `round` | 轮次号，无轮次写 1 | 配合 NO-GO 打回的多轮 |
| `verdict` | 枚举：`GO / NO-GO / READY / DONE / PLAN_READY / IMPL_DONE` | 下游分支判断 + 05/06 拿错探针（`PLAN_READY`=拿错、`IMPL_DONE`=对） |
| `requirement_fingerprint` | `00-requirement.md` raw_text 前 60 字 + sha256 前 8 位 | 防止旧卡办新事，下游校验 |
| `inherited_constraints` | 3–8 条，每条带 `source`；不许写「经验判断」 | 结论继承的载体 |
| `open_questions` | 问题 + `impact_if_wrong` + 是否阻塞下游 | 待用户拍板项 |
| `pitfalls` | **恰好 3 条**，本轮具体坑，带卡死信号/绕行动作/出处 | 继承架构阶段 3 坑时可复用，但 source 标清 |
| `downstream_must_read` | 3–5 条，文件 + 小节名 + 为什么必读 | 卡不够用时回原文的导航，解决「837 行要不要全读」 |
| `derived_from` | 上游 HANDOFF 卡文件名列表 | 结论溯源链 |

---

## 6. 所有阶段都不省的取证核心

分流只省**重复读报告**，不省一手取证。以下三项每个阶段都要做：

| 取证项 | 做法 | 关键坑 |
|---|---|---|
| **GitNexus** | `gitnexus://repo/{name}/context` 当现状与影响面第一手来源；结构/拓扑/调用矩阵看 `history/gitnexus-code-analysis-20261128.md`(v4) + 增量 `-20261129.md`；规模/路由/行数以 `AGENT.MD` §1/§4 的 2026-12-07 口径为准 | 本版索引**不含 FTS**（`capabilities.fts.status=unavailable`，`ftsProfile=full` 是假象）；定位靠 `clusters`/`query`/`cypher`/`impact`；`impact` 只算单仓，跨仓消费者手工评估；stale 就提示用户重跑，技能不自跑不下载 |
| **数据库** | 先查 Orca MCP（`%APPDATA%\orca\mcp-servers\.orca\bot-tools.json`），实测已配 `mysql-dev-copy`（DEV）、`mysql-stage-rds`（STAGE 只读）、`gitnexus`；有 MCP 就用它查真实数据 | 没有 MCP 就退回代码 DDL/migration 并标 `[未验证]`，不编造连接串 |
| **代码行号** | 写改动清单/实施时 `file:line` 必须来自实际读过的 `C:\wxdl\` 目标文件 | 只读本次要改的文件，不全仓扫描；不凭报告转述 |

与库/代码冲突时的仲裁顺序：**库实测 > 代码 > 陈述 > 假设**，并登记。

---

## 7. 省在哪：体积对比

| 阶段 | 原全量读法 | 分流后 | 省掉的部分 |
|---|---|---|---|
| 需求验证 | ~4800 行 | ~875 行 | 重复约定、无关报告、DECISIONS 原文 |
| 需求评审 | ~4800 行 | ~833 行 | 同上（但验证报告全文保留） |
| 产品分析 | ~4800 行 | ~350 行 | 证据链全文，改读卡 |
| 架构设计 | ~4800 行 | ~290 行 | 837 行完整版默认不读 |
| 施工计划 | ~4800 行 | ~200 行 + 目标文件 | 改读行动版全文 + 上游卡 |
| 实施 | ~4800 行 | ~730 行 + 目标文件 | 改读行动版全文 + 上游卡 |

省的是**中间三段的重复读取**，前后证据完整性不动。

---

## 8. 存量旧报告与质量降级

| 场景 | 处理 |
|---|---|
| 存量旧报告没有 HANDOFF 块 | 下游改读该报告的**结论段 + 「给下游的开工必读小节」**，不强制回头补卡 |
| 卡缺失（02 评审检查项） | 记 `medium` |
| `requirement_fingerprint` 不符 | 记 `high`，下游停手 |
| `downstream_must_read` 为空 | 记 `low` |

---

## 9. 反模式（这次真实踩过的坑）

| ❌ 不要 | 原因 |
|---|---|
| 把所有阶段都改成只读交接卡 | 第一版计划的错误。评审只看被审者自写摘要 = 失去评审意义；用户明确纠正 |
| 让架构 837 行完整版默认全读 | 卡的 `downstream_must_read` 就是为解决这个问题，按导航定点回查 |
| 把 `DECISIONS.md` 1889 行每个阶段通读一遍 | 第 0 步一次检索落卡，第 1–6 阶段复用 |
| 把 GitNexus / 库实测 / 目标文件行号核对也一起省掉 | 分流只省重复读报告，一手取证不省 |
| 用 `C:\vueprojects` 等陈旧副本取证 | 只认 `C:\wxdl\` 活跃副本 |
| 把运行时报告推 GitHub | `.gitignore` 已忽略；GitHub 仓库只放技能定义（README/SKILL/01–06 spec/四张卡），产物留本地；旧报告含库地址账号 |

---

## 10. 落地清单

| 文件 | 改动 |
|---|---|
| `SKILL.md` | §开工前必读改分层按需加载；硬性约束补分流条款；v1.2.0 版本记录 |
| `01-requirement.md` / `02-review.md` | **输入段不动**（仍读全文）；报告末尾要求附 `## HANDOFF`；02 增加三条卡质量检查项 |
| `03-product-analysis.md` / `04-architecture-worker.md` | 输入段改为卡优先 + JIT 回原文 |
| `05-development.md` / `06-implementation.md` | 输入段改为行动版全文 + 上游卡 |
| `00-conventions.md` / `00-decisions-hits.md` / `00-handoff-template.md` | 新增三张卡，单一来源 |
| `00-context-routing.md`（本文件） | 新增分流规则总说明 |
| `.gitignore` | 新增，忽略运行时产物 |

副本同步范围：6 个 bot × 3 处目录（`skills/`、`.agents/skills/`、`.claude/skills/`）共 18 份，md5 一致。GitHub 仓库 `wxdl-pipeline-repo`，v1.2.0 commit `6f64a43`，tag `v1.2.0`。改完技能需**完全退出 Orca（含托盘）重进**才刷新缓存。
