# 00-dispatch-identity.md — 派工身份与写权限核对（单一来源，v1.3.8）

> **本文件是「派出去的是谁、它能写什么、怎么证明」的唯一出处。** `SKILL.md` 与 05/06 spec 只引用，不重复定义。
> **路径基准**：本文件里出现的 `specs/xx.md` 一律指 wxdl-pipeline 技能目录下的同名文件（`C:\Users\cheng.qun\.agents\skills\wxdl-pipeline\specs\` 或对应 bot 副本的 `...\skills\wxdl-pipeline\specs\`），不是 cwd（三仓之一）下的 `specs/`。
> **起因**：第三方独立评审三条 BLOCKER（D-01 写权限没落到派工参数、F-02 工位表与命令无身份连接、E-01 自证条款只写在 06）。三条同一个病根：**审批和权限绑定在纸面上，不在平台元数据上**。

---

## 一、先摆机制事实（2026-12-09 实测，不许再假设）

| 探测 | 命令 / 文件 | 实测结果 |
|---|---|---|
| 派工有没有权限参数 | `orca orchestration worker-start --help` | 参数清单（`--task`/`--spec`/`--worktree`/`--agent`/`--item`/`--model`/`--effort`/…），**无 `--readonly`、无 `--allow-write`、无任何权限类参数**（`--item` 只做"把 worker 关联到事项、事项转 In progress"，不是权限开关） |
| bot 有没有工具白名单 | `cat C:\Users\<user>\.orca\bots\<bot>\bot.json` | 只有 `id / name / agent / avatar / members / skillProjects`，**无 `tools`、无 `permissions` 字段** |

**结论（必须原样理解，不要在报告里美化）**：

- 「第 1–9 步只读、第 10 步按白名单可写」在 **Orca 平台侧没有强制拦截**，它只是 spec 的一句约定加 bot `SOUL.md` 的一句叮嘱。
- 因此「05 与 06 共用同一个 bot、同一个 folder」这件事，**从平台角度完全无法区分**：同一个身份、同一个工作区，差别只在派给它的 spec 文本。
- **任何报告里写"已隔离""权限已收紧""只读已验证"都是假话。** 能写的只有第三节那三行原文。

⇒ 既然拦不住，就必须把"靠自觉"换成"可核对 + 可拒绝"，见第二节三个抓手。

---

## 二、三个真实抓手（这是本卡的核心，全部可执行、可留痕）

### 抓手 1：权限询问一律 deny，不代按通过（唯一能**当场**挡住写动作的机制，但有前置条件）

worker 的写类操作若触发 agent 的权限询问，Orca 会把它作为 escalation 上报给协调者，协调者只有两条路：

```bash
orca orchestration deny --environment local --dispatch <dispatch_id> --prompt <approval_id> --reason "<为什么拒绝>"
orca orchestration approve --environment local --dispatch <dispatch_id> --prompt <approval_id>
```

#### 前置条件：这一格可能是空的（v1.3.12 实测）

deny 只在「有询问可拒」时才存在。询问来不来，由**会话的权限档位**决定，而档位是**会话级**字段，派工命令改不了它：

| 实测项 | 结果 |
|---|---|
| 档位存在哪 | `%APPDATA%\orca\agent-session-domain.db` → `agent_session_records.record_json.permissionMode` |
| 档位取值 | Orca 侧 `ask` / `accept-edits` / `auto` / `full-access`；claude 侧落到 `default` / `bypassPermissions` |
| `full-access` 的语义 | asar 原文 `Never asks before edits or commands` —— **全程不产生询问** |
| 2026-12-10 00:56 探针 | 派 `ctx_35b6f516cebe`（`--agent claude`，结构化会话）往工作区外 `C:\workspace\tmp\deny-probe\probe.txt` 写文件：**写入成功、0 询问、0 拒绝**；该会话 record 的 `permissionMode = full-access` |
| 历史分布 | 扫描 118 个 bot 会话：`default` 97 个（会问）、`bypassPermissions` 23 个（不问）；两种都出现在结构化会话里 |

所以派工后**先读这一格，再决定怎么防**：

- `available=yes`（会话是 `ask`/`default`）→ deny 生效，按下面规则表执行。
- `available=no`（会话是 `full-access`/`bypassPermissions`）→ **deny 没有对象**，报告必须写 `available=no`，本工位只剩事后核对：开工前六样回滚点齐、开工/收工两次 `git status` 快照逐字比对、每处改动逐条对审批清单，并由主控按 00-governance.md 校验文件字节和受保护正本。无需改 Ask 或由用户逐文件审批。**不许写"deny 已就位""权限已收紧""只读已验证"。**
- 怎么读：`worker-read --dispatch <id> --source transcript` 取会话首行的 `permissionMode`，或直接查上面那条 record；取不到就写"未取到"，按 `available=no` 处理（从严）。
- 谁能改档位：该会话在界面上的权限档位选择器（`Ask` / `Accept edits` / `Auto` / `Full access`），**不是** `worker-start` 的参数。`worker-start --help` 里 "user's own setting for new agent tabs" 讲的是 **terminal / structured 启动方式**，与档位无关（v1.3.12 更正，此前误写）。

规则（违反即本工位失败）：

| 场景 | 动作 |
|---|---|
| 01–05 的 worker（访谈/验证/评审/产品/架构/施工计划）触发**任何**写类询问 | **一律 deny**，reason 写「该工位只读，请把结论写进 `RUN_DIR` 报告」 |
| 06 的 worker 触发**白名单路径之外**（含 `C:\vueprojects\*`、`~\orca\workspaces\*` 之外任何目录） | **一律 deny** |
| 06 的 worker 触发**非白名单分支**（master / origin/master / 白名单外的 develop 变体） | **一律 deny** |
| 06 的 worker 触发 **STAGE / PROD 库**写操作（本次未拿到用户明确授权） | **一律 deny** |
| 06 的 worker 触发白名单路径 + 白名单分支 + DEV 库写操作，且施工计划里有对应条目 | 可以 approve，但必须在报告里记「approve 了什么、依据哪条计划条目」 |

补充三条：

- **不许因为"它已经开始写了""拒了会卡住"就 approve**。卡住是正确结果：停手、向用户回报、等指令。
- `approve` 只在本次、本路径、已授权时才用；上次授权过不代表这次也行。
- **deny / approve 都要留痕**：谁、何时、拒了什么、理由一句。这是事后唯一能核对的痕迹，也是本节唯一能进报告的证据。

### 抓手 2：派工前后核对四元组（F-02）

Orca 会把 spec 内容**快照**进任务，磁盘改了不生效；所以"派出去的是哪份 spec、哪个工位、哪个目录"必须在**派工那一刻**用平台数据确认，不能靠 `--agent claude` 和 worker 自称的角色。

**所有命令统一带 `--environment local`**（含 `worker-read` / `worker-show` / `dispatch-show` / `gate-*` / `send`）。缺这个参数时命令会连到"默认环境"，多环境并存时读到的是另一台机器的 worker —— 这是 2026-12-09 发现的文档漏洞（旧版 `worker-read` 示例恰好漏了它）。

派工后**立刻**跑这两条，把返回原文贴进本轮汇报：

```bash
orca orchestration dispatch-show --environment local --task <taskId> --json
orca orchestration worker-show --environment local --dispatch <dispatchId> --json
```

核对四项，缺一项即停（不许"先跑起来再说"）：

| # | 核对项 | 期望 | 不符怎么办 |
|---|---|---|---|
| 1 | `taskId` | 属于本轮 `runId`，不是上一轮或别的 Run | 停手，重建任务 |
| 2 | `dispatchId` | 与后续 `worker-read --dispatch` 用的是同一个 | 停手，重新取 |
| 3 | worktree / folder | 等于工位表该工位那一行 | 停手，回报派到了哪 |
| 4 | spec 是否当前版 | 与磁盘上 `specs/0N-*.md` 当前 md5 一致 | 删任务重建（快照是旧的，改磁盘无效） |

**顺带一条硬要求**：`worker-read` 的 `<dispatch_id>` 不许从记忆或上一轮复制，必须是本次 `dispatch-show` / 派工返回里拿到的那个。

### 抓手 3：写前路径自检（06 独有，D-01 的落地动作）

06 开工第一件事（先于任何写操作、先于记回滚点之外的任何动作），在**准备写的那个绝对路径**里跑：

```bash
# 先按你的 shell 切目录（三者只选一，别混用）
cd /d C:\wxdl\<repo>              # cmd
Set-Location C:\wxdl\<repo>       # PowerShell
cd /c/wxdl/<repo>                 # Git Bash

