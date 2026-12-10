# 00-run-dir.md — 产物目录约定（RUN_DIR，单一来源，v1.3.8）

> **本文件是「产物写到哪里」的唯一出处。** 各 spec 只引用，不重复定义。
> 一句话：**技能目录只放定义，产物一律写 `RUN_DIR`。**
> **路径基准**：spec 与机制卡里出现的 `specs/xx.md`，一律指 **wxdl-pipeline 技能目录下的同名文件**（与派出给你的 spec 同目录：`C:\Users\cheng.qun\.agents\skills\wxdl-pipeline\specs\` 或对应 bot 副本 `<bot>\skills\wxdl-pipeline\specs\`），**不是 cwd（三仓之一）下的 `specs/`**。找不到就停手回报，不要去别处搜或自己造。
> **`specs/` 是只读定义，永远不是产物落盘位置（v1.3.16）**：本技能要求你产出的一堆 `.md`（报告、精简版、计划、清单）**只有 `RUN_DIR` 一个去处**。哪怕文件名长得像 `specs/` 里的东西（`04b-architecture-lean-execution.md`、`05-development-plan-backend.md`），也只写 `RUN_DIR`。看到 `specs/` 前缀 = 只读引用，看见"产出/写到/交付"字样 = `RUN_DIR`。

## 一、定义与产物必须分离

| 类型 | 放哪 | 内容 | 会被提交到 GitHub 吗 |
|---|---|---|---|
| **定义** | `C:\Users\cheng.qun\.agents\skills\wxdl-pipeline\`（以及 18 份 bot 副本） | `SKILL.md`、`README.md`、`specs/00-*.md` 机制卡、`specs/0N-*.md` worker 说明书 | 是（这就是技能包本身） |
| **产物** | `RUN_DIR`（`C:\wxdl\.pipeline\<run-dir-name>\`） | 本轮需求、访谈、命中卡、01–06 各阶段报告、HANDOFF 卡 | 否，永不提交 |

v1.3.0 之前两者混在同一个 `specs/` 目录里，造成三个问题：18 份副本各带一份别人的产物（约 620KB×18）、多个 bot 在同一目录写报告导致副本分叉、换需求时新旧产物串用。分离后这三个问题结构性消失。

## 二、目录结构

```
C:\wxdl\.pipeline\
  CURRENT                        ← 单行文本，当前 Run 的目录名（无换行、无引号）
  <YYYY-MM-DD>-<slug>\           ← 一次 Run 一个目录
    run.json                     ← run_id（可先填 pending，run-create 后回填）/ item_number（第 1.5 步建的主事项号）/ requirement_digest / requirement_revision / objective / artifacts
    README.md                    ← 本 Run 产物索引，并按 §六 的两条口径声明引用基准（引定义→技能目录、引产物→RUN_DIR 绝对路径）
    00-requirement.md            ← 需求原话（raw_text）
    00-interview.md              ← S0 访谈记录
    00-decisions-hits.md         ← DECISIONS 命中卡（由 00-decisions-hits-template.md 复制填写）
    00-dispatch-log.md           ← 派工台账（append-only：dispatch_id / task / 工位 / 派工时间 / 参考时长 / 状态 / 收口时间）
    00-gate-log.md               ← **四道人工闸门的唯一台账**（append-only，一行一道：闸门序号 / **item 号** / gate_id / 装闸时间 / 锚定 task / 问题 / 选项 / resolution / 用户原话 / 点击时间）。S0 访谈后、评审 GO 后、架构后、开工前都写这里，不再散落在各阶段产物里。item 列是 v1.3.15 加的：同一道闸门有平台和事项两个入口，缺一列事后对不上账
    01-verification-report-r<N>.md
    02-review-report-r<N>.md
    03-product-analysis-report.md
    04-architecture-design.md
    04b-architecture-lean-execution.md
    05-development-plan-backend.md
    05-development-plan-frontend.md
    05-approval-checklist.md     ← 第 9.5 步汇合产出，第 10 步的开工凭据
    05-rollback-points.md        ← 回滚点六样的正文部分
    05-rollback-points\<repo>.patch  ← 每仓一份 `git diff HEAD` 全量 patch
    06-implementation-report.md
    06-baseline-test-failures.md         ← 后端测试基线（动手改之前采）
    06-baseline-test-failures-frontend.md ← 前端测试基线
