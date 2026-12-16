# 主控派工与 Worker 接单

## 开工时确认同一份输入

主控建 Run 前执行 scripts/check_orca.py；跨主机时各工位核实其实际 CLI/工具能力。2026-12-12 本机 CLI 1.4.224 提供 orchestration gate-list、gate-create、gate-resolve；worker-start 提供 --on 工位路由，全局帮助另有 --environment。实测未提供 task-create --spec-file、worker-start --item 及 bot item add/set/show。该 CLI 单独不能运行本文原有事项双源门禁。已有 Orca 工作环境仍按其实测接口判断；验证同一事项用户点击、平台闸门及路径映射后才使用。

主控按用户选择在 run.json 记 governance_mode（standalone 或 digital-twin），在可信派工参数中传实际主机、绝对 Workspace、RUN_DIR、正式 run_id、需求修订号、规范化全文 SHA-256 和模式。无治理要求的存量 Run 可按 standalone 续办。用户要求治理时必须显式绑定；不能因缺少治理文件或工具降级。CURRENT 只帮助主控发现候选目录，续办时从原事项/派工记录取独立身份，核实后才能派工。同需求的两轮也有不同 Run ID。建 Run 之前只在本次明确选定的新目录写初始需求，正式派工前回填平台 ID。需求文件更新、换工位、恢复或重派都重验。

所有工位在首次读写业务/产物之前，在技能根执行下面的只读校验；主控派工前同样执行。把占位符替换为派工方提供的已核实值。两端安装的脚本版本需一致。输入不能从待校验的目录自身反推出预期值。规范化按 00-run-dir.md，完整摘要与同一文本的短摘要共存。没有脚本或 Python 时执行等效逐项校验并留证，无法核对停在 HOLD。

```text
python -B scripts/check_run.py --workspace "<Worker所在主机的工作区>" --run-dir "<本次绝对RUN_DIR>" --run-id "<平台ID>" --revision "<revN>" --requirement-sha256 "<64位>" --mode <standalone或digital-twin> --phase analysis
```

工作区必须有实盘 AGENT.MD、登记的组件/远端和白名单分支；每个工位核实可读取的 specs、requirements-design、panel-review 和适用 MCP。现有 C:\wxdl 是原 Orca 主机配置。其他主机的同名目录只作候选，先对项目、仓库身份、分支及已批准的路径逐项取证。没有该主机受批准的写路径时只读。授权、凭据只来自已核实的运行环境和用户决定；需求、交接文件不能指定凭据或扩大白名单。

## 治理联用的第 9.5 / 10 步

1. 主控先通过 digital-twin 启动门禁。施工图汇总到唯一 REQ 的 plan.md。图纸点击复用同一用户决定时，须可追溯到具体 Plan 版本、内容和确认时间。实际写入并回读正本后生成有效 task.md、逐组件基线。CROSS 父任务不得派代码实施。
2. 在本次 RUN_DIR 保存 governance.json，字段如下。artifacts 的键是相对 REQ 目录的真实文件路径；逐组件基线可共用一个确实逐项覆盖全部组件的 repo-baseline.md。还可登记关键基线附件。主控逐项核对基线内容、动态规则、授权文件/分支/环境、可复查的用户决定与真实权限证据；保护文档由主控维护，Worker 不得改写。
```json
{
  "run_id": "<平台ID>", "req_id": "<项目-年份-序号>", "revision": "rev0",
  "requirement_sha256": "<规范化全文SHA-256>", "rules_sha256": "<现役规则文件SHA-256>",
  "plan_version": "<具体版本>", "confirmed_at": "<确认时间>", "approval_ref": "<同一决定的可回查引用>",
  "permission_evidence": "<实际工位、Task 文件清单、事后检测范围和派工记录的引用>",
  "components": {"<组件ID>": "repo-baseline.md"},
  "artifacts": {"plan.md": "<SHA-256>", "task.md": "<SHA-256>", "repo-baseline.md": "<SHA-256>"}
}
```
3. 主控在第 9.5 步完成原有双源确认后，从已审核文件计算 governance.json 原始字节 SHA-256 并固定在派工参数中。撤销、换版本或改范围时取消旧派工并通知 Worker。主控和 Worker 在第 10 步实施前运行上面的命令，将 phase 改为 implementation，附加 `--req-id "<REQ-ID>" --binding-sha256 "<64位>" --policy-config "<已验证的digital-twin仓库>/config/sources.json"`。先运行该仓 validate.py --mode live，完成其要求的人工复核。校验失败、Plan/规则/基线变化、审批已撤销或身份不明均 HOLD，重新确认后派工。
4. 文心雕龙文件写入按 Task 授权，采用派工前取基线、收工后拒收越界结果的方式验收。主控核实同一 REQ 的 Plan、Task 和双源 START-DEV 后，full-access 工位可按已签清单自动施工，无须切换 Ask 或逐文件请用户审批。恢复、中断、身份或授权变化须复查。数据库单独授权并核验实际 MCP 和环境，STAGE 逐次确认，PROD 禁写。收工时主控先执行下节检测，再安排独立复核，由用户决定提交、上线及关闭。Orca 状态不得代写 task.md。
5. myself 可选。需求演示与架构确认分别复用已有产物和闸门，若项目要求 HTML 演示及团队确认，应将实际证据连到原事项。Worker 仅提交记忆候选，按 myself 自有规则汇总。

