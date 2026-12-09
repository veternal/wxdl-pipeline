# 00-context-routing.md — 开工必读分流规则（v1.2.0 起，v1.3.0 增补第 7 节）

> **文档性质**：本文件是分流规则的**总说明**（为什么分流、怎么分、每阶段读什么、省在哪、踩过什么坑），供人查阅和交接。
> **执行口径**：规则的执行细则以 `SKILL.md` §开工必读 与各 spec 的「输入」段为准；HANDOFF 字段 schema 以 `specs/00-handoff-template.md` 为单一来源；本文件不新增规则、不重复定义 schema。三处若不一致，以 `SKILL.md` 和模板的实际内容为准，并回报修正本文件。
> **适用版本**：wxdl-pipeline v1.2.0 起；第 7 节「产物落盘」自 v1.3.0 起生效。v1.2.0 之前的历史产物不受分流规则约束，按第 9 节降级处理。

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
| **证据链类** | 要逐条核对、独立判断真伪 | **全文读**（`AGENT.MD` + 三仓 `AGENTS.md` + 各阶段报告原文；**`DECISIONS.md` 例外，见下条**） | 第 0/1/2 阶段：访谈、需求验证、需求评审 |
| **结论继承类** | 只要边界、约束、定案 | **HANDOFF 卡** | 第 3/4 阶段：产品分析、架构设计 |
| **行动清单类** | 要照着一条条做 | **行动版全文 + 上游卡** | 第 5/6 阶段：施工计划、实施 |

### `DECISIONS.md` 的唯一例外（B-03，v1.3.11 统一口径）

`C:\wxdl\DECISIONS.md` 是 1889 行的历史决策流水，**不适用"证据链类全文读"**，走"检索一次、落卡复用"：

| 动作 | 谁做 | 什么时候 |
|---|---|---|
| 用本次需求关键词**全文检索一次**，落 `RUN_DIR/00-decisions-hits.md` | 主聊（第 0 步，不派 worker） | 每个 Run 一次；`requirement_revision` +1 后重做一次 |
| 读命中卡 | 第 1–6 阶段全部 | 默认且唯一读法 |
| 卡上命中的条目，**回原文读那几行** | 第 1–6 阶段 | 卡是提炼件，冲突以原文为准；只读卡上带行号的那几条 |
| 重新全文检索 / 通读 1889 行 | **禁止** | 卡漏项 → 回报主聊要求补检索，不自己重跑 |

> v1.3.10 及之前这里写的是"第 1 阶段明确不读 `DECISIONS.md` 原文"，与 `01-requirement.md` 开工前必读第 1 条"用关键词全文检索"直接矛盾（评审 B-03）。现在的口径是**一次检索归主聊、卡上条目可定点回读、不许重跑全文**，三处（本文件、`SKILL.md` §L0、`01-requirement.md`）措辞一致。

### 一条铁律（第一版做错、被纠正的地方）

**不是「全部改交接卡」。** 需求分析和需求评审必须用全量报告：

- 评审必须独立看验证报告原文，只看被审者自己写的摘要，等于失去评审意义。
- 访谈要拿到原始需求语境，卡装不下逐条证据。

正确做法是把信息分三类分别对待；卡只用于**结论继承**，且卡的定位始终是「下游索引 + 结论载体」，不是报告的替代品。

---

## 3. 逐阶段速查表：开工到底读什么

