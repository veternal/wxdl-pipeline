#!/usr/bin/env bash
# sync-skill.sh — 把 wxdl-pipeline 技能定义从仓库同步到全局安装点与各 bot 副本。
#
# 为什么要有它：技能的定义源是 git 仓库，但 worker 读的是散落在
#   ~/.agents/skills/wxdl-pipeline/
#   ~/.orca/bots/<bot>/skills/wxdl-pipeline/
#   ~/.orca/bots/<bot>/.agents/skills/wxdl-pipeline/
#   ~/.orca/bots/<bot>/.claude/skills/wxdl-pipeline/
# 的**实体副本**（不能软链）。发一次版要手工拷 20 处，漏一处就出现"有的 bot 还按旧规则干活"。
# 本脚本把「改完仓库 → 同步全部副本 → 核对 → 提示重启 Orca」收敛成一条命令。
#
# 用法（Git Bash on Windows）：
#   bash tools/sync-skill.sh              # 同步全部副本，逐条核对
#   bash tools/sync-skill.sh --check      # 只核对不改，有差异退出码 1（审计用）
#   bash tools/sync-skill.sh --prune      # 同步，并删掉副本里的多余文件（清残留产物）
#   bash tools/sync-skill.sh --bot dev-test-automation   # 该 bot 还没有副本时，建三处副本再同步
#   bash tools/sync-skill.sh --repo /c/workspace/wxdl-pipeline-repo --check   # 指定源仓库
#
# 可覆盖的环境变量（默认值在 Windows Git Bash 下即为真实路径）：
#   WXDL_REPO       默认 = 本脚本上一级目录
#   WXDL_AGENT_HOME 默认 = $HOME/.agents/skills
#   WXDL_ORCA_BOTS  默认 = $HOME/.orca/bots
#
# 只同步 SKILL.md / README.md / specs/*.md 三类定义文件；仓库里其他东西（含本脚本、.gitignore）
# 一律不进副本——副本里出现产物或工具本身就是 v1.3.16 那类污染。

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="${WXDL_REPO:-$(cd "$SCRIPT_DIR/.." && pwd)}"
AGENT_HOME="${WXDL_AGENT_HOME:-$HOME/.agents/skills}"
ORCA_BOTS="${WXDL_ORCA_BOTS:-$HOME/.orca/bots}"

MODE="sync"; PRUNE=0; EXTRA_BOTS=""
while [ $# -gt 0 ]; do
  case "$1" in
    -c|--check) MODE="check" ;;
    -p|--prune) PRUNE=1 ;;
    --repo) REPO="${2:?--repo 需要路径}"; shift ;;
    --agent-home) AGENT_HOME="${2:?}"; shift ;;
    --orca-bots) ORCA_BOTS="${2:?}"; shift ;;
    --bot) EXTRA_BOTS="${EXTRA_BOTS}${EXTRA_BOTS:+,}${2:?--bot 需要名字}"; shift ;;
    -h|--help) sed -n '2,30p' "${BASH_SOURCE[0]}"; exit 0 ;;
    *) echo "未知参数：$1（用 --help 看用法）" >&2; exit 2 ;;
  esac
  shift
done

SKILL_NAME="wxdl-pipeline"
SUBS="skills .agents/skills .claude/skills"

# ---------- 源文件清单（唯一的真源） ----------
[ -f "$REPO/SKILL.md" ] || { echo "✗ 源仓库不对：$REPO 下没有 SKILL.md" >&2; exit 2; }
[ -d "$REPO/specs" ]    || { echo "✗ 源仓库不对：$REPO 下没有 specs/" >&2; exit 2; }
SRC_FILES=("SKILL.md" "README.md")
while IFS= read -r f; do SRC_FILES+=("specs/$f"); done < <(cd "$REPO/specs" && ls -1 *.md)

echo "源仓库      : $REPO"
echo "全局安装点  : $AGENT_HOME/$SKILL_NAME"
echo "bot 副本根  : $ORCA_BOTS"
echo "同步文件    : ${#SRC_FILES[@]} 个（SKILL.md + README.md + specs/*.md）"
[ "$MODE" = "check" ] && echo "模式        : 只核对（--check）" || echo "模式        : 同步$([ $PRUNE -eq 1 ] && echo ' + 清理多余文件（--prune）')"
echo

# ---------- 收集目标 ----------
TARGETS=()
[ -d "$AGENT_HOME/$SKILL_NAME" ] && TARGETS+=("$AGENT_HOME/$SKILL_NAME")

if [ -n "$EXTRA_BOTS" ]; then
  IFS=',' read -r -a _bots <<< "$EXTRA_BOTS"
  for b in "${_bots[@]}"; do
    for s in $SUBS; do
      mkdir -p "$ORCA_BOTS/$b/$s/$SKILL_NAME"
      echo "＋ 新建副本目录：$ORCA_BOTS/$b/$s/$SKILL_NAME"
    done
  done
fi