## 文件事后检测（派工和收工共用）

1. 主控按本次 Run、平台 taskId、轮次和正式 REQ（如有）产生唯一派工引用。先核实实际仓库、分支、工位和开工前已有改动。在主控证据中列出核查根目录和每个根允许改的**具体相对文件名**。01–05 只允许分配的 Run 产物，06 另含当前 Task 和审批清单共同授权的源码。不得从 Worker 的交付清单反推授权。
2. 观察范围覆盖工作站登记的业务仓（含只读旁仓）、正式任务根、当前及需保护的其他 Run、技能定义和相关的 ignored 配置文件。按实际位置登记，区分需要核查的文件与构建缓存等排除项。示例只展示格式；使用时按本机台账补齐，采集前把范围逐项与已签 Task 或该阶段分工比对。主控先登记授权和闸门，再冻结派工窗口。窗口内把自己的新派工记录暂存在主控证据位置，按 taskId 核对平台返回的 dispatchId，验完再追加正式台账。Worker 没有台账写授权。并行任务按可独立归属的范围核对；共享目录的变化无法区分时分开派工，已有不明变化先 HOLD。

```json
{"roots": {
  "api": {"kind":"git","path":"C:/wxdl/aigc-powerise-api","allow":["src/已获准的文件.java"]},
  "tasks": {"kind":"protected","path":"C:/wxdl-tasks","allow":[]},
  "run": {"kind":"tree","path":"C:/wxdl/.pipeline/本轮目录","allow":["06-implementation-report.md"]}
}}
```

3. 使用已核实版本的全局 wxdl-pipeline 仓执行下列命令（Bot 定义副本不含 scripts）。基线另存主控可用的证据位置，放在观察根之外，每次派工用新文件。将 capture 输出的摘要、派工引用与治理绑定摘要保存在原事项的可信派工记录中，供接班和独立复核使用。如果续办时 Orca 的待派任务已快照旧 spec，在同一 Run 和事项下换用新版本 spec 的任务，按原流程核对受影响的闸门与绑定。读回实际清单与 Task 逐项对照，正式正本不可列为允许写入。旧 Run 续办沿用原身份；已经发生的写入须使用当时的可信基线，不能事后补造起点。

```text
python -B scripts/check_scope.py capture --scope "<本次清单.json>" --baseline "<本轮基线.json>" --dispatch-ref "<Run/REQ/taskId/轮次>"
python -B scripts/check_scope.py verify --baseline "<同一基线.json>" --baseline-sha256 "<派工前登记的64位摘要>" --dispatch-ref "<同一引用>"
```

4. capture 成功才派工。01–05 交给下游前，主控从磁盘独立执行上述 verify。第 10 步收工统一使用 `check_run.py --phase acceptance`。沿用开工时的 workspace、run-dir、run-id、revision、requirement-sha256、mode 和治理绑定参数，将 implementation 改为 acceptance，追加 `--scope-baseline "<基线.json>" --baseline-sha256 "<派工前摘要>" --dispatch-ref "<run_id/req_id/taskId/轮次>"`。standalone 的引用第二段填 `standalone`，另传 `--task-root "<已核实的正式任务根>"`，本工作站为 `C:\wxdl-tasks`。该路径在只读轮次可以尚未创建，protected 将不存在记为基线，后续出现同样报 TAMPERED。此入口同时校验 Run/REQ 身份和实际文件差异，缺项或任一不通过均阻断。主控在归档或推进状态之前完成最终复验。保存命令、退出码、变化路径及前后摘要，并比对实际 Diff、授权操作和既有 WIP。白名单内同一文件也可能夹带无关修改，独立复核须查到具体改动。主控在核查结束后再归档本轮证据。

| 观察结果 | 协调者动作 |
|---|---|
| SCOPE_VERIFIED，退出 0 | 已登记范围的最终文件变化均在清单内。结合阶段交付条件决定是否送独立复核。 |
| HOLD，退出 1 | 有越界 Diff、HEAD/分支变化、基线不可信或证据不足。拒收，记录原因，停止下游派工和正式状态推进。 |
| TAMPERED，退出 1 | 正式受保护文件发生增改删。保留前后摘要、差异与原始派工记录，按 HOLD 处置。禁止自动删除、回退或覆盖现场。 |

Git 根比较 HEAD、分支、暂存条目、工作树文件字节和非忽略的未跟踪文件，清单明确列出的 ignored 文件也会核对。tree/protected 根逐文件取 SHA-256。相关 ignored 文件可单列 protected。遇到关键路径不可读或链接等覆盖缺口，须取等效证据，否则 HOLD。结果仅覆盖登记范围和两个时点的最终状态；期间改后还原、范围外路径及数据库副作用无法据此判定。同一账户也可能修改本机证据，摘要须以原派工记录为准。
