import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/check_scope.py"


class ScopeTests(unittest.TestCase):
    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], stderr=subprocess.PIPE)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / "api"
        self.req = self.root / "REQ"
        self.run = self.root / ".pipeline" / "first"
        for root in (self.repo, self.req, self.run):
            root.mkdir(parents=True)
        self.task = self.req / "task.md"
        self.task.write_bytes(b"authorized: model.txt")
        self.git("init", "-q")
        (self.repo / "model.txt").write_bytes(b"original")
        (self.repo / "other.txt").write_bytes(b"base")
        (self.repo / ".gitignore").write_bytes(b"local.cfg\n")
        self.git("add", ".")
        self.git("-c", "user.name=scope-test", "-c", "user.email=test@example.invalid",
                 "-c", "commit.gpgsign=false", "commit", "-qm", "fixture")
        (self.repo / "other.txt").write_bytes(b"existing WIP")
        (self.repo / "notes.txt").write_bytes(b"existing untracked WIP")
        self.config = self.root / "scope.json"
        self.scope = {"roots": {
            "api": {"path": str(self.repo), "kind": "git", "allow": ["model.txt"]},
            "req": {"path": str(self.req), "kind": "protected", "allow": []},
            "run": {"path": str(self.run), "kind": "tree", "allow": ["06.md"]}}}
        self.baseline = self.root / "before.json"

    def cli(self, *args, ref="run/DEMO-2026-001/task/1"):
        p = subprocess.run([sys.executable, "-B", str(SCRIPT), *map(str, args),
                            "--dispatch-ref", ref, "--baseline", str(self.baseline)], capture_output=True)
        return p.returncode, json.loads(p.stdout)

    def start(self):
        self.config.write_text(json.dumps(self.scope), encoding="utf-8")
        code, record = self.cli("capture", "--scope", self.config)
        self.assertEqual(code, 0, record)
        self.pin = record["baseline_sha256"]

    def end(self, expected, code=1, **kwargs):
        rc, result = self.cli("verify", "--baseline-sha256", self.pin, **kwargs)
        self.assertEqual((rc, result["status"]), (code, expected), result)
        return result

    def test_authorized_edits_and_report(self):
        self.start()
        (self.repo / "model.txt").write_bytes(b"changed")
        (self.run / "06.md").write_bytes(b"report")
        r = self.end("SCOPE_VERIFIED", 0)
        self.assertEqual({c["file"] for c in r["changes"]}, {"model.txt", "06.md"})

    def test_new_outside_allowlist(self):
        self.start()
        (self.repo / "model.txt.bak").write_bytes(b"outside")
        self.assertFalse(self.end("HOLD")["changes"][0]["allowed"])
        self.assertTrue((self.repo / "model.txt.bak").exists())

    def test_existing_dirty_and_untracked_content_same_status(self):
        self.start()
        before = self.git("status", "--porcelain")
        (self.repo / "other.txt").write_bytes(b"changed WIP")
        (self.repo / "notes.txt").write_bytes(b"changed notes")
        self.assertEqual(before, self.git("status", "--porcelain"))
        changes = self.end("HOLD")["changes"]
        self.assertEqual({c["file"] for c in changes}, {"notes.txt", "other.txt"})

    def test_readonly_and_standalone_protected_files(self):
        self.scope["roots"]["api"]["allow"] = []
        self.start()
        (self.repo / "model.txt").write_bytes(b"unapproved")
        self.end("HOLD")
        self.task.write_bytes(b"closed")
        changes = self.end("TAMPERED")["changes"]
        self.assertEqual(next(c for c in changes if c["root"] == "req")["before"]["sha256"],
                         hashlib.sha256(b"authorized: model.txt").hexdigest())
        self.assertEqual(self.task.read_bytes(), b"closed")
        self.task.unlink()
        self.end("TAMPERED")

    def test_missing_or_altered_evidence_and_wrong_dispatch(self):
        self.start()
        self.end("HOLD", ref="other dispatch")
        self.baseline.write_bytes(self.baseline.read_bytes() + b" ")
        self.end("HOLD")
        self.baseline.unlink()
        self.end("HOLD")

    def test_staged_only_change_and_branch_switch(self):
        self.start()
        self.git("add", "other.txt")
        self.end("HOLD")
        self.git("switch", "-qc", "unexpected")
        self.assertTrue(any(c.get("reason") for c in self.end("HOLD")["changes"]))

    def test_protected_ignored_file(self):
        local = self.repo / "local.cfg"
        local.write_bytes(b"base")
        self.scope["roots"]["config"] = {"path": str(local), "kind": "protected", "allow": []}
        self.start()
        local.unlink()
        self.end("TAMPERED")

    def test_repeat_capture_preserves_original(self):
        self.start()
        before = self.baseline.read_bytes()
        code, result = self.cli("capture", "--scope", self.config)
        self.assertEqual((code, result["status"]), (1, "HOLD"))
        self.assertEqual(before, self.baseline.read_bytes())

    def test_standalone_detects_creation_of_formal_files(self):
        protected = self.root / "absent-tasks"
        self.scope["roots"]["req"]["path"] = str(protected)
        (self.run / "00-requirement.md").write_bytes(b"request\n")
        full = hashlib.sha256(b"request\n").hexdigest()
        (self.run / "run.json").write_text(json.dumps({"run_id": "run", "requirement_revision": "rev0",
                                                       "requirement_digest": "sha256:" + full[:8]}))
        self.config.write_text(json.dumps(self.scope))
        ref = "run/standalone/task/1"
        code, capture = self.cli("capture", "--scope", self.config, ref=ref)
        self.assertEqual(code, 0)
        self.assertFalse(protected.exists())
        args = [sys.executable, "-B", str(SCRIPT.with_name("check_run.py")), "--workspace", str(self.root),
                "--run-dir", str(self.run), "--run-id", "run", "--revision", "rev0", "--requirement-sha256", full,
                "--mode", "standalone", "--phase", "acceptance", "--scope-baseline", str(self.baseline),
                "--baseline-sha256", capture["baseline_sha256"], "--dispatch-ref", ref]
        self.assertEqual(subprocess.run(args, capture_output=True).returncode, 1)
        args.extend(["--task-root", str(protected)])
        self.assertEqual(subprocess.run(args, capture_output=True).returncode, 0)
        protected.mkdir()
        (protected / "task.md").write_bytes(b"unauthorized close")
        p = subprocess.run(args, capture_output=True)
        self.assertEqual((p.returncode, json.loads(p.stdout)["status"]), (1, "TAMPERED"))

    def test_formal_acceptance_requires_identity_and_actual_diff(self):
        req = "DEMO-2026-001"
        folder = self.req / req
        folder.mkdir()
        sha = lambda data: hashlib.sha256(data).hexdigest()
        artifacts = {}
        for name in ("task.md", "plan.md", "repo-baseline.md"):
            (folder / name).write_bytes(name.encode())
            artifacts[name] = sha(name.encode())
        rules = self.root / "rules.md"
        rules.write_bytes(b"rules")
        config = self.root / "sources.json"
        config.write_text(json.dumps({"task_root": str(self.req),
                                      "sources": [{"id": "rules", "source_path": str(rules)}]}))
        (self.run / "00-requirement.md").write_bytes(b"requirement\n")
        full = sha(b"requirement\n")
        (self.run / "run.json").write_text(json.dumps({"run_id": "run", "requirement_revision": "rev0",
            "requirement_digest": "sha256:" + full[:8], "governance_mode": "digital-twin"}))
        binding = self.run / "governance.json"
        binding.write_text(json.dumps({"run_id": "run", "req_id": req, "revision": "rev0",
            "requirement_sha256": full, "rules_sha256": sha(b"rules"), "approval_ref": "gate",
            "plan_version": "1", "confirmed_at": "fixture", "permission_evidence": "dispatch file scope",
            "components": {"api": "repo-baseline.md"}, "artifacts": artifacts}))
        self.start()
        command = [sys.executable, "-B", str(SCRIPT.with_name("check_run.py")),
                   "--workspace", str(self.root), "--run-dir", str(self.run), "--run-id", "run",
                   "--phase", "acceptance", "--mode", "digital-twin", "--req-id", req, "--revision", "rev0",
                   "--requirement-sha256", full, "--policy-config", str(config),
                   "--binding-sha256", sha(binding.read_bytes())]

        def run(expected, code):
            p = subprocess.run(command, capture_output=True)
            result = json.loads(p.stdout)
            self.assertEqual((p.returncode, result["status"]), (code, expected), result)
            return result

        run("HOLD", 1)
        command.extend(["--scope-baseline", str(self.baseline), "--baseline-sha256", self.pin,
                        "--dispatch-ref", "run/" + req + "/task/1"])
        (self.repo / "model.txt").write_bytes(b"authorized")
        self.assertEqual(run("SCOPE_VERIFIED", 0)["identity"]["status"], "IDENTITY_VERIFIED")
        (self.repo / "unexpected.txt").write_bytes(b"out of scope")
        run("HOLD", 1)
        (folder / "task.md").write_bytes(b"unauthorized")
        result = run("TAMPERED", 1)
        self.assertIn("identity_error", result)
        self.assertTrue(any(c.get("file") == req + "/task.md" for c in result["changes"]))
