import hashlib
import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

spec = importlib.util.spec_from_file_location("gate", Path(__file__).resolve().parents[1] / "scripts/check_run.py")
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)


class DispatchTests(unittest.TestCase):
    def put(self, p, obj):
        p.write_text(json.dumps(obj), encoding="utf-8")

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.run = self.root / ".pipeline" / "first"
        self.run.mkdir(parents=True)
        (self.run / "00-requirement.md").write_bytes(b"\xef\xbb\xbfrequest  \r\n")
        self.digest = hashlib.sha256(b"request\n").hexdigest()
        self.meta = {"run_id": "id-1", "requirement_digest": "sha256:" + self.digest[:8], "requirement_revision": "rev0"}
        self.put(self.run / "run.json", self.meta)
        self.a = SimpleNamespace(workspace=str(self.root), run_dir=str(self.run), run_id="id-1", revision="rev0",
            requirement_sha256=self.digest, mode="standalone", phase="analysis", policy_config=None, req_id=None, binding_sha256=None)

    def bind(self):
        self.a.mode = "digital-twin"
        self.a.phase = "implementation"
        self.meta["governance_mode"] = self.a.mode
        self.put(self.run / "run.json", self.meta)
        self.a.req_id = "DEMO-2026-001"
        self.task = self.root / "test-tasks" / self.a.req_id
        self.task.mkdir(parents=True)
        self.data = dict(req_id=self.a.req_id, run_id=self.a.run_id, revision=self.a.revision, requirement_sha256=self.digest,
                         approval_ref="fixture", plan_version="v1", confirmed_at="fixture", permission_evidence="fixture",
                         rules_sha256=g.sha(b"rules"), components={"backend": "repo-baseline.md"}, artifacts={})
        for name in ("plan.md", "task.md", "repo-baseline.md"):
            (self.task / name).write_bytes(name.encode())
            self.data["artifacts"][name] = g.sha(name.encode())
        rules = self.root / "rules.md"
        rules.write_bytes(b"rules")
        self.a.policy_config = self.root / "sources.json"
        self.put(self.a.policy_config, {"task_root": str(self.task.parent), "sources": [{"id": "rules", "source_path": str(rules)}]})
        self.pin()

    def pin(self):
        binding = self.run / "governance.json"
        self.put(binding, self.data)
        self.a.binding_sha256 = hashlib.sha256(binding.read_bytes()).hexdigest()

    def test_standalone_ignores_other_current(self):
        (self.run.parent / "CURRENT").write_text("another-run", encoding="utf-8")
        self.assertEqual(g.verify(self.a)["status"], "IDENTITY_VERIFIED")

    def test_identical_requirement_wrong_run(self):
        self.a.run_id = "id-2"
        with self.assertRaises(ValueError): g.verify(self.a)

    def test_full_hash_and_revision(self):
        self.a.requirement_sha256 = self.digest[:8] + "0" * 56
        with self.assertRaises(ValueError): g.verify(self.a)
        self.a.requirement_sha256 = self.digest
        self.a.revision = "rev1"
        with self.assertRaises(ValueError): g.verify(self.a)

    def test_governed_positive(self):
        self.bind()
        self.assertEqual(g.verify(self.a)["status"], "IDENTITY_VERIFIED")

    def test_missing_pin_or_downgrade(self):
        self.bind()
        self.a.binding_sha256 = None
        with self.assertRaises(ValueError): g.verify(self.a)
        self.a.mode = "standalone"
        with self.assertRaises(ValueError): g.verify(self.a)

    def test_stale_plan_task_baseline_and_rules(self):
        self.bind()
        for file in [self.task / n for n in self.data["artifacts"]] + [self.root / "rules.md", self.run / "governance.json"]:
            with self.subTest(file=file.name):
                raw = file.read_bytes()
                file.write_bytes(raw + b" changed")
                with self.assertRaises(ValueError): g.verify(self.a)
                file.write_bytes(raw)

    def test_missing_evidence_and_baseline_path_escape(self):
        self.bind()
        self.data["approval_ref"] = ""
        self.pin()
        with self.assertRaises(ValueError): g.verify(self.a)
        self.data["approval_ref"] = "fixture"
        self.data["components"]["backend"] = "../repo-baseline.md"
        self.data["artifacts"]["../repo-baseline.md"] = g.sha(b"other")
        self.pin()
        with self.assertRaises(ValueError): g.verify(self.a)


if __name__ == "__main__":
    unittest.main()
