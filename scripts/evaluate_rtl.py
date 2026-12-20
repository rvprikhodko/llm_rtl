"""Functional RTLLM evaluation with the pinned v6 benches in isolated CPU containers."""
import argparse
import csv
import json
import math
import re
import secrets
import subprocess
import time
from statistics import mean
from pathlib import Path

from rtllm_pilot import CASES, CORPUS, FULL, IMPORT, ROOT, arguments, digest, read, task, write

ASSETS = ROOT / "evaluation/rtllm-v6"
PROFILE = "local-functional-v2"


def matches(data, sha):
    lf = data.replace(b"\r\n", b"\n")
    return sha in (digest(data), digest(lf), digest(lf.replace(b"\n", b"\r\n")))


def verify_assets():
    lock_path = ASSETS / "manifest.json"
    pointer = CORPUS
    for path, sha in (
        (lock_path, "f1e8b7708578c595c29c526cc4581522c397d9ce5842b992cf5db8fd83529526"),
        (pointer, "7cbad1641fd5de887b6d89304be03627400486d0168d7e659cdb8903a7260276"),
    ):
        if not matches(path.read_bytes(), sha):
            raise ValueError(f"Unexpected benchmark revision: {path}")
    lock = read(lock_path)
    for name, sha in lock["files"].items():
        if not matches((ROOT / name).read_bytes(), sha):
            raise ValueError(f"Changed test asset {name}")
    source = IMPORT
    if not matches(source.read_bytes(), read(pointer)["manifest_sha256"]):
        raise ValueError("Corpus manifest changed")
    cases = read(source)["cases"]
    expected = {f"RTLLM-GEN-{i:03}" for i in FULL}
    actual = {p.parent.name for p in CASES.glob("*/prompt.md")}
    if actual != expected or {entry["id"] for entry in cases} != expected:
        raise ValueError(f"Unexpected RTLLM case list, different prompts: {actual ^ expected}")
    for i in FULL:
        task(i)
    if len(cases) != 50:
        raise ValueError("Expected 50 cases")
    for entry in cases:
        for name, sha in entry["files"].items():
            path = CASES / entry["id"] / name
            if not matches(path.read_bytes(), sha):
                raise ValueError(f"Changed case file: {path}")
    return lock

# Only input JSON and a read-only test engine enter this CPU container.
RUN = """
import contextlib, json, sys, runpy
from pathlib import Path
payload = json.load(sys.stdin)
for name, text in payload.items():
    p = Path(name)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
with contextlib.redirect_stdout(sys.stderr):
    runpy.run_path('/engine.py', run_name='__main__')
print(Path('/out/evaluation.json').read_text())
"""


def extract(text):
    # Remove presentation text. Never invent ports, rename modules or append an endmodule.
    code = re.sub(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"', lambda m: " " * len(m[0]),
                  text, flags=re.S)
    start = re.search(r"(?m)^[ \t]*module\s+", code)
    ends = list(re.finditer(r"\bendmodule\b", code))
    if not start or not ends or start.start() >= ends[-1].end():
        return ""
    return text[start.start():ends[-1].end()].strip() + "\n"


def extract_case(text, case_id):
    code = extract(text)
    if case_id == "RTLLM-GEN-045" and code:
        directive = re.search(r"(?m)^[ \t]*`timescale[^\n]*", text)
        if directive:
            code = directive.group().strip() + "\n" + code
    return code


def pass_at_k(n, c, k):
    if not (0 <= c <= n and 1 <= k <= n):
        raise ValueError("Invalid sample counts")
    return 1 - math.comb(n - c, k) / math.comb(n, k)


