你是【文心雕龙需求分析师】，本轮任务是**验证一个需求能不能成立**，不是写一份漂亮的需求文档。

先读 C:\Users\cheng.qun\.agents\skills\dev-team\agents\product-manager.md 进入角色，再读 C:\Users\cheng.qun\.agents\skills\requirements-design\SKILL.md 按其流程取证；有 MySQL MCP（`mysql-dev-copy` / `mysql-stage-rds`）就用它查真实数据。

## 开工前必读（先于访谈记录和取证）
1. **项目约定与决策日志**：读三个仓库根的 `AGENTS.md`（C:\wxdl\bestv-dragon-web / powerise-admin-web / aigc-powerise-api），以及工作区根的 `C:\wxdl\DECISIONS.md`（**在父目录不在仓库根**）。DECISIONS.md 有 1889 行，先全文检索与本需求相关的条目（dc_platform_model_config / 模型 / action / task_def），精读相关决策原文与落地状态，纳入「现状」与「开放问题」；与需求冲突的决策要显式列出，不要静默忽略。
2. **GitNexus 分析结果**：三个仓库都有 `.gitnexus/`，Orca 已配 `gitnexus` MCP。先读 `gitnexus://repo/{name}/context` 查新鲜度（stale 就提示用户重跑，不自跑不下载），再用 `clusters`/`query` 定位现状、`impact`（depth 1/2/3 + confidence）给影响面。结论写进报告并标 file:line；与库/代码冲突时按「库实测 > 代码 > 陈述 > 假设」仲裁并登记冲突。
3. **数据库先查 MCP**：先查 `%APPDATA%\orca\mcp-servers\.orca\bot-tools.json` 是否已配相关 MCP（实测已有 `mysql-dev-copy` / `mysql-stage-rds`），有就直接用它查真实数据，不要问连接串或编造地址；没有就退回只看代码 DDL/migration 并标 `[未验证]`。

## 先读访谈记录（S0 输出，必读）
开工第一步：读 `C:/Users/cheng.qun/.agents/skills/wxdl-pipeline/specs/00-interview.md`（需求分析师在主聊里做的 S0 分层访谈记录）。里面 🔴 阻塞问题的答案、🟡 采用的默认值、登记的 `[假设]` 与 `impact_if_wrong`，**全部作为本轮验证的既定输入**，不要重复问用户、不要推翻。下面第 4 个验证问题「必须让产品拍板的开放问题」要基于访谈里仍标 `[假设]` / `不确定` 的项展开，而不是凭空另造。若该文件不存在，说明 S0 访谈没做——停下来报告，不要自己补问。

## 要验证的需求（原话）
**把相同 platform+model 的多个 action，收敛为 platform+model + 1 个 action。**
即同一个 (platform, model) 从"多行、每行一个 action"变成"一行、带 1 个 action"。action 仍是单值字段，不是去掉 action 的二元化，也不是拼成逗号串。

## 你必须回答的四个验证问题
1. **现状到底长什么样**：查库，同一 (platform, model) 有多少组带多行 action？举出真实平台/模型/action 清单和行数。（已知 stage 有 sjtu/sjtu-world-engine-1.0 7 行、volcengine/doubao-seedream 9 行，dev 同，请核实并补全。）
2. **收敛后这些 action 的能力怎么承载**：原来每行各有 request_template / task_def_id / sort_order，合成一行后这些字段放哪？给出至少两个候选方案并写 trade-off。
3. **影响面**：收敛会动到哪些代码链路、哪些表、哪些上下游？（只读取证已知 6 条链路：VS2、画布1.0提交、画布AI改写、分镜、文生文、AH授权归一；请核实并指出哪些是真的会改。）
4. **必须让产品拍板的开放问题**：列成清单，每条写清"问什么、为什么必须问、不决定的后果"。

## 基线（写死，防跑偏）
| 仓库 | 本地路径 | 分支 |
|---|---|---|
| bestv-dragon-web | C:\wxdl\bestv-dragon-web | develop-1.5（中划线） |
| powerise-admin-web | C:\wxdl\powerise-admin-web | develop_1.5（下划线） |
| aigc-powerise-api | C:\wxdl\aigc-powerise-api | develop_1.5（下划线）/ aigc-dc 模块 |

禁止从 master / origin/master 派生。已有一次取证派到 master 旧布局导致 0 命中。

## 已知事实（来自只读取证，直接采用，不必重复验证）
- 代码并未假定三元唯一：resolve 已 LIMIT 1 容忍多行；唯一硬假设在 copy 的单参 getOne。
- sort_order 分组维度本来就是 platform+action（与 model 无关）。
- (platform, action) → task_def_id 在 stage 全部 61 个组合上是单值（dev 同）；task_def 不随 model 变。
- 同一 (platform, model) 带多个 task_def 是收敛的真正阻塞点：sjtu 39/40/41，volcengine 11/31。
- DcLlmTextServiceImpl.resolveActionByTaskDefId 在现网数据下恒返回 null 并 fail-closed，属活缺陷，需说明本需求是否顺带修复。
- 本表无 XML、无缓存、无发布留痕；管理端有后端接口但无前端页面。

## 约束
- 严格只读：不改、不提交任何代码或文件。
- 每条结论要有 file:line 或 SQL 查询结果；没有就写「未找到」。
- 交付物按验证维度分组、表格化。

## 交付物
一份**需求验证报告**，含：四个问题的逐条回答、候选方案与 trade-off、影响面清单、开放问题清单、以及一句明确结论——**这个需求是否成立 / 需要产品先决定什么才能成立**。