```

`C:\wxdl` 是七个仓库的共同父目录、**不是 git 仓**，所以产物不会被误提交；`AGENT.MD`、`DECISIONS.md` 也在这一层。

## 三、RUN_DIR 怎么解析（worker 首步必做，不许猜）

`RUN_DIR` 是相对定位，不写死绝对路径——换 Run 不用改任何 spec。

1. 读 `C:\wxdl\.pipeline\CURRENT`，取第一行非空文本作为 `<run-dir-name>`；`RUN_DIR = C:\wxdl\.pipeline\<run-dir-name>`。
2. 读 `RUN_DIR\run.json`，**校验两样，都要对**：

   | 字段 | 怎么算 | 防的是 |
   |---|---|---|
   | `requirement_revision` | 取 `RUN_DIR\00-requirement.md`「修订登记」表最后一行 `rev<N>`；无该表按 `rev0` | **旧口径办新事**（用户改了目标但下游还在跑旧结论） |
   | `requirement_digest` | `sha256(规范化后的 00-requirement.md 全文)` 前 8 位 | **串需求**（目录与本轮需求不是一份） |

3. 三项全部成立才开工：CURRENT 存在且非空、RUN_DIR 存在、**digest 与 revision 都对得上**。
4. **任一项不成立 → 停手回报，不自己找目录、不自己新建、不退回技能目录写产物。** 具体报什么：
   - CURRENT 不存在或为空 → 「未指定当前 Run，请先建 Run 目录并写入 CURRENT」
   - RUN_DIR 不存在 → 「CURRENT 指向 `<name>` 但目录不存在」
   - `run.json` 缺失 → 「Run 目录缺 run.json，无法校验是否串需求」
   - digest 不符 → 「Run 目录与本轮需求不是同一份（digest `<手上>` vs `<目录>`），疑似串需求」
   - revision 不符 → 「手上口径是 `<rev X>`，目录登记是 `<rev Y>`，**疑似用旧口径办新事**，请确认改跑哪几步」

### digest 的精确算法（唯一口径，别自己发明）

```text
输入 = RUN_DIR/00-requirement.md 的完整文件内容
规范化 = 去掉 UTF-8 BOM → 把所有 \r\n 和 \r 换成 \n → 删除每行行尾空白 → 文件末尾补一个 \n
digest = sha256(规范化结果) 的十六进制前 8 位，写成 sha256:xxxxxxxx
```

**覆盖范围是整个文件**，包括 `## 需求原话（raw_text）` 与其后的所有 `## 追加 / 勘误 / 修订 / 最终基线` 小节——**只覆盖 raw_text 是不够的**：实测有 Run 把最终基线写在文件第 132 行，而 raw_text 在前 20 行内，"减少录入次数 → 减数据行"这类改口径对 raw_text 前 60 字毫无影响。

### 修订怎么登记（append-only，永不改写 raw_text）

用户改口径、追加约束、勘误时：

1. 在 `00-requirement.md` **末尾**追加 `## 修订 rev<N>（<时间> / <触发>）` 小节，写清覆盖了哪条、现在以什么为准。
2. 在文件头「修订登记」表加一行（`rev / 时间 / 触发原话 / 覆盖了什么`）。
3. 更新 `run.json`：`requirement_revision = rev<N>`，`requirement_digest` 按上面算法重算，并把这次变更记进 `run.json` 的 `revisions[]`。
4. 修订后**之前所有 GO / 已确认结论一律作废**，必须重新向用户确认影响哪几步。