> 下表 `00-*` / `0N-*` 的**产物**路径都相对 `RUN_DIR`（`C:\wxdl\.pipeline\<run-dir-name>\`）；写成 `specs/0N-*.md` 的是**定义**（worker 说明书），留在技能目录。两者别混，见第 7 节。

| 阶段 | 必读材料 | 明确不读 | 本阶段产出末尾 |
|---|---|---|---|
| **0 访谈** | `AGENT.MD` 全文 + 三仓 `AGENTS.md` + `DECISIONS.md` 一次性检索落卡 + GitNexus + 确认数据库 MCP | — | `00-interview.md`（问题/答案/默认值/假设/理解度自评） |
| **1 需求验证** | `00-requirement.md` + `00-interview.md` + L0 约定卡（导航）+ DECISIONS 命中卡 + **证据链原文全文**（`AGENT.MD` / 三仓 `AGENTS.md` / 上游报告）+ GitNexus 实测 + 库实测 | `DECISIONS.md` 的**重新全文检索**（1889 行，第 0 步已检索落卡；卡上带行号的条目可定点回读那几行） | 验证报告全文 + `## HANDOFF` 块 |
| **2 需求评审** | **验证报告全文** + 上游证据链（独立判断）+ L0 约定卡 + DECISIONS 命中卡 + GitNexus 实测 | 被审者的自写摘要（不能替代原文） | 评审报告全文 + `## HANDOFF` 块（GO/NO-GO） |
| **3 产品分析** | L0 约定卡 + DECISIONS 命中卡 + 01/02 的 HANDOFF 卡；不够用时按卡的 `downstream_must_read` 定点回原文 | 验证/评审报告全文（默认不读） | 产品报告 + `## HANDOFF` 块 |
| **4 架构设计** | L0 约定卡 + DECISIONS 命中卡 + 03 的 HANDOFF 卡 + 定点回查架构所需段落 | 837 行架构完整版默认不通读，按导航定点回查 | 架构文档 + 精简执行版，均附 `## HANDOFF` |
| **5 施工计划** | L0 约定卡 + DECISIONS 命中卡 + 04 的 HANDOFF 卡 + **05 行动版全文** + 目标文件 `file:line` 实测 | — | 施工计划全文 + `## HANDOFF` 块（`PLAN_READY`） |
| **6 实施** | L0 约定卡 + DECISIONS 命中卡 + 05/06 行动版全文 + 目标文件 `file:line` 实测 + 开工闸（回滚点） | — | 实施报告全文 + `## HANDOFF` 块（`IMPL_DONE`） |

---

## 4. 三张上下文机制卡

> 这里只讲**上下文**卡。第四张卡 `specs/00-run-dir.md`（产物目录约定）不是上下文卡，见第 7 节。

三张卡的定义都在 `specs/` 下，单一来源，各 worker spec 只引用、不重复定义。**例外**：DECISIONS 命中卡是"模板在 `specs/`、数据在 `RUN_DIR`"，因为它是每次需求都要重写的数据而不是定义（见第 7 节）。

| 卡 | 文件 | 作用 | 生命周期 | 与原文关系 |
|---|---|---|---|---|
| **L0 常驻约定卡** | `00-conventions.md` | 从 `AGENT.MD` + 三仓 `AGENTS.md` 提炼 16 条硬约定，每条带 `source: file:line` | 换需求或原文更新后重提炼并升版本 | **提炼件**，冲突以原文为准，立即停手回报 |
| **L0 DECISIONS 命中卡** | 模板 `00-decisions-hits-template.md`（定义）+ 数据 `RUN_DIR/00-decisions-hits.md`（产物） | 第 0 步用本次需求关键词一次性检索 1889 行 `DECISIONS.md`，落盘命中条目 + 落地状态 + 行号 | 每次需求**覆盖重写**，下游校验 `requirement_digest` + `requirement_revision` | **禁止重新全文检索**（1889 行走一次检索落卡就够了）；卡上带行号的条目**可定点回读原文那几行**，冲突以原文为准；关键词从 `RUN_DIR/00-requirement.md` 取（raw_text 与追加定案都算），不套固定词表 |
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
| `verdict` | 英文枚举，**按 stage 唯一确定**（映射表见 `00-handoff-template.md` 第 4 条）：01→`READY`/`NOT_READY`、02→`GO`/`NO-GO`、03→`READY`/`NOT_READY`、04→`READY`/`NOT_READY`、05→`PLAN_READY`/`NOT_READY`、06→`IMPL_DONE`/`NOT_READY` | 下游分支判断 + 05/06 拿错探针（`PLAN_READY`=拿错、`IMPL_DONE`=对）；**中文值一律无效**，"已就绪/未就绪"只写正文 |
| `requirement_digest` | `00-requirement.md` **规范化全文** sha256 前 8 位（含 raw_text 与全部追加/勘误/修订/最终基线小节，算法见 `00-run-dir.md` §三） | 防串需求；v1.3.8 起替代"raw_text 前 60 字"的旧指纹 |
| `requirement_revision` | `rev N`，取自 `00-requirement.md`「修订登记」最后一行 | 防旧口径办新事；用户改过口径就必须换 revision |
| `dispatch_id` | 产出本报告的 platform Dispatch ID，非 worker 产出写 `none` | 把"结论"锚到"哪次派工"，不靠 worker 自称角色 |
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

