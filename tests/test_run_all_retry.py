"""Regression checks for retrying training before its first checkpoint."""

import json
from pathlib import Path
import stat
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from run_all import Pipeline


class TrainingRetryTests(unittest.TestCase):
    def setUp(self):
        scratch = Path(__file__).resolve().parents[1] / "tmp"
        scratch.mkdir(exist_ok=True)
        self.temporary = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.pipeline = Pipeline(SimpleNamespace(runs_dir=str(self.root), retries=1, seeds=[4], set=[]))
        self.output = self.root / "main" / "mamba" / "s4"

    def test_retry_removes_partial_output_including_readonly_file(self):
        log_path = self.pipeline.home / "logs" / "mamba-s4.log"
        calls = []

        def run(command, **kwargs):
            calls.append(command)
            self.assertFalse(self.output.exists())
            if len(calls) == 1:
                self.output.mkdir(parents=True)
                partial = self.output / "run_manifest.json"
                partial.write_text("partial")
                partial.chmod(stat.S_IRUSR)
                return SimpleNamespace(returncode=1)
            self.assertTrue(log_path.exists())
            return SimpleNamespace(returncode=0)

        with patch("run_all.subprocess.run", side_effect=run):
            code = self.pipeline.call(["python", "train_lora.py"], "mamba-s4", self.output)
        self.assertEqual(code, 0)
        self.assertEqual(len(calls), 2)
        self.assertNotIn("--resume", calls[1])
        self.assertEqual(log_path.read_text().count("attempt"), 2)

    def test_existing_partial_directory_is_removed(self):
        self.output.mkdir(parents=True)
        (self.output / "metrics.jsonl").write_text("")
        with patch("run_all.subprocess.run", return_value=SimpleNamespace(returncode=0)):
            self.pipeline.call(["python"], "mamba-s4", self.output)
        self.assertFalse(self.output.exists())

    def test_seed_series_retries_failure_before_first_checkpoint(self):
        lr_folder = self.root / "lr_search" / "mamba"
        lr_folder.mkdir(parents=True)
        (lr_folder / "lr_search.json").write_text(json.dumps({"best_lr": 0.002}))
        attempts = []

        def run(command, **kwargs):
            attempts.append(command)
            self.assertFalse(self.output.exists())
            self.output.mkdir(parents=True)
            (self.output / "run_manifest.json").write_text("{}")
            if len(attempts) == 1:
                return SimpleNamespace(returncode=1)
            (self.output / "summary.json").write_text(json.dumps({"gpu_seconds": 1}))
            return SimpleNamespace(returncode=0)

        with patch("run_all.subprocess.run", side_effect=run):
            self.pipeline.main_series("mamba", "unused.json")
        self.assertEqual(len(attempts), 2)
        self.assertEqual(self.pipeline.status["mamba"]["main_s4"]["status"], "done")

    def test_retry_resumes_state_created_by_first_attempt(self):
        calls = []

        def run(command, **kwargs):
            calls.append(command)
            if len(calls) == 1:
                self.output.mkdir(parents=True)
                (self.output / "trainer_state.pt").write_bytes(b"checkpoint")
                return SimpleNamespace(returncode=1)
            self.assertIn("--resume", command)
            self.assertEqual((self.output / "trainer_state.pt").read_bytes(), b"checkpoint")
            return SimpleNamespace(returncode=0)

        with patch("run_all.subprocess.run", side_effect=run):
            self.assertEqual(self.pipeline.call(["python"], "mamba-s4", self.output), 0)

    def test_completed_seed_is_preserved(self):
        self.output.mkdir(parents=True)
        (self.output / "summary.json").write_text("{}")
        (self.output / "run_manifest.json").write_text(json.dumps({"config": {"lr": 0.002}}))
        lr_folder = self.root / "lr_search" / "mamba"
        lr_folder.mkdir(parents=True)
        (lr_folder / "lr_search.json").write_text(json.dumps({"best_lr": 0.002}))
        with patch("run_all.subprocess.run") as run:
            self.pipeline.main_series("mamba", "unused.json")
        run.assert_not_called()
        self.assertTrue((self.output / "summary.json").exists())

    def test_cleanup_rejects_main_root_and_outside_directory(self):
        for folder in (self.root / "main", self.root / "unrelated"):
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "keep.txt").write_text("keep")
            with self.assertRaises(ValueError):
                self.pipeline.call(["python"], "mamba-s4", folder)
            self.assertTrue((folder / "keep.txt").exists())


if __name__ == "__main__":
    unittest.main()
