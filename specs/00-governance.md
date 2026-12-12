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
  "permission_evidence": "<实际工位身份、受限写路径和拒绝记录的引用>",
  "components": {"<组件ID>": "repo-baseline.md"},
  "artifacts": {"plan.md": "<SHA-256>", "task.md": "<SHA-256>", "repo-baseline.md": "<SHA-256>"}
}
```
3. 主控在第 9.5 步完成原有双源确认后，从已审核文件计算 governance.json 原始字节 SHA-256 并固定在派工参数中。撤销、换版本或改范围时取消旧派工并通知 Worker。主控和 Worker 在第 10 步实施前运行上面的命令，将 phase 改为 implementation，附加 `--req-id "<REQ-ID>" --binding-sha256 "<64位>" --policy-config "<已验证的digital-twin仓库>/config/sources.json"`。先运行该仓 validate.py --mode live，完成其要求的人工复核。校验失败、Plan/规则/基线变化、审批已撤销或身份不明均 HOLD，重新确认后派工。
4. 文件校验成功只证明输入身份。主控与 Worker 仍须对照当前可撤回的授权和真实平台闸门，确认写权限受实际沙箱/ACL/MCP 限制，超范围操作有拒绝证据；仅有 full-access 或文档约束时停在只读。数据库操作与代码范围分开授权，PROD 禁写，STAGE 逐次确认。工位恢复、中断、身份变化及任何写入前复查本次授权；受保护文件变化立即暂停。执行后主控独立复核，再由用户决定提交、上线及关闭。Orca 状态不得代写 task.md。
5. myself 可选。需求演示与架构确认分别复用已有产物和闸门，若项目要求 HTML 演示及团队确认，应将实际证据连到原事项。Worker 仅提交记忆候选，按 myself 自有规则汇总。