## 7. 产物落盘：定义与产物分离（v1.3.0）

v1.3.0 之前，技能定义和运行时产物混在同一个 `specs/` 目录（23 个文件里 14 个是产物、约 620KB），还被复制进 18 个 bot 副本。四个后果与对应修法：

| 问题 | 证据 | v1.3.0 修法 |
|---|---|---|
| 每个 bot 都带着别人的报告 | 每份副本 708KB，其中产物约 620KB | 副本只留定义（约 128KB） |
| 副本之间会分叉 | 18 份 `specs` 文件数都等于 23 | 产物不进副本，副本只随定义同步 |
| 换需求时新旧产物串用 | `00-requirement.md` 被覆盖，旧 `01-verification-report*.md` 留在原地，下游靠"轮次最大"猜 | 一次 Run 一个目录，新需求新目录 |
| 推 GitHub 反复误带产物 | 旧报告含库地址与账号 | 产物在 `C:\wxdl\.pipeline`（`C:\wxdl` 非 git 仓），机制上出不去 |

**目录**：`C:\wxdl\.pipeline\CURRENT`（单行指针）+ `C:\wxdl\.pipeline\<YYYY-MM-DD>-<slug>\`（一次 Run 一个）。

**解析**：读 CURRENT → 拼出 `RUN_DIR` → 校验 `run.json` 的 `requirement_digest` 与 `requirement_revision`（**两者都要对**：digest 防串需求、revision 防用旧口径办新事）；任一不成立就停手回报，不自己找目录、不退回技能目录写产物。完整规则见 `specs/00-run-dir.md`（单一来源，本节不复述）。

**边界判定**（最容易改错的地方）：同一个 `specs/` 前缀有两种含义——

| 写法 | 含义 | 处理 |
|---|---|---|
| `specs/01-requirement.md`、`--spec-file ".../specs/05-development.md"` | **定义**（worker 说明书、机制卡） | 留在技能目录，一个字不改 |
| `RUN_DIR/01-verification-report*.md`、`RUN_DIR/05-development-plan-backend.md` | **产物** | 全部在 Run 目录 |

**并行写冲突（分离后新引入的风险）**：施工计划的后端/前端两个 worker 跑在**同一个** Run 目录，以前各自写在 bot 副本里不会撞，现在必须靠文件名分开——`05-development-plan-backend.md` / `05-development-plan-frontend.md`。同理架构两份固定名 `04-architecture-design.md` / `04b-architecture-lean-execution.md`。

**写 RUN_DIR 是本职**：各 bot 的 `SOUL.md` 有"外部系统只读"兜底条款，写 Run 目录属本职交付动作，不受该条款限制；扩展边界（是否可写代码仓、库）仍按各 spec 的红线。

---

## 8. 省在哪：体积对比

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

## 9. 存量旧报告与质量降级

| 场景 | 处理 |
|---|---|
| 存量旧报告没有 HANDOFF 块 | 下游改读该报告的**结论段 + 「给下游的开工必读小节」**，不强制回头补卡 |
| 卡缺失（02 评审检查项） | 记 `medium` |
| `requirement_digest` 不符 / `requirement_revision` 低于目录 | 记 `high`，下游停手 |
| 上游卡只有旧 `requirement_fingerprint` | 记 `low`，结论可继承但须回原文复核一次（见模板 §兼容） |
| `downstream_must_read` 为空 | 记 `low` |

---

## 10. 反模式（这次真实踩过的坑）

| ❌ 不要 | 原因 |
|---|---|
| 把所有阶段都改成只读交接卡 | 第一版计划的错误。评审只看被审者自写摘要 = 失去评审意义；用户明确纠正 |
| 让架构 837 行完整版默认全读 | 卡的 `downstream_must_read` 就是为解决这个问题，按导航定点回查 |
| 把 `DECISIONS.md` 1889 行每个阶段通读一遍 | 第 0 步一次检索落卡，第 1–6 阶段复用 |
| 把 GitNexus / 库实测 / 目标文件行号核对也一起省掉 | 分流只省重复读报告，一手取证不省 |
| 用 `C:\vueprojects` 等陈旧副本取证 | 只认 `C:\wxdl\` 活跃副本 |
| 把运行时报告推 GitHub | `.gitignore` 已忽略；GitHub 仓库只放技能定义（README/SKILL/01–06 spec/五张卡），产物留 `RUN_DIR`；旧报告含库地址账号 |
| 把报告、需求、访谈写进技能目录 `specs/` | v1.3.0 前的做法，导致 18 份副本各带 620KB 别人的产物、多 bot 写同目录分叉、换需求串用。现在产物一律写 `RUN_DIR` |
| 后端/前端施工计划写同名文件 | 两个 worker 并行跑在同一 Run 目录，同名会互相覆盖，必须 `-backend` / `-frontend` |
| 把历史需求的数值 / 表名 / 用例编号写进 worker spec | v1.3.1 前的做法（05/06 里曾有"112 → 49 行"、`model 34 × img_layering`、`ConditionHasher.hash`、R-1/R-4）。spec 是工位说明书，换需求后这些会变成"看似权威的错误答案"，worker 会照着旧需求施工。具体值一律从 `RUN_DIR` 上游产物照抄并标出处，上游没给就写"上游未给 X"并回报 |
| spec 里给"若涉及则…"留空 | 泛化不等于模糊。每节都要有"本需求不涉及时的写法"（写"本需求无 X" + 判断依据），否则 worker 会自己编内容填空 |

---

## 11. 落地清单

| 文件 | 改动 |
|---|---|
| `SKILL.md` | §开工前必读改分层按需加载；硬性约束补分流条款；v1.2.0 版本记录 |
| `01-requirement.md` / `02-review.md` | **输入段不动**（仍读全文）；报告末尾要求附 `## HANDOFF`；02 增加三条卡质量检查项 |
| `03-product-analysis.md` / `04-architecture-worker.md` | 输入段改为卡优先 + JIT 回原文 |
| `05-development.md` / `06-implementation.md` | 输入段改为行动版全文 + 上游卡 |
| `00-conventions.md` / `00-decisions-hits.md` / `00-handoff-template.md` | 新增三张卡，单一来源（其中 `00-decisions-hits.md` 在 v1.3.0 已拆为模板 + 数据两处） |
| `00-context-routing.md`（本文件） | 新增分流规则总说明 |
| `.gitignore` | 新增，忽略运行时产物 |

