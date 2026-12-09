# wxdl-pipeline

文心雕龙研发流水线技能，用于 Orca。当前版本 **v1.3.2**。

> **需求由用户提供，技能不内置任何具体需求。** 每次启动先把用户给的需求原话写到本轮 `RUN_DIR/00-requirement.md`，worker 读它；换需求不用改 spec——**spec 里不含任何具体需求的数值、表名、类名、用例编号**（v1.3.1 起）。

## 它做什么

一句话启动一条**研发流水线**：

```
用户提供需求（落盘 00-requirement.md）→ 开工前必读 → S0 分层访谈 → 需求验证 → 需求评审 → GO 放行 / NO-GO 打回重做（≤3 轮）→ 产品经理做产品分析 → 架构师做架构设计 → 后端架构师 + 前端开发并行出施工计划 → 用户确认图纸后第 10 步实施落地
```

**权限分级**：第 1–9 步只读，只出报告与图纸；第 10 步按白名单可写——**DEV 可写可回退 / STAGE 先问用户授权再写·回退 / PROD 禁止一切写操作**，全程不 commit、不 push。独立的代码评审、测试自动化阶段不在本技能范围内（实施闸里的编译/测试是自检门禁）。

**开工前必读（v1.2.0 分层按需加载）**：按信息类型分流，不是每阶段全读 ~4800 行。① **证据链类（访谈/验证/评审）读全文**——`C:\wxdl\AGENT.MD`（单数大写）+ 三仓 `AGENTS.md` + `DECISIONS.md` 原文 + GitNexus + 数据库 MCP 确认，评审要独立核对，证据不压缩；② **结论继承类（产品/架构）读 HANDOFF 卡**——只读 L0 约定卡 `specs/00-conventions.md`、DECISIONS 命中卡 `RUN_DIR/00-decisions-hits.md`、上游报告末尾的 `## HANDOFF` 卡，按需回原文；③ **行动清单类（施工/实施）读行动版全文 + 上游卡**——架构精简执行版 / 施工计划全文必读，架构完整版默认不读、按卡的 `downstream_must_read` 定点回查。**GitNexus 实测、库实测、目标文件 `file:line` 核对所有阶段都不省。**