# 三条断言（切完目录再跑，别在 cwd 里跑）
git rev-parse --show-toplevel     # 必须 = C:\wxdl\<repo>，不是 orca\workspaces\...
git rev-parse --abbrev-ref HEAD   # 必须 = 06 §二 白名单里该仓的分支
git status --short --untracked-files=all | head -5   # 能看到自己改的文件
```

> `cd /d` 只对 cmd 有效，在 PowerShell / Git Bash 里会直接报错——报错后**不要"顺手"就在 cwd 里往下跑**，那正是假绿灯的起点（F-01）。三条断言写成单行也一样可以：`Set-Location C:\wxdl\<repo>; git rev-parse --show-toplevel; git rev-parse --abbrev-ref HEAD`。

三个断言全过才允许写：① 路径 `= C:\wxdl\<repo>`；② 分支与白名单逐字一致；③ 该仓在施工计划 §1 的"本次改哪几个仓"里。任一不过 → 停手回报，不许"先改改看"。

写库前的同类自检：连的是 `mysql-dev-copy`（DEV）还是 `mysql-stage-rds`（STAGE），**按实际连接目标判，不按目录名猜**；STAGE 且本次没拿到用户明确授权 → 不写。

---

## 三、报告里必须写这三行（防"纸面合规"）

**禁止**写：已隔离 / 权限已收细 / 只读已验证 / 已限制写权限 / **deny 已就位**。

**必须**原样写这三行（键名固定，便于机读）：

```text
platform_permission_param: none            # worker-start 实测无权限参数（日期 <YYYY-MM-DD>）
guard_actions: deny=<n> approve=<n> available=<yes|no>   # 逐条理由见附录；available=no = 本会话无询问可拒
identity_check: task=<taskId> dispatch=<dispatchId> worktree=<folder:...> spec_md5=<前8位>
```

`available` 是 v1.3.12 新增的**实测变量**，不是恒定值：同一工位换一次派工，档位可能是 `ask` 也可能是 `full-access`（历史 118 个会话里 97 : 23）。它与 v1.3.10 删掉 `isolation` 的理由不冲突——那个字段由工位表唯一决定、永远 `not-achieved`，写它等于抄一遍常量；这个字段每次都要真去读会话记录才有值。

**为什么不再要求写 `isolation`（v1.3.10 删除）**：它的取值由工位表唯一决定 —— 05 / 06 共用 `dev-backend` + `folder:a89dd90b-…`，永远只能写 `not-achieved`，连点明的 bot / folder 都是恒定值。恒定输出没有判别力，只让每份报告多抄一行。**"读写未隔离"是既定事实，在本节写一次，不在每份报告里重复**：`worker-start` 无权限参数、`bot.json` 无工具白名单，05 与 06 在平台侧完全等价。若哪天真的给第 10 步建了独立写 bot + 独立 folder，先改本节事实，再恢复该字段。

真正的防虚报靠上面那条**禁止性条款**：不许写"已隔离 / 权限已收紧"，而不是靠 worker 自觉填一个恒定值。

---

## 四、05 与 06 身份几乎一样，靠什么区分（E-01）

两份 spec 的输入、工位、工作区都一样，只有红线相反。**能区分它们的只有三样，而且都不是 worker 的口头声明**：

| 区分手段 | 怎么做 | 什么时候失效 |
|---|---|---|
| spec 摘要 | `dispatch-show` 里带的 spec 与磁盘 md5 比对 | 派错任务后改磁盘 → 永远不一致，只能删任务重建 |
| 任务名 / taskId | 工位表里"实施（后端）"是独立任务，taskId 不同 | 派错操作时失效，靠四元组核对发现 |
| 交付物结论 | `IMPL_DONE`（06）vs `PLAN_READY`（05） | 只能**事后**识别，不能事前拦 |

⇒ **结论：marker 验身份只能事后识别部分错派，不能证明"当前这个 dispatch 有没有写权限"。** 所以：

1. 05 报告必须写「本次无写操作」的可核对证据：`git status --short`（含未跟踪，`git status --short --untracked-files=all`）的开工与收工差值、00-governance.md 的实际内容差异检测结果，以及 `guard_actions: deny=<n> approve=0 available=<yes|no>`。
2. 06 报告必须写抓手 3 的三条断言原文 + `guard_actions` 计数；`available=no` 时还要写清"没有询问可拒，本工位只有事后核对可用"，并附开工/收工两次 `git status` 快照的逐字比对结果。
3. 谁都不许用"我被要求只读"这句话当证据。

---

## 五、STAGE / PROD 的写权限（与 06 §三 同源，不另立规矩）

| 环境 | 写代码 / 配置 | 写库 | 回退 | 需要用户授权 |
|---|---|---|---|---|
| DEV | 允许（白名单分支） | 允许（MCP `mysql-dev-copy` 指向的库） | 允许 | 不需要 |
| STAGE | 先问、授权后动 | 先问、授权后动 | 先问、授权后动 | **每次都要明确授权** |
| PROD | **禁止一切写** | **禁止一切写** | **禁止一切写** | 禁止（问了也不写） |

授权口径：用户说"可以"必须能对上**本次、本操作、本目标**三样；对不上就当作没授权。