### v1.3.0 变更（定义与产物分离）

| 文件 | 改动 |
|---|---|
| `specs/00-run-dir.md` | **新增**：产物目录约定单一来源（目录结构、CURRENT/run.json 解析三步、写边界、一次 Run 一目录、并行文件名、历史相对引用声明） |
| `specs/00-decisions-hits-template.md` | **新增**：命中卡模板（定义）；原 `00-decisions-hits.md` 是数据，已迁到 RUN_DIR |
| `SKILL.md` | §落到哪里改为先解析 RUN_DIR；第 0 步 / 0.5 步落盘路径改 `RUN_DIR/`；L0 命中卡路径改 `RUN_DIR/`；第 7/8 步坑位路径更新；硬性约束新增「技能目录只放定义」；v1.3.0 版本记录 |
| `01-requirement.md` | 加 RUN_DIR 解析；需求/访谈路径改 `RUN_DIR/`；交付物固定为 `01-verification-report-r<N>.md`；"严格只读"补写 RUN_DIR 例外 |
| `02-review.md` | 同上；交付物固定为 `02-review-report-r<N>.md`；验证报告兜底路径改 `RUN_DIR/` |
| `03-product-analysis.md` | 加 RUN_DIR 解析；四份输入路径改 `RUN_DIR/`；命中卡改 `RUN_DIR/`；交付物固定为 `03-product-analysis-report.md` |
| `04-architecture-worker.md` | 加 RUN_DIR 解析；输入路径改 `RUN_DIR/`；历史架构报告指向历史 Run 目录；两份产物改固定名 `04-architecture-design.md` / `04b-architecture-lean-execution.md` |
| `05-development.md` | 输入表全部改 `RUN_DIR/`；产物按工位分 `-backend` / `-frontend`；红线 2 补写 RUN_DIR 是本职 |
| `06-implementation.md` | 加 RUN_DIR 解析；输入按工位分 `-backend` / `-frontend`；报告固定为 `06-implementation-report.md`；写明"两类可写位置、边界不同" |
| `00-context-routing.md`（本文件） | 新增第 7 节「产物落盘」；第 3/4 节路径标注；原 7–10 节顺延为 8–11 |