- **S0 分层访谈**：按 5 维扫描，15 问上限（🔴阻塞必问 / 🟡补充给默认 / ⚪已知跳过），访谈记录落盘后再建任务。
- **需求验证**：派 worker 查库 + 查代码，验证**用户本次提供的需求**能不能成立。
- **需求评审**：评审验证报告给 GO / NO-GO；NO-GO 把意见发回需求分析师重做，最多 3 轮。
- **产品分析（GO 后）**：产品经理读需求原话/访谈/验证报告/评审报告，产出目标与非目标、验收契约、成功指标、取舍清单、开放问题裁决，交架构师开工。工位：`dev-product-manager` bot，工作区 `folder:a389260c-d42c-4c73-99b4-92fa608dc090`。
- **架构设计（产品边界就绪后）**：架构师读需求原话/访谈/验证报告/评审报告/产品分析报告，产出**两份文档**：① 完整架构文档（候选方案 + trade-off、ADR、模块边界、影响面、下游任务拆分）；② 精简执行版（从完整版提炼：今天就能上手的动作、最低成本试错路径、预算/人力减半的极端重做版并给每个坑配替代方案、前置预警最容易卡死的坑）。工位：`dev-architect` bot，工作区 `folder:caafec59-27ae-4125-830b-49d9e0e0099d`。
- **开发施工计划（架构可进开发后，并行）**：后端架构师 + 前端开发各出一份施工计划（改动清单、迁移映射、发布顺序与回滚、坑位清单、减半版）。**只读**：不改代码、不提交、不写库、不碰 prod；前端若 0 改动则只出回归用例。工位：`dev-backend`（`folder:a89dd90b-0434-4fc8-91d6-5f4474937ace`）、`dev-frontend`（`folder:2351c509-0d34-4a8c-a81d-bdb791446b74`）。
- **实施（用户确认施工计划后，可写）**：过开工闸（用户点头 + 报告头记下开工前 git HEAD/status）后派实施 worker 按白名单真写代码，走四道门禁（开工/编译/测试/提交）、记回滚点、产出 diff 交用户验收。写权限只限三仓三分支白名单；**DEV 可写可回退 / STAGE 先问用户授权 / PROD 禁止一切写**，不 commit 不 push。前端是否可改以产品分析报告结论为准，结论为 0 行代码改动时只做回归用例验证。工位：`dev-backend` / `dev-frontend`（同上工作区）。
- **产物落盘（v1.3.0 起）**：所有需求、访谈、报告、施工计划、实施报告一律写本轮 `RUN_DIR`（`C:\wxdl\.pipeline\<YYYY-MM-DD>-<slug>\`），技能目录只放定义。worker 首步读 `C:\wxdl\.pipeline\CURRENT` 定位 `RUN_DIR` 并校验 `run.json` 的需求指纹，对不上就停手回报。
- **路径基准（v1.3.2 起）**：spec 与机制卡里出现的 `specs/xx.md` 一律指**技能目录下的同名文件**（与派出的 spec 同目录），**不是 worker 的 cwd（三仓之一）下的 `specs/`**——那里没有这些文件。找不到就停手回报，不要去别处搜或自己造。`RUN_DIR/xx.md` 一律指解析出的产物目录。

## 文件

| 文件 | 说明 |
|---|---|
| `SKILL.md` | 技能主文件：触发词、三仓库基线、启动流程、派工命令、硬性约束 |
| `specs/00-conventions.md` | L0 常驻约定卡：从 AGENT.MD + 三仓 AGENTS.md 提炼的 16 条硬约定，每条带 `source:file:line` |
| `specs/00-decisions-hits-template.md` | DECISIONS 命中卡**模板**（定义）。数据版是产物，写 `RUN_DIR/00-decisions-hits.md`：第 0 步一次检索落盘、全链路复用、指纹校验 |
| `specs/00-run-dir.md` | 产物目录约定单一来源（v1.3.0 起）：定义/产物分离、`RUN_DIR` 结构、CURRENT + run.json 解析三步、写边界、历史相对引用声明 |
| `specs/00-handoff-template.md` | HANDOFF 交接卡统一模板（单一来源）：六份报告末尾必附，字段 schema 在这里 |
| `specs/00-context-routing.md` | 开工必读分流规则总说明（v1.2.0 起）：为什么分流/怎么分/每阶段读什么/产物落盘/省在哪/踩过的坑，共 11 节。执行口径以 SKILL.md + 各 spec 输入段 + 00-handoff-template.md 为准 |
| `specs/01-requirement.md` | 需求验证 worker 的任务说明书（输入段未改，读全文；报告末尾附 HANDOFF 卡） |
| `specs/02-review.md` | 需求评审 worker 的任务说明书 |
| `specs/03-product-analysis.md` | 产品分析 worker 的任务说明书（GO 后派产品经理） |
| `specs/04-architecture-worker.md` | 架构设计 worker 的任务说明书（双文档交付：完整版 + 精简执行版） |
| `specs/05-development.md` | 开发施工计划 worker 的任务说明书（后端 + 前端并行；只读出图纸） |
| `specs/06-implementation.md` | 实施 worker 的任务说明书（用户确认图纸后；按白名单可写 + 四道门禁 + 环境分级写权限） |

> 本仓库**只放技能定义**（SKILL + README + 11 份 specs）。需求、访谈、报告、施工计划等运行时产物一律写 `RUN_DIR`（`C:\wxdl\.pipeline\<run-dir>\`），永不入库——旧报告含库地址与账号。历史报告里的 `specs/x.md` 相对引用，由各 Run 目录的 `README.md` 统一声明指向本目录同名文件。

## 安装

放到 Agent skills home：`~/.agents/skills/wxdl-pipeline/`（全局，主聊天和所有 bot 可读）。

挂到 bot 时需在三处放真实目录副本（不能软链）：

```
~/.orca/bots/<bot>/skills/wxdl-pipeline/
~/.orca/bots/<bot>/.agents/skills/wxdl-pipeline/
~/.orca/bots/<bot>/.claude/skills/wxdl-pipeline/
```

并在该 bot 的 `SOUL.md` 里写明触发词与读取路径。Orca 技能缓存非实时，改完需完全退出 Orca（含托盘）重进。

## 用法

在挂了技能的 bot 聊天框里说：**跑文心雕龙流水线** / **验证这个需求**，并把要验证的需求原文一起贴出来（文件或 issue 链接也行）。没贴需求它会先问你要，不会拿旧需求顶替。

拿到需求后落盘，再做 S0 访谈（问你 3–5 个真正影响决策的问题），再建 Run、装闸门等你点头，然后逐段派 worker。

## 版本

| 版本 | 改动 |
|---|---|
| v1.3.2 | **补 `specs/` 路径基准声明（可执行性缺口）**：01–06 各在 RUN_DIR 解析段后新增「路径基准（全篇通用）」，明确 `specs/xx.md` 一律指 wxdl-pipeline 技能目录下同名文件（与派出的 spec 同目录），**不是 cwd（三仓之一）下的 `specs/`**，找不到即停手回报；`00-run-dir.md` 头部同步加基准声明。起因：19 处 `specs/*.md` 引用全为相对路径却无基准说明，而 worker 的 cwd 是具体仓库；同文件内跨技能引用（`dev-team/agents/product-manager.md`）却是绝对路径，两种写法混用 |
| v1.3.1 | **spec 泛化：05/06 不再携带历史需求内容**。删掉 05 里的 `112 → 49 行 / 48 组`、`match_conditions`/`condition_hash` 取值、`ConditionHasher.hash`/`SHA2(CAST)`、`model 26` 补行、`model 34 × img_layering` 例外行、"jar 不晚于数据"、`test_conf` 重复键、R-1/R-4 回归、4 个固定坑位、减半版 `N=50`；删掉 06 里的 `model 34`、`ConditionHasher`/`SHA2`、`test_conf`、R-1/R-4/R-6、`ADR-004`。改为"照抄上游产物 + 标出处 + 上游缺失即停手回报"，每节补"本需求不涉及时怎么写"；05/06 各加「本 spec 不含任何需求内容」读取原则；SKILL.md 硬性约束新增「spec 只写做法、不写需求内容」。具体值完整保留在 `RUN_DIR` 的 00-requirement / 01 / 03 / 04 / 04b 中 |
| v1.3.0 | **定义与产物分离（结构性变更）**：产物从技能目录迁到 `RUN_DIR`（`C:\wxdl\.pipeline\<run-dir>\`），技能目录只留定义。新增 `specs/00-run-dir.md`（产物目录约定单一来源）；`00-decisions-hits.md` 拆为模板 `00-decisions-hits-template.md` + `RUN_DIR/00-decisions-hits.md`；01–06 输入/输出路径全部改 `RUN_DIR/`；施工计划按工位固定 `-backend`/`-frontend` 防并行覆盖；架构产物固定名。18 份 bot 副本从 23 文件 / 708K 降到 11 文件 / 148K |
| v1.2.1 | 新增 `specs/00-context-routing.md`：v1.2.0 分流规则的独立总说明（10 节，供查阅与交接）；仅文档新增，规则与执行口径不变 |
| v1.2.0 | 开工必读分层按需加载：证据链类（访谈/验证/评审）读全文、结论继承类（产品/架构）读 HANDOFF 卡、行动清单类（施工/实施）读行动版全文 + 上游卡；新增 `specs/00-conventions.md`（L0 约定卡）、`specs/00-decisions-hits.md`（DECISIONS 命中卡）、`specs/00-handoff-template.md`（HANDOFF 统一模板，六份报告末尾必附）；03/04/05/06 输入段改卡优先 + JIT 回原文，01/02 输入段不动只要求附卡；GitNexus/库实测/行号核对不省 |
| v1.1.1 | 06 spec 红线首条加自证身份：实施 worker 醒来先确认读的是 06 不是 05，拿错立即停手回报重建；机读结论 `PLAN_READY`=拿错、`IMPL_DONE`=正确作探针 |
| v1.1.0 | 新增第 10 步「实施」：用户确认施工计划后按白名单真写代码；新增 `specs/06-implementation.md`（三仓三分支白名单 + 四道门禁[开工/编译/测试/提交] + 回滚点 + 环境分级写权限）；权限从全程只读改为分级：第 1–9 步只读、第 10 步可写，DEV 可写可回退 / STAGE 先问用户授权 / PROD 禁止一切写；不 commit 不 push；两个开发 bot 的 SOUL 红线同步放开 |
| v1.0.0 | 第 9 步接入开发阶段：`dev-backend` + `dev-frontend` 并行出施工计划；新增 `specs/05-development.md`；红线=只读出图纸，不改代码/不提交/不写库/不碰 prod；前端 0 改动则出回归用例 |
| v0.9.0 | 架构师交付改为完整架构文档 + 精简执行版双文档；精简版只留今日动作、最低成本试错、资源减半重做+坑位替代、前置 3 个卡死坑预警 |
| v0.8.0 | 新增第 8 步架构设计；架构师 bot（`dev-architect`）接入；新增 `specs/04-architecture-worker.md`；流水线覆盖到架构设计为止 |
| v0.7.0 | GO 后新增产品分析环节；产品经理 bot（`dev-product-manager`）接入流水线；新增 `specs/03-product-analysis.md`；工位表补 botId |
| v0.6.0 | 开工前必读补上工作区总纲 `C:\wxdl\AGENT.MD`（单数大写，优先级最高）；带入决策项铁律/只读 C:\wxdl 副本/跨仓边界；GitNexus 补报告基线与 FTS 不可用坑 |
| v0.5.0 | 需求不再写死：用户现场提供并落盘 00-requirement.md，worker 读它；四个验证问题与评审维度泛化 |
| v0.4.0 | 开工前必读三件事：AGENTS.md/DECISIONS.md、GitNexus 分析结果、数据库先查 MCP 是否已配 |
| v0.3.0 | 恢复 S0 分层访谈（15 问上限）为第 0 步，访谈记录落盘并注入验证 spec |
| v0.2.0 | 改为需求验证 + 评审打回闭环，移除架构/代码评审 |
