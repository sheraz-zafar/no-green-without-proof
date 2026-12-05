import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


PROOF = Path(__file__).resolve().with_name("proof.py")


class ProofTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root / ".proof" / "receipt.json"
        self.git("init", "-q")
        self.git("config", "user.name", "Proof Test")
        self.git("config", "user.email", "test@example.invalid")
        (self.root / ".gitignore").write_text(".proof/\n")
        self.git("add", ".gitignore")
        self.git("commit", "-qm", "test")

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)

    def invoke(self, *args):
        return subprocess.run([sys.executable, str(PROOF), *map(str, args)],
                              cwd=self.root, text=True, capture_output=True)

    def receipt(self, code="pass", *opts):
        return self.invoke("run", "--label", "unit", "--output", self.path,
                           *opts, "--", sys.executable, "-c", code)

    def read(self):
        return json.loads(self.path.read_text())

    def test_pass_and_current_head(self):
        self.assertEqual(self.receipt().returncode, 0)
        self.assertEqual(self.invoke("check", self.path, "--require-head", "--require-clean").returncode, 0)

    def test_failure_is_not_a_pass(self):
        self.assertEqual(self.receipt("raise SystemExit(7)").returncode, 7)
        self.assertEqual(self.read()["exit_code"], 7)
        self.assertEqual(self.invoke("check", self.path).returncode, 1)

    def test_dirty_worktree(self):
        self.assertEqual(self.receipt().returncode, 0)
        (self.root / "dirty").write_text("dirty")
        self.assertEqual(self.invoke("check", self.path, "--require-clean").returncode, 1)

    def test_stale_head(self):
        self.assertEqual(self.receipt().returncode, 0)
        self.git("commit", "--allow-empty", "-qm", "later")
        self.assertEqual(self.invoke("check", self.path, "--require-head").returncode, 1)

    def test_omit_argv_and_refuse_overwrite(self):
        self.assertEqual(self.receipt("print('not-stored')", "--omit-argv").returncode, 0)
        self.assertIsNone(self.read()["argv"])
        earlier = self.path.read_bytes()
        self.assertEqual(self.receipt().returncode, 2)
        self.assertEqual(self.path.read_bytes(), earlier)

    def test_timeout(self):
        self.assertEqual(self.receipt("import time; time.sleep(3)", "--timeout", "1").returncode, 124)
        self.assertEqual(self.read()["outcome"], "timeout")


if __name__ == "__main__":
    unittest.main()
