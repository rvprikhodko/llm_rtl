import sys
import os
import runpy
import subprocess
import unittest
from unittest.mock import patch
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import rtllm_stage3 as stage
from evaluate_rtl import ASSETS, extract, extract_case, matches, pass_at_k, simulate, suite
from rtllm_pilot import CASES, FULL, digest, task


class PilotTest(unittest.TestCase):
    def test_base_plan_and_seeds(self):
        args = SimpleNamespace(base=True, out=stage.BASE_OUT)
        with patch.object(stage, "lora_jobs", side_effect=AssertionError), patch.object(
                stage.subprocess, "check_output", return_value="img"):
            manifest = stage.plan(args)
        self.assertNotEqual(stage.BASE_OUT, stage.DEFAULT_OUT)
        self.assertEqual(manifest["mode"], "base")
        self.assertEqual(len(manifest["jobs"]), 20)
        for seed in range(5):
            cmd = stage.generation(args, seed, stage.ORDER)
            self.assertIn("--base", cmd)
            self.assertNotIn("--runs-dir", cmd)
            self.assertEqual(cmd[cmd.index("--sampling-seed")+1], str(173000+seed*10000))
            for name in stage.ORDER:
                job = manifest["jobs"][f"s{seed}/{name}"]
                self.assertIsNone(job["adapter_sha256"])
                self.assertIsNone(job["step"])
                self.assertEqual(job["samples"], 20)
                self.assertEqual(job["add_bos"], name.startswith("zamba2"))
                self.assertEqual(job["generation"], dict(
                    do_sample=True, temperature=0.8, top_p=0.95, top_k=0, max_new_tokens=1024,
                    use_cache=True, num_beams=1, repetition_penalty=1.0,
                    num_return_sequences=1 if name.startswith("rwkv") else 5))
                if name.startswith("rwkv"):
                    self.assertEqual(job["model_kwargs"], dict(context_length=2048, rescale_every=0))

    def test_compiler_status_wraparound(self):
        compile_ok = runpy.run_path(str(ASSETS / "engine.py"))["compile_ok"]
        missing = ASSETS / "missing-test-binary.vvp"
        comp = dict(exit_code=0, timed_out=False, stderr="256 error(s) during elaboration.\n")
        self.assertFalse(compile_ok(comp, missing))
        self.assertEqual(comp["failure_reason"], "compiler_errors_with_zero_exit")
        file = ASSETS / "engine.py"  # nonempty output stand-in
        self.assertFalse(compile_ok(dict(comp, stderr="dut.v:4: error: invalid l-value"), file))
        self.assertTrue(compile_ok(dict(comp, stderr="dut.v:4: warning: width mismatch"), file))
        self.assertFalse(compile_ok(dict(comp, stderr="", exit_code=1), file))
        self.assertFalse(compile_ok(dict(comp, timed_out=True, exit_code=None), missing))
        with self.assertRaises(RuntimeError):
            compile_ok(dict(comp, stderr=""), missing)

    @unittest.skipUnless(os.getenv("RTLLM_DOCKER_TESTS") == "1", "Requires local Docker image")
    def test_050_invalid_rtl(self):
        image = subprocess.check_output(
            ["docker", "image", "inspect", stage.ENGINE, "--format", "{{.Id}}"], text=True).strip()
        case, tests = suite(50)
        for body in ("always @(posedge clk) freq <= 0;",
                     "always @(posedge clk) wave_out <= 0; assign wave_out = clk;"):
            code = "module square_wave(input clk, input [7:0] freq, output reg wave_out); " + body + " endmodule"
            grade = simulate(image, case, tests, code)
            self.assertFalse(grade["compiled"])
            self.assertFalse(grade["passed"])
            for test in grade["tests"].values():
                self.assertEqual(test["checks"]["compile"]["status"], "fail")
                self.assertIsNone(test["runs"][0]["simulation"])

    def test_v2_upgrade_requires_identical_inputs(self):
        old = dict(profile="local-functional-v2", image="image", jobs={"s0": "weights"},
                   sources=dict(stage.V2_SOURCES, generator="same"))
        new = dict(old, profile=stage.PROFILE, sources={"engine.py": "new", "generator": "same",
                   "rtllm_stage3.py": "new", "evaluate_rtl.py": "new"})
        self.assertTrue(stage.compatible_v2(old, new))
        self.assertFalse(stage.compatible_v2(old, dict(new, image="other")))
        self.assertFalse(stage.compatible_v2(old, dict(new, jobs={})))
        self.assertFalse(stage.compatible_v2(old, dict(new, sources=dict(new["sources"], generator="other"))))

    def test_metric(self):
        self.assertAlmostEqual(pass_at_k(5, 2, 1), 0.4)
        self.assertAlmostEqual(pass_at_k(5, 2, 2), 0.7)
        self.assertEqual(pass_at_k(5, 0, 5), 0)
        self.assertEqual(pass_at_k(5, 1, 5), 1)
        self.assertAlmostEqual(pass_at_k(20, 1, 10), 0.5)
        with self.assertRaises(ValueError):
            pass_at_k(5, 2, 10)

    def test_extract(self):
        self.assertEqual(extract("module x; // endmodule"), "")
        self.assertEqual(extract("module x; /* endmodule */"), "")
        code = "module wrong_name; endmodule\nmodule helper; endmodule\n"
        self.assertEqual(extract("Answer:\n```verilog\n" + code + "```"), code)
        self.assertEqual(extract("assign a=b;"), "")
        clock = "`timescale 1ns/1ps\nmodule x; endmodule\n"
        self.assertEqual(extract_case(clock, "RTLLM-GEN-045"), clock)
        self.assertNotIn("timescale", extract_case(clock, "RTLLM-GEN-046"))

    def test_line_endings(self):
        self.assertTrue(matches(b"a\r\n", digest(b"a\n")))
        self.assertFalse(matches(b"b\n", digest(b"a\n")))

    def test_bundled_corpus(self):
        stage.verify_assets()
        self.assertEqual(len(list(CASES.glob("*/prompt.md"))), 50)
        for i in FULL:
            case, instruction = task(i)
            prompt = CASES / case["id"] / "prompt.md"
            self.assertEqual(instruction, prompt.read_text(encoding="utf-8").removesuffix("\n"))


    def test_visible_spec(self):
        for i in FULL:
            case, prompt = task(i)
            self.assertIn("module " + case["target_module"], prompt)
            self.assertNotIn("VAI_CONTRACT_OK", prompt)
            self.assertNotIn("testbench.v", prompt)
            checked, tests = suite(i)
            self.assertEqual(checked["id"], case["id"])
            self.assertTrue(tests)
        self.assertNotIn("remain set to 1", task(39)[1])
        self.assertEqual(set(suite(40)[1]), {"contract"})
        self.assertIn("reference.txt", suite(38)[0]["local_data"])
        self.assertIn("module freq_divbyodd #(parameter NUM_DIV=5)", task(37)[1])
        self.assertEqual([i for i in FULL if set(suite(i)[1]) == {"contract"}],
                         [3,5,6,7,17,18,19,20,21,22,28,30,36,37,40,42,43,44])

    def test_offline_report(self):
        self.check_report(False)

    def test_base_report(self):
        self.check_report(True)

    def check_report(self, base_mode):
        manifest = dict(image="img", profile=stage.PROFILE, samples=20, jobs={}, modes={})
        if base_mode:
            manifest.update(mode="base", jobs=stage.base_jobs())
        records = {}
        root = Path("trial")
        code = "module x; endmodule\n"
        for n in FULL:
            cid = f"RTLLM-GEN-{n:03}"
            manifest["modes"][cid] = ["contract"]
        for seed in stage.SEEDS:
            for name in stage.ORDER:
                job = dict(seed=seed, step=1335, revision="v", adapter_sha256=str(seed),
                           config_sha256="cfg", model=name, lr=0.001)
                if base_mode:
                    job = dict(manifest["jobs"][f"s{seed}/{name}"], seed_stride=100)
                    del job["lr"]
                else:
                    manifest["jobs"][f"s{seed}/{name}"] = job
                base = root / f"s{seed}"
                folder = base / stage.PROFILE / name
                records[folder / "summary.json"] = dict(series=dict(job, seed_base=173000+10000*seed),
                    samples=20, profile=stage.PROFILE,
                    image="img", metrics={k: 1 for k in stage.METRICS})
                for n in FULL:
                    cid = f"RTLLM-GEN-{n:03}"
                    spec = dict(job, case=cid, sampling_seed=173000 + 10000*seed + n)
                    records[base / name / (cid + ".json")] = dict(spec=spec, outputs=[dict(text=code)]*20,
                                                                  batch_seconds=1, peak_allocated_bytes=1)
                    result = dict(case_id=cid, verdict="pass", checks={"compile": {"status":"pass"}})
                    for j in range(20):
                        records[folder / cid / f"{j}.json"] = dict(image="img", code=code, compiled=True,
                                                                  passed=True, tests={"contract":result})
        with patch.object(stage, "read", records.__getitem__), patch.object(stage, "table") as output:
            stage.report(root, manifest)
            self.assertEqual([len(c.args[1]) for c in output.call_args_list], [1000, 20, 4])
            records[root / "s0" / stage.PROFILE / stage.ORDER[0] / "RTLLM-GEN-001/0.json"]["tests"] = {}
            with self.assertRaises(ValueError):
                stage.report(root, manifest)


if __name__ == "__main__":
    unittest.main()
