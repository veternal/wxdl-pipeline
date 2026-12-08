# wxdl-pipeline

文心雕龙需求验证闭环技能，用于 Orca。当前版本 **v0.4.0**。

## 它做什么

一句话启动一个**只做需求阶段**的闭环：

```
开工前必读 → S0 分层访谈 → 需求验证 → 需求评审 → GO 放行 / NO-GO 打回重做（≤3 轮）
```

不碰架构设计、开发、代码评审。

**开工前必读**：① 三个仓库的 `AGENTS.md` + 工作区 `C:\wxdl\DECISIONS.md` 的相关决策；② GitNexus 分析结果（现状/影响面）；③ 数据库先确认 MCP 是否已配（已配 `mysql-dev-copy` / `mysql-stage-rds` 就直接查）。

- **S0 分层访谈**：按 5 维扫描，15 问上限（🔴阻塞必问 / 🟡补充给默认 / ⚪已知跳过），访谈记录落盘后再建任务。
- **需求验证**：派 worker 查库 + 查代码，验证"多 action 收敛单 action"这个需求能不能成立。
- **需求评审**：评审验证报告给 GO / NO-GO；NO-GO 把意见发回需求分析师重做，最多 3 轮。

## 文件

| 文件 | 说明 |
|---|---|
| `SKILL.md` | 技能主文件：触发词、三仓库基线、启动流程、派工命令、硬性约束 |
| `specs/01-requirement.md` | 需求验证 worker 的任务说明书 |
| `specs/02-review.md` | 需求评审 worker 的任务说明书 |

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

在挂了技能的 bot 聊天框里说：**跑文心雕龙流水线** / **验证这个需求**。

机器人会先做 S0 访谈（问你 3–5 个真正影响决策的问题），再建 Run、装闸门等你点头，然后逐段派 worker。

## 版本

| 版本 | 改动 |
|---|---|
| v0.4.0 | 开工前必读三件事：AGENTS.md/DECISIONS.md、GitNexus 分析结果、数据库先查 MCP 是否已配 |
| v0.3.0 | 恢复 S0 分层访谈（15 问上限）为第 0 步，访谈记录落盘并注入验证 spec |
| v0.2.0 | 改为需求验证 + 评审打回闭环，移除架构/代码评审 |
