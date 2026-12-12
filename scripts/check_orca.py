"""Read CLI help only. Never create a Run, resolve an approval, or start a Worker."""
import argparse
import json
import re
import shutil
import subprocess
import sys

# Commands used by the dispatch and two-source approval flow in SKILL.md.
REQUIRED = {
    "orchestration run-create": ("--objective",),
    "orchestration task-create": ("--spec-file",),
    "orchestration worker-start": ("--task", "--worktree", "--agent", "--environment", "--item"),
    "orchestration gate-list": ("--task", "--status"),
    "orchestration gate-create": ("--task", "--question", "--options"),
    "orchestration gate-resolve": ("--id", "--resolution"),
    "bot item add": (),
    "bot item set": (),
    "bot item show": (),
}


def read_cli(exe, *args):
    return subprocess.run([exe, *args], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          encoding="utf-8", errors="replace", timeout=12, check=False)


def check(exe):
    version = read_cli(exe, "--version")
    global_help = read_cli(exe, "--help")
    errors = []
    if version.returncode:
        errors.append("CLI version unavailable")
    for command, options in REQUIRED.items():
        result = read_cli(exe, *command.split(), "--help")
        if result.returncode or command not in result.stdout or "Unknown command:" in result.stdout:
            errors.append("unsupported: " + command)
            continue
        for flag in options:
            option = re.compile(r"(?<![\w-])" + flag + r"(?![\w-])")
            if not option.search(result.stdout) and not (flag == "--environment" and option.search(global_help.stdout)):
                errors.append("unsupported: " + command + " " + flag)
    return {"status": "HOLD" if errors else "CLI_HELP_VERIFIED", "version": version.stdout.strip(), "errors": errors}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", default="orca")
    args = parser.parse_args()
    try:
        executable = shutil.which(args.cli)
        if not executable:
            raise ValueError("Orca executable not found")
        output = check(executable)
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        output = {"status": "HOLD", "errors": [str(exc)]}
    print(json.dumps(output, ensure_ascii=True))
    sys.exit(int(output["status"] == "HOLD"))