if [ -d "$ORCA_BOTS" ]; then
  for botdir in "$ORCA_BOTS"/*/; do
    [ -d "$botdir" ] || continue
    for s in $SUBS; do
      [ -d "$botdir$s/$SKILL_NAME" ] && TARGETS+=("$botdir$s/$SKILL_NAME")
    done
  done
fi

TOTAL=${#TARGETS[@]}
if [ "$TOTAL" -eq 0 ]; then
  echo "✗ 一个目标都没找到——检查 $AGENT_HOME 与 $ORCA_BOTS 是否存在" >&2
  exit 2
fi
echo "找到 $TOTAL 个副本目标"
echo

# ---------- 逐个核对 / 同步 ----------
n_ok=0; n_fix=0; n_drift=0; n_extra=0
FAILED=()

# 相对路径里含 / 的文件（specs/x.md）比较时用相对路径，展示时也用它
for t in "${TARGETS[@]}"; do
  label="${t#"$HOME"/}"
  changed=(); missing=(); extra=()

  for rel in "${SRC_FILES[@]}"; do
    if [ ! -f "$t/$rel" ]; then missing+=("$rel"); continue; fi
    cmp -s "$REPO/$rel" "$t/$rel" || changed+=("$rel")
  done

  # 副本里多出来的文件（技能目录污染检测：产物、旧版本遗留、误拷的工具）
  while IFS= read -r rel; do
    [ -z "$rel" ] && continue
    found=0
    for s in "${SRC_FILES[@]}"; do [ "$s" = "$rel" ] && { found=1; break; }; done
    [ "$found" -eq 0 ] && extra+=("$rel")
  done < <(cd "$t" && find . -type f -printf '%P\n' 2>/dev/null | sort)

  DRIFT=$((${#missing[@]} + ${#changed[@]}))

  # 三组问题各自独立统计、各自独立打印——不要写成 if/else 嵌套，
  # 否则"既有旧文件又有多余文件"时多余文件会被吞掉（第一版就踩了这个）。
  if [ "$DRIFT" -eq 0 ] && [ ${#extra[@]} -eq 0 ]; then
    printf "  ✓ %-56s 一致\n" "$label"
    n_ok=$((n_ok+1))
  else
    printf "  · %-56s 缺 %d / 旧 %d / 多 %d\n" "$label" "${#missing[@]}" "${#changed[@]}" "${#extra[@]}"
    [ ${#missing[@]} -gt 0 ] && echo "      缺：${missing[*]}"
    [ ${#changed[@]} -gt 0 ] && echo "      旧：${changed[*]}"
    [ ${#extra[@]}   -gt 0 ] && echo "      多：${extra[*]}（产物/遗留/误拷，--prune 可清）"
  fi
  [ "$DRIFT" -gt 0 ] && n_fix=$((n_fix+1))
  [ ${#extra[@]} -gt 0 ] && n_extra=$((n_extra+1))

  # ---------- 写入 ----------
  if [ "$MODE" = "sync" ]; then
    for rel in "${missing[@]}" "${changed[@]}"; do
      mkdir -p "$(dirname "$t/$rel")"
      [ -w "$t/$rel" ] || [ ! -e "$t/$rel" ] || chmod u+w "$t/$rel" 2>/dev/null || true
      cp -f "$REPO/$rel" "$t/$rel"
    done
    if [ "$PRUNE" = "1" ] && [ ${#extra[@]} -gt 0 ]; then
      for rel in "${extra[@]}"; do rm -f "$t/$rel"; echo "      删多余：$rel"; done
    fi
    # 写完立刻复核：不信 cp 的返回值，信比对结果
    still=""
    for rel in "${SRC_FILES[@]}"; do
      cmp -s "$REPO/$rel" "$t/$rel" || still="$still $rel"
    done
    if [ -n "$still" ]; then
      echo "      ✗ 写入后仍不一致：$still"
      FAILED+=("$label")
      n_drift=$((n_drift+1))
    fi
  fi
done

echo
echo "──────── 汇总 ────────"
if [ "$MODE" = "check" ]; then
  echo "一致 $n_ok 个；内容需同步 $n_fix 个；含多余文件 $n_extra 个；共 $TOTAL 个"
else
  echo "同步完成：本来一致 $n_ok 个，已更新 $n_fix 个，含多余文件 $n_extra 个；共 $TOTAL 个"
fi
if [ ${#FAILED[@]} -gt 0 ]; then
  echo "✗ 写入后仍不一致：${FAILED[*]}"
  exit 1
fi
if [ "$MODE" = "check" ] && { [ "$n_fix" -gt 0 ] || [ "$n_extra" -gt 0 ]; }; then exit 1; fi

echo
echo "下一步：**完全退出 Orca（含托盘图标）再重新进入**——Orca 的技能缓存不是实时的，"
echo "不重启的话 worker 可能还在用旧规则（v1.3.5 那次「两次派工都返回 Unknown skill」就是这类缓存问题）。"
