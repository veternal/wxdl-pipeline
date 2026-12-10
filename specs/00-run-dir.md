# 00-run-dir.md — 产物目录约定（RUN_DIR，单一来源，v1.3.8）

> **本文件是「产物写到哪里」的唯一出处。** 各 spec 只引用，不重复定义。
> 一句话：**技能目录只放定义，产物一律写 `RUN_DIR`。**
> **路径基准**：spec 与机制卡里出现的 `specs/xx.md`，一律指 **wxdl-pipeline 技能目录下的同名文件**（与派出给你的 spec 同目录：`C:\Users\cheng.qun\.agents\skills\wxdl-pipeline\specs\` 或对应 bot 副本 `<bot>\skills\wxdl-pipeline\specs\`），**不是 cwd（三仓之一）下的 `specs/`**。找不到就停手回报，不要去别处搜或自己造。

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
    README.md                    ← 本 Run 产物索引，并声明「报告内 specs/x.md 相对引用指本目录」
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

## 五、一次 Run 一个目录，不覆盖

- 换需求 = **新建 Run 目录**（日期-slug）→ 写 `run.json`（`run_id` 可先填 `pending`；`requirement_revision` 填 `rev0`；`requirement_digest` 按 §三 算法算）→ 更新 `CURRENT`（单行写目录名）→ 写 `00-requirement.md` → `run-create` 后把真 `run_id` 回填 `run.json` → 重建任务。不是覆盖旧目录。
- 每份报告文件名带轮次（`-r1`/`-r2`/`-r3`）或阶段固定名，同阶段重跑不覆盖上一轮。
- 后端与前端并行出施工计划时各写各的文件（`-backend` / `-frontend` 后缀），**不许写同一个文件名**——两个 worker 并行，同名会互相覆盖。

## 六、历史报告里的相对引用

v1.3.0 之前的报告正文里写着 `specs/01-verification-report.md` 这类相对路径，迁移后这些路径指向变了。**不改写报告正文**（产物是交付物，改正文等于篡改），改由每个 Run 目录的 `README.md` 统一声明：**报告内所有 `specs/x.md` 相对引用，均指本 Run 目录下的同名文件**。