def suite(number):
    folder = CASES / f"RTLLM-GEN-{number:03}"
    case = read(folder / "case.json")
    spec = read(ASSETS / "registry.json")["cases"][case["id"]]
    ev = case["evaluation"]
    if not matches((folder / "case.json").read_bytes(), spec["source_case_sha256"]):
        raise ValueError(f"Changed case {folder}")
    path = ev["hidden_testbench"]
    bench = (folder / path).read_bytes()
    manifest = IMPORT
    if not matches(manifest.read_bytes(), read(CORPUS)["manifest_sha256"]):
        raise ValueError("Corpus manifest changed")
    files = next(c["files"] for c in read(manifest)["cases"] if c["id"] == case["id"])
    if not matches(bench, files[path]):
        raise ValueError(f"Unexpected upstream testbench for {folder}")
    # For adapted tasks the upstream bench is diagnostic only and may
    # contradict the published contract. Use the normative contract test.
    tests = {} if spec.get("upstream_authority") == "diagnostic_only" else {"upstream": bench.decode()}
    if spec["supplemental"]:
        tests["contract"] = (ASSETS / spec["supplemental"]).read_text(encoding="utf-8")
    if not tests:
        raise ValueError(f"No functional tests for {folder}")
    data = {}
    for file in (folder / ev["data_dir"]).glob("*"):
        if not matches(file.read_bytes(), files[file.relative_to(folder).as_posix()]):
            raise ValueError(f"Changed data {file}")
        data[file.name] = file.read_text(encoding="utf-8")
    if data:
        case["local_data"] = data
    return case, tests


