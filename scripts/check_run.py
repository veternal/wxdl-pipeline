"""Read-only dispatch identity check. All CLI pins come from the coordinator's dispatch."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


def check(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    result = {}
    for key, value in pairs:
        check(key not in result, "duplicate json field: " + key)
        result[key] = value
    return result


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def inside(root, child):
    candidate = Path(child)
    check(candidate.parts and not candidate.anchor and ".." not in candidate.parts, "invalid relative artifact path")
    path = (root / candidate).resolve(strict=True)
    check(path.is_relative_to(root) and path != root, "artifact escapes its directory")
    return path


def requirement(path):
    raw = path.read_text(encoding="utf-8-sig")
    normalized = "\n".join(line.rstrip() for line in raw.split("\n")).rstrip("\n") + "\n"
    # Revisions are read only from the registration table, never from prose or examples.
    header = re.search(r"^#{1,6}[ \t]+[^\n]*修订登记[^\n]*$", raw, re.M)
    section = re.split(r"^#{1,6}[ \t]+", raw[header.end():], maxsplit=1, flags=re.M)[0] if header else ""
    # 修订列兼容两种写法：规范示例的裸序号（| 1 |）与 run.json 口径的 revN（| rev0 |），统一归一到 revN。
    rows = re.findall(r"^\|[ \t]*(?:rev)?([0-9]+)[ \t]*\|", section, re.M)
    check(not header or rows, "unreadable revision register")
    return sha(normalized.encode("utf-8")), ("rev" + rows[-1]) if rows else "rev0"


def governed(args, run):
    check(args.policy_config and args.binding_sha256 and args.req_id, "governed dispatch lacks trusted policy/REQ/binding pin")
    binding = inside(run, "governance.json")
    blob = binding.read_bytes()
    check(sha(blob) == args.binding_sha256, "governance binding changed")
    data = json.loads(blob.decode("utf-8-sig"), object_pairs_hook=unique)
    check(data["req_id"] == args.req_id and data["run_id"] == args.run_id, "wrong Run/REQ")
    check(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*-[0-9]{4}-[0-9]{3}", args.req_id) and not args.req_id.startswith("CROSS-"), "implementation requires a project child REQ")
    check(data["requirement_sha256"] == args.requirement_sha256 and data["revision"] == args.revision, "governance bound to different requirement")
    for key in ("approval_ref", "plan_version", "confirmed_at", "permission_evidence"):
        check(isinstance(data[key], str) and data[key].strip(), "missing " + key)
    config = read_json(Path(args.policy_config))
    task_root = Path(config["task_root"]).resolve(strict=True)
    task = inside(task_root, args.req_id)
    check(task == task_root / args.req_id, "REQ identity redirects to another directory")
    sources = [s for s in config["sources"] if s["id"] == "rules"]
    check(len(sources) == 1, "expected one rules source")
    rule_path = Path(sources[0]["source_path"])
    if not rule_path.is_absolute():
        rule_path = Path(args.policy_config).resolve().parents[1] / rule_path
    check(sha(rule_path.read_bytes()) == data["rules_sha256"], "rules changed")
    artifacts = data["artifacts"]
    components = data["components"]
    check(isinstance(components, dict) and components, "no component baseline mapping")
    required = {"plan.md", "task.md"}
    for component, baseline in components.items():
        check(isinstance(component, str) and component.strip() and Path(baseline).name == "repo-baseline.md", "invalid component baseline")
        required.add(baseline)
    check(isinstance(artifacts, dict) and required <= artifacts.keys(), "missing governed artifacts")
    for name, expected in artifacts.items():
        raw = inside(task, name).read_bytes()
        check(raw.strip() and sha(raw) == expected, "empty or changed artifact: " + name)


def verify(args):
    check(Path(args.workspace).is_absolute() and Path(args.run_dir).is_absolute(), "absolute worker workspace and Run directory required")
    workspace = Path(args.workspace).resolve(strict=True)
    run = Path(args.run_dir).resolve(strict=True)
    check(run.parent == workspace / ".pipeline" and run.is_dir(), "Run directory outside worker workspace/.pipeline")
    metadata = read_json(inside(run, "run.json"))
    check(args.run_id.strip() and args.run_id != "pending" and args.run_id == metadata["run_id"], "Run ID differs from dispatch")
    full_hash, revision = requirement(inside(run, "00-requirement.md"))
    check(full_hash == args.requirement_sha256 and metadata["requirement_digest"] == "sha256:" + full_hash[:8], "requirement digest mismatch")
    check(revision == args.revision == metadata["requirement_revision"], "requirement revision mismatch")
    check(metadata.get("governance_mode", "standalone") == args.mode, "governance mode differs from dispatch")
    if args.mode == "digital-twin" and args.phase in ("implementation", "acceptance"):
        governed(args, run)
    return {"status": "IDENTITY_VERIFIED", "run_dir": str(run), "run_id": args.run_id,
            "revision": revision, "requirement_sha256": full_hash, "mode": args.mode, "phase": args.phase}


def accept(args):
    from check_scope import verify as verify_scope

    check(args.scope_baseline and args.baseline_sha256 and args.dispatch_ref, "missing dispatch audit baseline/pin/reference")
    ref = args.dispatch_ref.split("/")
    expected = args.req_id if args.mode == "digital-twin" else "standalone"
    check(len(ref) == 4 and all(ref) and ref[:2] == [args.run_id, expected], "audit belongs to another Run/REQ")
    if args.mode == "digital-twin":
        check(args.policy_config, "governed acceptance lacks policy config")
        task_root = Path(read_json(Path(args.policy_config))["task_root"]).resolve()
    else:
        check(args.task_root and Path(args.task_root).is_absolute(), "standalone acceptance lacks protected task root")
        task_root = Path(args.task_root).resolve()
    result = verify_scope(Path(args.scope_baseline), args.baseline_sha256, args.dispatch_ref,
                          run_dir=Path(args.run_dir).resolve(strict=True), task_root=task_root)
    try:
        result["identity"] = verify(args)
    except (OSError, ValueError, TypeError, AttributeError, KeyError, RuntimeError) as exc:
        result["identity_error"] = str(exc)
        if result["status"] != "TAMPERED":
            result["status"] = "HOLD"
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("workspace", "run-dir", "run-id", "revision", "requirement-sha256"):
        parser.add_argument("--" + field, required=True)
    parser.add_argument("--mode", choices=["standalone", "digital-twin"], required=True)
    parser.add_argument("--phase", choices=["analysis", "implementation", "acceptance"], required=True)
    parser.add_argument("--policy-config")
    parser.add_argument("--req-id")
    parser.add_argument("--binding-sha256")
    parser.add_argument("--scope-baseline")
    parser.add_argument("--baseline-sha256")
    parser.add_argument("--dispatch-ref")
    parser.add_argument("--task-root", help="protected formal task root from standalone dispatch")
    try:
        args = parser.parse_args()
        result = accept(args) if args.phase == "acceptance" else verify(args)
        print(json.dumps(result, ensure_ascii=True))
        sys.exit(int(result["status"] in ("HOLD", "TAMPERED")))
    except (OSError, ValueError, TypeError, AttributeError, KeyError, RuntimeError) as exc:
        print(json.dumps({"status": "HOLD", "reason": str(exc)}, ensure_ascii=True))
        sys.exit(1)
