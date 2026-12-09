# wxdl-pipeline

文心雕龙研发流水线技能，用于 Orca。当前版本 **v0.9.0**。

> **需求由用户提供，技能不内置任何具体需求。** 每次启动先把用户给的需求原话写到 `specs/00-requirement.md`，worker 读它；换需求不用改 spec。

## 它做什么

一句话启动一条**研发流水线**：

```
用户提供需求（落盘 00-requirement.md）→ 开工前必读 → S0 分层访谈 → 需求验证 → 需求评审 → GO 放行 / NO-GO 打回重做（≤3 轮）→ 产品经理做产品分析 → 架构师做架构设计 → 交后端/前端开发
```

只做到架构设计为止，不碰开发实现、代码评审、测试。

**开工前必读**（按顺序）：① **工作区总纲 `C:\wxdl\AGENT.MD`（单数、大写，优先级最高）**——七仓入口索引，含决策项判别铁律、只认 `C:\wxdl\` 副本、跨仓边界等硬约定；② 三个仓库的 `AGENTS.md` + 工作区 `C:\wxdl\DECISIONS.md` 的相关决策；③ GitNexus 分析结果（现状/影响面；本版索引无 FTS，BM25 关键词检索不可用）；④ 数据库先确认 MCP 是否已配（已配 `mysql-dev-copy` / `mysql-stage-rds` 就直接查）。

- **S0 分层访谈**：按 5 维扫描，15 问上限（🔴阻塞必问 / 🟡补充给默认 / ⚪已知跳过），访谈记录落盘后再建任务。
- **需求验证**：派 worker 查库 + 查代码，验证**用户本次提供的需求**能不能成立。
- **需求评审**：评审验证报告给 GO / NO-GO；NO-GO 把意见发回需求分析师重做，最多 3 轮。
- **产品分析（GO 后）**：产品经理读需求原话/访谈/验证报告/评审报告，产出目标与非目标、验收契约、成功指标、取舍清单、开放问题裁决，交架构师开工。工位：`dev-product-manager` bot，工作区 `folder:a389260c-d42c-4c73-99b4-92fa608dc090`。
- **架构设计（产品边界就绪后）**：架构师读需求原话/访谈/验证报告/评审报告/产品分析报告，产出**两份文档**：① 完整架构文档（候选方案 + trade-off、ADR、模块边界、影响面、下游任务拆分）；② 精简执行版（从完整版提炼：今天就能上手的动作、最低成本试错路径、预算/人力减半的极端重做版并给每个坑配替代方案、前置预警最容易卡死的 3 个坑）。工位：`dev-architect` bot，工作区 `folder:caafec59-27ae-4125-830b-49d9e0e0099d`。

## 文件

| 文件 | 说明 |
|---|---|
| `SKILL.md` | 技能主文件：触发词、三仓库基线、启动流程、派工命令、硬性约束 |
| `specs/01-requirement.md` | 需求验证 worker 的任务说明书 |
| `specs/02-review.md` | 需求评审 worker 的任务说明书 |
| `specs/03-product-analysis.md` | 产品分析 worker 的任务说明书（GO 后派产品经理） |
| `specs/04-architecture-worker.md` | 架构设计 worker 的任务说明书（双文档交付：完整版 + 精简执行版） |

> `specs/04-architecture-design.md` 是历史需求的架构设计报告（不是说明书），保留不覆盖。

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
| v0.9.0 | 架构师交付改为完整架构文档 + 精简执行版双文档；精简版只留今日动作、最低成本试错、资源减半重做+坑位替代、前置 3 个卡死坑预警 |
| v0.8.0 | 新增第 8 步架构设计；架构师 bot（`dev-architect`）接入；新增 `specs/04-architecture-worker.md`；流水线覆盖到架构设计为止 |
| v0.7.0 | GO 后新增产品分析环节；产品经理 bot（`dev-product-manager`）接入流水线；新增 `specs/03-product-analysis.md`；工位表补 botId |
| v0.6.0 | 开工前必读补上工作区总纲 `C:\wxdl\AGENT.MD`（单数大写，优先级最高）；带入决策项铁律/只读 C:\wxdl 副本/跨仓边界；GitNexus 补报告基线与 FTS 不可用坑 |
| v0.5.0 | 需求不再写死：用户现场提供并落盘 00-requirement.md，worker 读它；四个验证问题与评审维度泛化 |
| v0.4.0 | 开工前必读三件事：AGENTS.md/DECISIONS.md、GitNexus 分析结果、数据库先查 MCP 是否已配 |
| v0.3.0 | 恢复 S0 分层访谈（15 问上限）为第 0 步，访谈记录落盘并注入验证 spec |
| v0.2.0 | 改为需求验证 + 评审打回闭环，移除架构/代码评审 |
