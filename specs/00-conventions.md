# 00-conventions.md — L0 常驻约定卡（wxdl-pipeline v1.2.0 起；2026-12-12 按 AGENT.MD 2026-12-11 版重核行号）

> **提炼件，非原文。** 原文以 `C:\wxdl\AGENT.MD` 与三仓 `AGENTS.md` 为准；本卡与原文冲突时以原文为准，并立即停手回报冲突。
> 用途：第 0/1/2 阶段仍读原文（证据链不可压缩），本卡只作导航；第 3–6 阶段默认读本卡，需原文片段时按 `source` 定点回查，不通读。
> **`source` 写法（2026-12-12 起）**：`§小节:行号`。**`§小节` 才是稳定锚点，行号只是当次快照**——AGENT.MD 每增删一行，其后所有行号整体漂移。2026-12-11 凭据清账就发生过一次：全文只在旧第 100 行后插了 1 行，导致其后引用**全部 +1**，本卡当时 7 处引用集体失准。定点回查时**先按 `§小节` 找到那一段、再用行号定位**；行号对不上以内容为准，并在报告里报「本卡需重核」。
> **卡基线**：`AGENT.MD` 2026-12-11 版（224 行，凭据清账后）；三仓 `AGENTS.md` 以其当前版本为准。

## 工作区级（source: `C:\wxdl\AGENT.MD`）

| # | 约定 | source |
|---|---|---|
| 1 | 只认 `C:\wxdl\` 活跃副本；`C:\vueprojects\bestv-dragon-web`、`C:\workspace\dms-media-gen` 是陈旧副本，不取证、不建索引、不改代码 | 文件头:8；§4:187 |
| 2 | 准备让用户决定任何事之前先过 `preflight-selfcheck`；能自己定的别问、没取证的别断言、交付前把同类扫完 | 文件头:10-11 |
| 3 | 决策项判别铁律：现状值（库/配置里）是重放项照抄，配置正确性归上线运营，迁移默认行为保持重放——不包装成开发前置决策 | 文件头:13 |
| 4 | 默认不产出文档、聊天汇报 2–4 句；本流水线要求产出报告属技能级明确要求，优先于该默认约定 | 文件头:14 |
| 5 | 方案设计前必查 GitNexus：结构/拓扑/调用矩阵看 `history/gitnexus-code-analysis-20261128.md`(v4) + 最新增量 `-20261129.md`；规模/路由/行数以 AGENT.MD §1/§4 的 2026-12-07 口径为准 | 文件头:12 |
| 6 | 跨仓全是运行时字符串，GitNexus 图里没有边；必须读 `vite.config.ts` / `application*.yml` / `DcProperties` / `ScriptGenRelayConfig` 核实，不能只看图谱 | §4:180-181 |
| 7 | `impact` 只算单仓，跨仓消费者（web/admin）不在计数内，跨仓改动手工评估另一端 | §4:183 |
| 8 | 本版七仓索引不含 FTS：`ftsProfile=full` 是假象，真可用看 `capabilities.fts`；定位靠 `clusters`/`query`/`cypher`/`impact`，不用 BM25 | 文件头:6；§6:210 |
| 9 | 索引新鲜度：查 `gitnexus://repo/{name}/context`；stale 就提示用户重跑，技能不自跑、不下载 | §6:209（`lastCommit == HEAD` 才对得上）；查 `context` 的动作见 `SKILL.md` §开工必读-L2 取证核心 |
| 10 | 环境分级三级：DEV 可写可回退 / STAGE 先问用户再写·回退 / PROD 禁止一切写。**连接地址与库名不在本卡复述**（本卡随技能推 GitHub，写死内网 `IP:端口/库名` 等于把连接信息发出去）——取法：`C:\wxdl\AGENT.MD` §环境 与数据库清单，或 Orca 已配 MCP（`mysql-dev-copy` / `mysql-stage-rds`）的真实配置；连之前按实际连接目标确认是 DEV 还是 STAGE，不靠目录名猜 | 地址/库名：§2.1:109-138；**环境分级写权限不在 AGENT.MD，在 `SKILL.md` 硬性约束 + `specs/06-implementation.md` §二** |
| 11 | api 根 pom 默认 `maven.test.skip=true`，无 CI 门禁；bot 的"测试通过"不算最终结论，以用户本机复核为准 | §4:186 |

## 仓库级（source: 各仓 `AGENTS.md`）

| # | 约定 | source |
|---|---|---|
| 12 | api/admin：改函数/类/方法前 MUST 跑 `impact`（upstream），报告 callers/processes/risk；grep 不能替代图分析 | api/AGENTS.md:10,19；admin/AGENTS.md:10,19 |
| 13 | api/admin：HIGH/CRITICAL risk 必须告警；`risk: UNKNOWN` 不等于低风险，空 caller 集不等于没人用——需文本搜索复核 | api:12-13,20；admin:12-13,20 |
| 14 | api/admin：提交前 MUST 跑 `detect_changes`；`partial:true`/`truncated:true` 不算干净检查；不用 find-and-replace 重命名符号 | api:11,21-22；admin:11,21-22 |
| 15 | web：环境包必须用对应脚本（`build:test`/`build:staging`/`build:prod`），不能用 `pnpm build` 代替；测试 `pnpm test`(vitest) | bestv-dragon-web/AGENTS.md:9-24 |
| 16 | 实施阶段只改白名单三仓三分支；禁 `C:\vueprojects`、禁 master/origin/master 派生、禁 push/merge | SKILL.md §三仓库基线 + specs/06-implementation.md §二 |

## 使用规则

1. 第 0/1/2 阶段：仍读 `AGENT.MD` + 三仓 `AGENTS.md` 原文（证据链不可压缩），本卡只作导航。
2. 第 3–6 阶段：默认读本卡；需要原文片段时按 `source` 定点回查，不通读。
3. 本卡与原文冲突 → 立即停手回报，以原文为准。
4. 换需求或原文更新后重提炼本卡，并同步更新卡内基线与本节修订记录。
5. **定点回查发现行号对不上时**：以 `§小节` 内容为准，继续干活；同时在报告 `pitfalls` 里记一行「00-conventions 第 N 条行号失准，实际在 X 行」，由主聊统一重核——**不要自己改本卡**（本卡是只读定义）。

## 修订记录

| 日期 | 修订 |
|---|---|
| 2026-12-12 | 按 AGENT.MD 2026-12-11 清账后版本重核全部行号：7 处因插入 1 行而整体 +1（旧 `:186`→`:187`、`:179-180`→`180-181`、`:182`→`:183`、`:209`→`:210`、`:208`→`:209`、`:108-137`→`§2.1:109-138`、`:185`→`:186`）；第 9 条原引用 `:76-79`（实为 §2 拓扑图 ASCII）系**错引**，改为 §6:209 + SKILL.md；第 10 条原文案把「环境分级写权限」归给 AGENT.MD，实测该文件无此内容（`grep PROD\|禁止一切写\|环境分级` 零命中），改为指向 SKILL.md 硬性约束与 `specs/06-implementation.md` §二。同时把 source 写法从裸行号改为 `§小节:行号` |