def simulate(image, case, tests, code):
    if not code:
        return dict(compiled=False, passed=False, reason="no_complete_module", tests={})
    results = {}
    for mode, bench in tests.items():
        payload = {"/control/case.json": json.dumps(case),
                   "/control/request.json": json.dumps(dict(mode=mode, proof_token=secrets.token_hex(16),
                                                            allow_timescale=case["title"] == "clkgenerator",
                                                            run_synthesis=False)),
                   "/candidate/" + case["evaluation"]["source_files"][0]: code,
                   "/tests/testbench.sv": bench}
        payload.update({"/data/" + name: text for name, text in case.get("local_data", {}).items()})
        cmd = ["docker", "run", "--rm", "-i", "--network=none", "--read-only",
               "--user=1000:1000", "--cap-drop=ALL", "--security-opt=no-new-privileges",
               "--memory=768m", "--cpus=1", "--pids-limit=64", "--ulimit", "fsize=33554432:33554432",
               "--mount", f"type=bind,src={(ASSETS / 'engine.py').resolve()},dst=/engine.py,readonly"]
        for directory in ("control", "candidate", "tests", "workspace", "out", "data", "tmp"):
            cmd.extend(["--tmpfs", f"/{directory}:rw,noexec,nosuid,size=64m,mode=1777"])
        cmd.extend(["--entrypoint", "/opt/venv/bin/python", image, "-I", "-B", "-c", RUN])
        for attempt in range(3):
            proc = subprocess.run(cmd, input=json.dumps(payload).encode(), capture_output=True, timeout=120)
            if not proc.returncode:
                break
            if attempt == 2:
                raise RuntimeError(proc.stderr.decode(errors="replace"))
            time.sleep(5)
        result = json.loads(proc.stdout)
        if result["case_id"] != case["id"] or result["verdict"] not in ("pass", "fail"):
            raise ValueError("Inconclusive simulation")
        results[mode] = result
    compiled = all(r["checks"].get("compile", {}).get("status") == "pass" for r in results.values())
    return dict(compiled=compiled, passed=all(r["verdict"] == "pass" for r in results.values()),
                tests=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--controls", action="store_true", help="Only run known good and empty designs")
    parser.add_argument("--wait", type=int, default=0, help="Seconds to wait for each pending generation file")
    args = arguments(parser)
    image = subprocess.check_output(["docker", "image", "inspect", "llm-rtl-train:latest",
                                     "--format", "{{.Id}}"], text=True).strip()
    lock = verify_assets()
    suites = [suite(i) for i in args.cases]
    grades = args.out / PROFILE
    table = []
    mismatches = []
    for name in (["controls"] if args.controls else args.models):
        counts = []
        series = None
        for case, tests in suites:
            cid = case["id"]
            if args.controls:
                texts = [(CASES / cid / case[key] / case["evaluation"]["source_files"][0])
                         .read_text(encoding="utf-8") for key in ("oracle_project_dir", "project_dir")]
                if cid == "RTLLM-GEN-037":
                    # The stock empty stub lacks the parameter used by the contract bench.
                    texts[1] = task(37)[1].split("Use the following module interface:\n")[1].split("\nReturn only")[0] + "\nendmodule"
                if cid[-3:] in ("006", "007", "040"):
                    # Preserve the upstream oracle as a negative control for the supplemental test.
                    texts.append((Path("tests/rtllm_controls") / (cid[-3:] + ".v")).read_text(encoding="utf-8"))
            else:
                source = args.out / name / (cid + ".json")
                deadline = time.monotonic() + args.wait
                while not source.exists() and time.monotonic() < deadline:
                    time.sleep(2)
                batch = read(source)
                texts = [row["text"] for row in batch["outputs"]]
                if batch["spec"]["case"] != cid or len(texts) != args.samples:
                    raise ValueError(f"Unexpected batch for {cid}")
                spec = batch["spec"]
                instruction = task(int(cid[-3:]))[1]
                if spec["prompt"] != f"### Instruction:\n{instruction}\n\n### Response:\n":
                    raise ValueError(f"Unexpected prompt in {source}")
                identity = {k: v for k, v in spec.items() if k not in ("case", "prompt", "sampling_seed")}
                identity["seed_base"] = spec["sampling_seed"] - int(cid[-3:])
                if series is not None and series != identity:
                    raise ValueError(f"Mixed generation settings in {source}")
                series = identity
            results = []
            for idx, text in enumerate(texts):
                code = extract_case(text, cid)
                path = grades / name / cid / f"{idx}.json"
                key = digest(json.dumps([PROFILE, image, case, tests, code, lock["files"]["evaluation/rtllm-v6/engine.py"]]).encode())
                result = read(path) if path.exists() else {}
                if result.get("key") != key:
                    result = dict(key=key, image=image, code=code, **simulate(image, case, tests, code))
                    write(path, result)
                results.append(result)
            expected = [False, False, True] if len(texts) == 3 else [True, False]
            if args.controls and ([r["passed"] for r in results] != expected or
                                  not all(r["compiled"] for r in results)):
                mismatches.append(cid)
            counts.append(dict(case=cid, compiled=sum(r["compiled"] for r in results),
                               passed=sum(r["passed"] for r in results)))
            print(name, counts[-1], flush=True)
            if args.stage2 and not args.controls:
                write(grades / name / "progress.json", dict(cases=counts, samples=args.samples,
                                                            total_cases=len(suites)))
        if not args.controls:
            metrics = {f"pass@{k}": mean(pass_at_k(args.samples, row["passed"], k) for row in counts)
                       for k in (1, 5, 10) if k <= args.samples}
            metrics["compilation_rate"] = mean(row["compiled"] / args.samples for row in counts)
            write(grades / name / "summary.json", dict(profile=PROFILE, image=image, series=series, samples=args.samples,
                                                       cases=counts, metrics=metrics))
            table.append(dict(model=name, seed=series["seed"], step=series["step"],
                              attempts=len(counts) * args.samples, compiled=sum(c["compiled"] for c in counts),
                              passed=sum(c["passed"] for c in counts), **metrics,
                              **{c["case"]: c["passed"] for c in counts}))
            print(name, metrics, flush=True)
    if mismatches:
        raise RuntimeError(f"Control mismatch: {mismatches}, see {grades}")
    if len(table) > 1:
        with (grades / "comparison.csv").open("w", newline="", encoding="utf-8-sig") as file:
            writer = csv.DictWriter(file, fieldnames=list(table[0]))
            writer.writeheader()
            writer.writerows(table)


if __name__ == "__main__":
    main()
