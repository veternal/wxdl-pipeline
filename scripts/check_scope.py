"""Compare end-state file changes with a coordinator-pinned dispatch baseline."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key: " + key)
        result[key] = value
    return result


def decode(data):
    return json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checked_stat(path):
    # Inspect the path itself. A junction looks like a directory on Windows.
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError("linked path needs separate verification: " + str(path))
    return info


def file_state(path):
    info = checked_stat(path)
    require(stat.S_ISREG(info.st_mode), "expected regular file: " + str(path))
    h = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            h.update(block)
    end = checked_stat(path)
    require((end.st_mtime_ns, end.st_size, end.st_ino) == (info.st_mtime_ns, info.st_size, info.st_ino),
            "file changed during capture: " + str(path))
    return {"sha256": h.hexdigest(), "mode": stat.S_IMODE(info.st_mode)}


def tree_files(root):
    files = {}
    pending = [root]
    while pending:
        for path in pending.pop().iterdir():
            if stat.S_ISDIR(checked_stat(path).st_mode):
                pending.append(path)
            else:
                files[path.relative_to(root).as_posix()] = file_state(path)
    return files


def git(root, *args):
    result = subprocess.run(["git", "--no-optional-locks", "-C", str(root), *args], capture_output=True,
                            env={**os.environ, "LC_ALL": "C"})
    errors = os.fsdecode(result.stderr).strip()
    require(result.returncode == 0 and "could not open directory" not in errors,
            "incomplete Git evidence in " + str(root) + ": " + errors)
    return result.stdout


def git_state(root, allowed):
    top = Path(os.fsdecode(git(root, "rev-parse", "--show-toplevel").rstrip(b"\r\n")))
    require(top == root, "expected repository root: " + str(root))
    files = {}
    for record in git(root, "ls-files", "--stage", "-z").split(b"\0"):
        if record:
            entry, raw_name = record.split(b"\t", 1)
            mode, oid, stage = entry.decode("ascii").split()
            require(stage == "0" and mode in ("100644", "100755"), "unresolved or non-regular Git entry: " + os.fsdecode(raw_name))
            files[os.fsdecode(raw_name)] = {"index": [mode, oid]}
    for name in git(root, "ls-files", "--others", "--exclude-standard", "-z").split(b"\0"):
        if name:
            files[os.fsdecode(name)] = {}
    # Include explicitly assigned files even if a build or local config ignores them.
    for name in allowed:
        files.setdefault(name, {})
    visited = {root}
    for name, state in files.items():
        path = root / name
        try:
            for parent in reversed(path.parents):
                if parent.is_relative_to(root) and parent not in visited:
                    checked_stat(parent)
                    visited.add(parent)
            state.update(file_state(path))
        except FileNotFoundError:
            require("index" in state or name in allowed, "untracked file disappeared: " + name)
            state["missing"] = True
    return {"head": git(root, "rev-parse", "HEAD").decode().strip(),
            "branch": os.fsdecode(git(root, "rev-parse", "--abbrev-ref", "HEAD")).strip(),
            "files": files}


def snapshot(scope, baseline_path):
    roots = scope["roots"]
    require(isinstance(roots, dict) and roots, "empty monitoring scope")
    result = {}
    for label, spec in roots.items():
        root, kind, allowed = Path(spec["path"]), spec["kind"], spec["allow"]
        require(root.is_absolute() and ".." not in root.parts, "expected absolute root: " + label)
        require(kind in ("git", "tree", "protected") and isinstance(allowed, list), "invalid root: " + label)
        require(kind != "protected" or not allowed, "protected roots cannot authorize writes")
        require(not baseline_path.is_relative_to(root), "keep baseline outside monitored roots")
        for name in allowed:
            rel = Path(name)
            require(rel.parts and not rel.anchor and rel.as_posix() == name
                    and ".." not in rel.parts and ".git" not in name.casefold().split("/")
                    and not any(c in name for c in "*?[]:\\"),
                    "expected exact relative file: " + str(name))
        try:
            for parent in reversed(root.parents):
                checked_stat(parent)
            info = checked_stat(root)
        except FileNotFoundError:
            if kind != "protected":
                raise
            result[label] = {"type": "missing", "files": {}}
            continue
        if kind == "protected" and stat.S_ISREG(info.st_mode):
            result[label] = {"type": "file", "files": {".": file_state(root)}}
        else:
            require(stat.S_ISDIR(info.st_mode), "expected directory: " + str(root))
            result[label] = git_state(root, allowed) if kind == "git" else {"type": "directory", "files": tree_files(root)}
    return result


def capture(scope_file, baseline, dispatch_ref):
    scope = decode(scope_file.read_bytes())
    states = snapshot(scope, baseline.resolve())
    data = json.dumps({"dispatch": dispatch_ref, "scope": scope, "states": states},
                      sort_keys=True, ensure_ascii=True).encode("ascii")
    with baseline.open("xb") as output:
        output.write(data)
    return {"status": "BASELINE_RECORDED", "dispatch": dispatch_ref, "baseline_sha256": digest(data)}


def verify(baseline, pin, dispatch_ref, *, run_dir=None, task_root=None):
    data = baseline.read_bytes()
    require(digest(data) == pin, "baseline differs from dispatch pin")
    record = decode(data)
    require(record["dispatch"] == dispatch_ref, "baseline is from a different dispatch")
    scope = record["scope"]
    roots = scope["roots"].values()
    if run_dir is not None:
        require(any(r["kind"] == "tree" and Path(r["path"]) == run_dir for r in roots),
                "Run artifacts missing from monitored roots")
        require(any(r["kind"] == "git" for r in roots), "business repository missing from monitored roots")
    if task_root is not None:
        require(any(r["kind"] == "protected" and Path(r["path"]) == task_root for r in roots),
                "formal task root missing from protected roots")
    current = snapshot(scope, baseline.resolve())
    changes = []
    status = "SCOPE_VERIFIED"
    for label, after in current.items():
        before, spec = record["states"][label], scope["roots"][label]
        if before.get("type") != after.get("type"):
            changes.append({"root": label, "before": before.get("type"), "after": after.get("type")})
            status = "TAMPERED"
        if (before.get("head"), before.get("branch")) != (after.get("head"), after.get("branch")):
            changes.append({"root": label, "reason": "Git HEAD/branch changed",
                            "before": [before["head"], before["branch"]], "after": [after["head"], after["branch"]]})
            if status != "TAMPERED":
                status = "HOLD"
        old, new = before["files"], after["files"]
        allowed = set(spec["allow"])
        for path in sorted(old.keys() | new.keys()):
            if old.get(path) == new.get(path):
                continue
            changes.append({"root": label, "file": path, "allowed": path in allowed,
                            "before": old.get(path), "after": new.get(path)})
            if spec["kind"] == "protected":
                status = "TAMPERED"
            elif path not in allowed and status != "TAMPERED":
                status = "HOLD"
    return {"status": status, "dispatch": dispatch_ref, "baseline_sha256": pin, "changes": changes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    start = commands.add_parser("capture")
    end = commands.add_parser("verify")
    for command in (start, end):
        command.add_argument("--baseline", type=Path, required=True)
        command.add_argument("--dispatch-ref", required=True)
    start.add_argument("--scope", type=Path, required=True)
    end.add_argument("--baseline-sha256", required=True)
    args = parser.parse_args()
    try:
        require(args.dispatch_ref.strip(), "empty dispatch reference")
        if args.command == "capture":
            result = capture(args.scope, args.baseline, args.dispatch_ref)
        else:
            result = verify(args.baseline, args.baseline_sha256, args.dispatch_ref)
    except (KeyError, TypeError, ValueError, OSError, RuntimeError) as exc:
        result = {"status": "HOLD", "dispatch": args.dispatch_ref, "reason": str(exc)}
    print(json.dumps(result, ensure_ascii=True))
    return int(result["status"] not in ("BASELINE_RECORDED", "SCOPE_VERIFIED"))


if __name__ == "__main__":
    sys.exit(main())