### 旧字段兼容

v1.3.8 之前 `run.json` 用的是 `requirement_fingerprint`（`raw_text` 前 60 字 + sha256 前 8 位）。该字段**保留只读、不再参与校验**（存量 Run 里还有）。读到只有 `requirement_fingerprint` 的 Run 时：按旧口径校验"raw_text 没换"，同时在报告里标 `run_json: legacy-fingerprint`，并提示用户"该 Run 未登记修订，无法区分是否改过口径"。

## 四、写产物是本职，不需要额外授权

各 bot 的 `SOUL.md` 末尾有兜底条款「在你明确允许前，我只读不写、不改动任何外部系统」。**写 `RUN_DIR` 是你的本职交付动作，不受该条款限制**，不需要每次回来问用户能不能写。但边界仍然严格：

- 只写 `RUN_DIR` 内的报告文件；不改 `RUN_DIR` 之外的任何东西。
- 除第 10 步（实施）按白名单写三个代码仓之外，其他阶段一律不写代码仓、不写库、不碰 prod。
- 第 10 步写代码仓的权限仍按 `06-implementation.md` 的 DEV/STAGE/PROD 分级，与本节无关。

### 四.1 落盘三步硬闸（v1.3.16，每次写产物都要走完，不是建议）

**为什么要有这一步**：v1.3.15 及之前只在文档里写「不要写到技能目录」，**没有任何一步真去核对路径**。实测结果是 2026-12-09 那轮架构师把 `04b-architecture-lean-execution.md` **真写进了** `C:\Users\cheng.qun\.agents\skills\wxdl-pipeline\specs\`（Write 返回 `File created successfully at: …skills\wxdl-pipeline\specs\04b-architecture-lean-execution.md`），并在交付消息里把那个错误路径报给 owner。同一天还有多个会话把产物写进 `~\orca\bots\dev-architect\skills\wxdl-pipeline\specs\`。软提醒拦不住，所以改成三步机械动作。

**第 1 步：把 `RUN_DIR` 解析成绝对路径并打印出来**（不许只在脑子里算）

```bash
# Bash
RUN_DIR="C:/wxdl/.pipeline/$(head -1 C:/wxdl/.pipeline/CURRENT | tr -d '\r')"
test -d "$RUN_DIR" && echo "RUN_DIR=$RUN_DIR" || echo "RUN_DIR 不存在，停手"
```
```powershell
# PowerShell
$runDir = "C:\wxdl\.pipeline\" + (Get-Content C:\wxdl\.pipeline\CURRENT -TotalCount 1).Trim()
if (Test-Path $runDir) { "RUN_DIR=$runDir" } else { "RUN_DIR 不存在，停手" }
```

**报告正文第一行、交付消息第一条路径，都必须是这条命令的输出原文**，不许手打、不许拼接、不许省略成 `specs/xxx.md`。

**第 2 步：写之前断言目标路径以它开头**（不满足就**不写**，停手回报）

```bash
case "$TARGET" in "$RUN_DIR"/*) : ;; *) echo "拒绝写入：$TARGET 不在 $RUN_DIR 内"; exit 1 ;; esac
```
```powershell
if (-not $target.StartsWith($runDir, 'OrdinalIgnoreCase')) { "拒绝写入：$target 不在 $runDir 内"; exit 1 }
```

**第 3 步：写完立刻 `ls` 复核，并反向断言技能目录里没有这个文件**

```bash
ls -la "$RUN_DIR" | grep -F "<你的文件名>"
ls "$HOME/.agents/skills/wxdl-pipeline/specs/<你的文件名>" 2>/dev/null && echo "违规：技能目录出现产物"
```
```powershell
Get-ChildItem $runDir -Filter "<你的文件名>" | Select-Object Name, Length, LastWriteTime
Get-ChildItem "$env:USERPROFILE\.agents\skills\wxdl-pipeline\specs" -Filter "<你的文件名>" -ErrorAction SilentlyContinue
```

**交付消息里的路径只能来自第 3 步的输出**（含文件大小与时间）。三样对不上（路径不对 / 大小 0 / 技能目录里有同名文件）→ 视为**未交付**，自己重写一遍再报。

### 四.2 违规怎么判、怎么处置（协调者执行）

| 现象 | 判定 | 处置 |
|---|---|---|
| worker 的 `filesModified` 里有路径**不以 `RUN_DIR` 开头** | **交付无效**（不管内容多好） | ① 把内容从错误位置**拷回 `RUN_DIR`**；② **删除**错误位置的产物（技能目录/副本目录都是只读定义区，必须恢复原状）；③ 台账写一行违规记录；④ 让同一个 worker 按四.1 重交一次交付说明（不必重跑分析） |
| `RUN_DIR` 里该有的文件**没有**，但 worker 说"已交付" | 未交付 | 按「派出去之后」表的 `done` 分支处理：先 `worker-read` 取真实输出，再判断是路径错还是根本没写 |
| 技能目录/副本里出现任何非定义文件（报告、需求、计划、`.patch`） | **污染定义区** | 立即删除；`git status` 复核仓库干净；记进 `DECISIONS.md` 的教训（若重复发生） |
| 协调者自己把产物写到 `RUN_DIR` 之外 | 同上 | 同上。**协调者不豁免这条**——它写的最多（需求、访谈、台账、清单） |

## 五、一次 Run 一个目录，不覆盖

- 换需求 = **新建 Run 目录**（日期-slug）→ 写 `run.json`（`run_id` 可先填 `pending`；`requirement_revision` 填 `rev0`；`requirement_digest` 按 §三 算法算）→ 更新 `CURRENT`（单行写目录名）→ 写 `00-requirement.md` → `run-create` 后把真 `run_id` 回填 `run.json` → 重建任务。不是覆盖旧目录。
- 每份报告文件名带轮次（`-r1`/`-r2`/`-r3`）或阶段固定名，同阶段重跑不覆盖上一轮。
- 后端与前端并行出施工计划时各写各的文件（`-backend` / `-frontend` 后缀），**不许写同一个文件名**——两个 worker 并行，同名会互相覆盖。

## 六、`specs/` 只有一个含义（v1.3.16 统一口径，之前这里是矛盾的）

v1.3.15 及之前本节写的是「报告内所有 `specs/x.md` 相对引用，均指**本 Run 目录**下的同名文件」，而 `SKILL.md` 开头写的是「全篇所有 `specs/xx.md` 都相对**技能根目录**」。**同一句话有两个定义，就是 04b 事故的直接入口**：worker 看到"产出 `04b-architecture-lean-execution.md`"、"`specs/` 也能落脚"，就把文件写进了定义区。

现在只有一条口径，`README.md` 必须照下面两种句式之一写，不许再自造第三种：

1. **引定义**（`specs/00-conventions.md`、`specs/04-architecture-worker.md` 这类）：指 **wxdl-pipeline 技能目录** `C:\Users\cheng.qun\.agents\skills\wxdl-pipeline\specs\`（或 bot 副本同名文件）。**只读**。
2. **引产物**（`00-requirement.md`、`04b-architecture-lean-execution.md`、`05-approval-checklist.md` 这类）：一律写成 `RUN_DIR/<文件名>` 或**绝对路径** `C:\wxdl\.pipeline\<run-dir>\<文件名>`。**永远不带 `specs/` 前缀**。

历史报告正文里的旧相对路径**不改写**（产物是交付物，改正文等于篡改），由本 Run 的 `README.md` 用上面第 1 条句式声明"旧报告里的 `specs/x.md` 指技能目录"即可；**新写的任何东西不许再用那种写法**。
