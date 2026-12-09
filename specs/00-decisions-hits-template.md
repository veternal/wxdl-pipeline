# 00-decisions-hits-template.md — DECISIONS 命中卡模板（每次需求复制到 RUN_DIR 填写）

> **这是模板，不是数据。** 第 0 步访谈时把本文件复制到 `RUN_DIR/00-decisions-hits.md` 并填写；技能目录里**不再保存任何一次需求的命中数据**。
> `C:\wxdl\DECISIONS.md` 有 1889 行，**禁止通读**。用本次需求关键词一次性全文检索，只把命中条目落盘；第 1–6 阶段只读 `RUN_DIR/00-decisions-hits.md`，不重复检索原文。
> 关键词从 `RUN_DIR/00-requirement.md` 取（raw_text 与追加定案都算），不用固定词表。换需求必须重写，不改本模板。

## 元信息

| 字段 | 值 |
|---|---|
| requirement_digest | `<00-requirement.md 规范化全文 sha256 前 8 位，算法见 00-run-dir.md §三>` |
| requirement_revision | `<rev N>` |
| 检索关键词 | `<逗号分隔，来自本次需求>` |
| 检索时间 | `<YYYY-MM-DD HH:MM>` |
| 命中数 | `<N>` |
| 原文 | `C:\wxdl\DECISIONS.md`（1889 行，不通读） |

## 命中条目

| # | 行号 | 决策标题 | 原文摘录（1–3 句） | 落地状态 | 与本需求关系 | 出处 |
|---|---|---|---|---|---|---|
| 1 | | | | 已落地 / 未落地 / 冲突 | 继承 / 冲突 / 无关 | DECISIONS.md:L\<line\> |

## 处理规则

1. **已有决策** → 直接继承，作为 ⚪ 已知项，不当开放问题重复问用户。
2. **与本需求冲突** → 显式列出，作为 🔴 阻塞问题抛用户裁决，不静默忽略。
3. **无命中** → 写"无命中"，不要编造；不因此跳过决策日志检查这一步。
4. **本卡是一次性产物**：每次需求复制本模板到 `RUN_DIR/00-decisions-hits.md` 重写，并填 `requirement_digest` + `requirement_revision`；下游发现任一对不上，立即停手回报，不拿旧卡办新事。需求改口径（revision +1）后本卡**必须重检索一次**，因为新口径的关键词与命中的决策条目会变。