### v1.3.8 变更（派工身份与权限核对 + 指纹口径）

| 文件 | 改动 |
|---|---|
| `specs/00-dispatch-identity.md` | **新增**：派工身份与写权限核对的单一来源——平台实测事实（`worker-start` 无权限参数、`bot.json` 无工具白名单）+ 三个抓手（权限询问 deny / 四元组核对 / 写前路径自检）+ 报告必写的三行原文（v1.3.10 起由四行减为三行，删去取值恒定的 `isolation`） |
| `SKILL.md` | 工位表加「读写」列并点明"不是权限是约定"；新增派工身份核对节；**新增第 9.5 步「汇合双计划 + 审批清单」**；第 10 步 `--deps` 挂两个施工任务、开工闸改认审批清单；第 0 步新增「需求口径变了怎么办」（修订登记 / revision+digest / 旧 GO 作废）；硬性约束补四条 |
| `specs/00-run-dir.md` | §三 解析改为 `requirement_digest` + `requirement_revision` **双校验**，新增 digest 精确算法与修订登记规则、旧 `requirement_fingerprint` 兼容说明 |
| `specs/00-handoff-template.md` | 卡字段换为 `requirement_digest` / `requirement_revision` / `dispatch_id`；新增旧卡兼容表与「按 artifact 配对，不按轮次猜」规则 |
| `specs/00-decisions-hits-template.md` | 元信息换 `requirement_digest` + `requirement_revision`；改口径后必须重检索 |
| `specs/01/02/03/04/05-development.md` | 全部校验点从"指纹"改为"digest + revision"；05 新增红线 5/6（只读自证、快照差值）与机读结论四字段判据；06 新增红线 9、§三 写前自检、开工闸三条件、完成判据四行、机读结论 `approval=` |

### v1.3.11 变更（口径互斥与分支缺失）

| 文件 | 改动 |
|---|---|
| `00-context-routing.md`（本文件） | §2 新增「`DECISIONS.md` 的唯一例外」专节（一次检索归主聊 / 卡上条目可定点回读 / 禁止重跑全文）；§2 分流表、§3 速查表第 1 阶段行、§4 命中卡的"与原文关系"、§5 `verdict` schema 四处同步 |
| `SKILL.md` | §L0 命中卡改为「三种动作表」；§开工必读分流表加脚注；§硬性约束"开工必读按阶段分流"改写；第 4 步改「闸门结果分支（GO / NO-GO 三分类）」；新增「派出去之后：唤醒 / 超时 / 丢失」；新增「输入的信任边界」；新增「命令怎么写（三 shell 对照 + 一律单行）」；第 10 步回滚点扩为六样 |
| `00-handoff-template.md` | `verdict` 模板行删 `DONE` 增 `NOT_READY`；第 4 条改为 stage→verdict 映射表，明确中文结论只写正文 |
| `01-requirement.md` | 开工前必读①改为"读命中卡 + 可定点回读 + 标 `[需补检索]`"；`verdict` 限定 READY/NOT_READY；插入信任边界段 |
| `02-review.md` | 新增「三视角怎么隔离」（按序落笔 / Advocate 复算 ≥2 / Critic ≥3 条含 1 条复算不符 / Judge 只引编号）；交付物要求三段物理分开；插入信任边界段 |
| `03-product-analysis.md` / `04-architecture-worker.md` | `verdict` 改为 READY/NOT_READY 并禁止中文值；插入信任边界段 |
| `05-development.md` / `06-implementation.md` | 插入信任边界段；06 回滚点六样、开工闸 ③、§五 回退表（`git apply -R --include`）、§七 判据同步；06 §三 与 `00-dispatch-identity` §五 去掉写死的库名 |
| `00-conventions.md` | #10 删掉写死的 `IP:端口/库名` |
| `00-dispatch-identity.md` | 抓手 3 的 `cd` 补三 shell 写法；§五 库名改为 MCP 指向 |

副本同步范围：6 个 bot × 3 处目录（`skills/`、`.agents/skills/`、`.claude/skills/`）共 18 份，md5 一致。GitHub 仓库 `wxdl-pipeline-repo`，v1.2.1 commit `e8aad0e`，tag `v1.2.1`；v1.3.0 另打 tag。改完技能需**完全退出 Orca（含托盘）重进**才刷新缓存。
