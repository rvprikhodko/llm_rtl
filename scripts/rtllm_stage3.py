"""Run from the repository root with host Python 3.10+ and Docker Desktop."""
import argparse
import csv
import json
import statistics
import subprocess
import sys
import traceback
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from evaluate_rtl import ASSETS, PROFILE, extract_case, pass_at_k, suite, verify_assets
from rtllm_pilot import (CASES, CORPUS, FULL, IMPORT, MODELS, ROOT, base_config,
                         base_identity, decoding, digest, read, task, write)

ORDER = [MODELS[i] for i in (0, 1, 3, 2)]
SEEDS = range(5)
SAMPLES = 20
DEFAULT_RUN = Path("runs/alternatives-20261211-130452")
DEFAULT_OUT = Path("runs/rtllm-stage3")
BASE_OUT = Path("runs/rtllm-base")
ENGINE = "llm-rtl-train:latest"
TEMPLATE = "### Instruction:\n{instruction}\n\n### Response:\n"
METRICS = ("compilation_rate", "pass@1", "pass@5", "pass@10")
PREVIOUS_PROFILE = "local-functional-v2"
LORA_ONLY_SOURCES = {
    "rtllm_stage3.py": "c50943b336344318b90ee702b89c5706d79e4e5690cbf794559b5ad9d8b850fb",
    "generate_rtl.py": "3d5068ccf3739ca0e4d0480d176561e4696496e4a3728b251afdeedfebda75a0",
    "rtllm_pilot.py": "77ecd4f0cf516177ae56e30316e106cf199d2564d01f92a87aaa56b2b886696b",
}
V2_SOURCES = {
    **LORA_ONLY_SOURCES,
    "rtllm_stage3.py": "e10672121092b01e9476b995e05889cae0b0cbd4a9781d3e5c9d308e940c16f5",
    "evaluate_rtl.py": "40e3df3bbc3d5bcd7c8b70efeaaf78174e54569f94d31914261faf2fcdf3fa06",
}


def sha(path):
    return digest(path.read_bytes())


def package():
    """Only benchmark dependencies. No weights, tokens, user data or Git history."""
    lock = verify_assets()
    paths = [ROOT / "NOTICE.md", CORPUS, ROOT / "README.md",
             ASSETS / "manifest.json", IMPORT, ROOT / "LICENSE"]
    paths.extend(ROOT / name for name in lock["files"])
    for case in read(IMPORT)["cases"]:
        paths.append(CASES / case["id"] / "prompt.md")
        paths.extend(CASES / case["id"] / name for name in case["files"])
    dest = Path("runs/transfer/rtllm-v6.zip")
    dest.parent.mkdir(parents=True, exist_ok=True)
    additions = [Path("scripts") / (name + ".py") for name in
                 ("generate_rtl", "evaluate_rtl", "rtllm_pilot", "rtllm_stage3")]
    additions += [Path("tests/rtllm_controls") / (name + ".v") for name in ("006", "007", "040")]
    additions += [Path("tests/test_rtllm_pilot.py"), Path("docs/rtllm_stage3.md"),
                  Path("docs/rtllm_corrections.md")]
    for archive, files in [(dest, paths), (dest.with_name("rtllm-stand.zip"), paths + additions)]:
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
            for path in sorted(set(files)):
                z.write(path, path.as_posix())
        with zipfile.ZipFile(archive) as z:
            if z.testzip() is not None:
                raise ValueError(f"Damaged archive: {archive}")
        print(archive, archive.stat().st_size, sha(archive))


def adapter_record(root, name, seed):
    folder = root / "main" / name / f"s{seed}"
    manifest = read(folder / "run_manifest.json")
    config = manifest["config"]
    reference = read(Path("configs/train") / (name + ".json"))
    step = manifest["total_steps"]
    if (config["seed"] != seed or config["model"] != reference["model"]
            or config["revision"] != reference["revision"] or config["prompt_template"] != TEMPLATE
            or config.get("add_bos", False) != reference.get("add_bos", False)
            or config["epochs"] != 3 or config["max_len"] != 2048
            or step != 1335 or read(folder / "summary.json")["step"] != step):
        raise ValueError(f"{folder}: expected matching final model, seed, revision, template and step 1335")
    cp = folder / "checkpoints" / f"step{step:06}"
    adapter = read(cp / "adapter_config.json")
    if (adapter["base_model_name_or_path"] != config["model"] or adapter["r"] != manifest["lora_rank"]
            or sorted(adapter["target_modules"]) != sorted(manifest["lora_targets"])):
        raise ValueError(f"{cp}: inconsistent LoRA configuration")
    weights = cp / "adapter_model.safetensors"
    with weights.open("rb") as f:
        size = int.from_bytes(f.read(8), "little")
        if not 0 < size < 8_000_000:
            raise ValueError(f"{weights}: invalid header")
        header = json.loads(f.read(size))
    tensors = [v for k, v in header.items() if k != "__metadata__"]
    if not tensors or max(t["data_offsets"][1] for t in tensors) + 8 + size != weights.stat().st_size:
        raise ValueError(f"{weights}: incomplete weights")
    return dict(model=config["model"], seed=seed, step=step, revision=config["revision"], lr=config["lr"],
                train=manifest["train_file_sha256"], val=manifest["val_file_sha256"],
                adapter_sha256=sha(weights), config_sha256=sha(cp / "adapter_config.json"),
                trainable=manifest["trainable_params"], rank=manifest["lora_rank"])


def candidates():
    for root in (Path("runs"), Path("experiments")):
        for p in root.rglob("s0/run_manifest.json"):
            if p.parent.parent.name != MODELS[0]:
                continue
            folder = p.parents[3]
            done = [seed for seed in SEEDS if (folder / "main" / MODELS[0] / f"s{seed}" /
                    "checkpoints/step001335/adapter_model.safetensors").is_file()]
            print(f"--pythia-dir {folder.as_posix()}   LR={read(p)['config']['lr']}   seeds={done}")


def lora_jobs(args):
    jobs, errors = {}, []
    for name in ORDER:
        root = args.pythia_dir if name == MODELS[0] else args.runs_dir
        for seed in SEEDS:
            try:
                entry = adapter_record(root, name, seed)
                jobs[f"s{seed}/{name}"] = entry
            except (OSError, KeyError, ValueError) as err:
                errors.append(f"{name} s{seed}: {err}")
    if errors:
        raise ValueError("Incomplete series:\n" + "\n".join(errors))
    if len({(v["train"], v["val"]) for v in jobs.values()}) != 1:
        raise ValueError("Training or validation split differs between runs")
    for name in ORDER:
        records = [jobs[f"s{s}/{name}"] for s in SEEDS]
        if len({r["adapter_sha256"] for r in records}) != len(records):
            raise ValueError(f"Duplicated adapter across seeds: {name}")
        if len({(r["lr"], r["rank"]) for r in records}) != 1:
            raise ValueError(f"LR or rank differs across seeds: {name}")
        print(f"{name}: 5 adapters, LR={records[0]['lr']}, rank={records[0]['rank']}")
    if jobs["s0/" + MODELS[0]]["lr"] != args.pythia_lr:
        raise ValueError("Unexpected Pythia LR. Check the directory with 'find' or explicitly set --pythia-lr")
    rw = args.runs_dir / "revalidation" / MODELS[2]
    results = {}
    for seed in SEEDS:
        path = rw / f"s{seed}/step001335.json"
        if path.exists():
            result = read(path)
            if result["rescale_every"] != 0 or result["adapter_sha256"] != jobs[f"s{seed}/{MODELS[2]}"]["adapter_sha256"]:
                raise ValueError(f"Revalidation mismatch: {path}")
            results[f"s{seed}"] = result["val_loss"]
    print(f"RWKV revalidation: {len(results)}/5. Using final steps, no selection by validation loss.")
    return jobs


def base_jobs():
    jobs = {}
    for name in ORDER:
        cfg = base_config(name)
        if cfg["prompt_template"] != TEMPLATE or cfg["max_len"] != 2048 or not cfg["revision"]:
            raise ValueError(f"{name}: expected pinned model, stage-3 template and context 2048")
        for seed in SEEDS:
            jobs[f"s{seed}/{name}"] = dict(base_identity(cfg, seed), lr=None,
                                          **decoding(cfg, name == MODELS[2], SAMPLES, 1024))
        print(f"{name}: base without LoRA, revision={cfg['revision']}, 5 sampling seeds")
    return jobs


def plan(args):
    lock = verify_assets()
    jobs = base_jobs() if args.base else lora_jobs(args)
    image = subprocess.check_output(["docker", "image", "inspect", ENGINE, "--format", "{{.Id}}"], text=True).strip()
    inputs, modes = {}, {}
    for i in FULL:
        case, tests = suite(i)
        inputs[case["id"]] = digest(json.dumps([task(i)[1], case, tests], sort_keys=True).encode())
        modes[case["id"]] = sorted(tests)
    sources = {f.name: digest(f.read_bytes().replace(b"\r\n", b"\n")) for f in
               [Path(__file__), *(Path("scripts") / x for x in
                 ("generate_rtl.py", "evaluate_rtl.py", "rtllm_pilot.py", "rwkv_cuda.py"))]}
    for control in ("006", "007", "040"):
        f = Path("tests/rtllm_controls") / (control + ".v")
        sources[f.name] = digest(f.read_bytes().replace(b"\r\n", b"\n"))
    sources["engine.py"] = lock["files"]["evaluation/rtllm-v6/engine.py"]
    manifest = dict(jobs=jobs, image=image, inputs=inputs, modes=modes, sources=sources,
                    profile=PROFILE, samples=SAMPLES, snapshot=read(CORPUS)["snapshot"])
    if args.base:
        manifest["mode"] = "base"
    return manifest


def execute(cmd, log):
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a", encoding="utf-8") as file:
        print(" ".join(map(str, cmd)), file=file, flush=True)
        subprocess.run(cmd, stdout=file, stderr=subprocess.STDOUT, check=True)


def generation(args, seed, models):
    return ["docker", "compose", "run", "--rm", "-T", "--no-deps", "--pull", "never",
            "-e", "HF_HUB_OFFLINE=1", "-e", "HF_HUB_DISABLE_PROGRESS_BARS=1", "llm",
            "python", "-B", "-u", "scripts/generate_rtl.py", "--stage2",
            *(["--base"] if args.base else ["--pythia-dir", args.pythia_dir.as_posix(),
                                             "--runs-dir", args.runs_dir.as_posix()]),
            "--out", (args.out / f"s{seed}").as_posix(), "--seed", str(seed),
            "--sampling-seed", str(173000 + 10000 * seed), "--models", *models]


def evaluation(folder):
    return [sys.executable, "-B", "-u", "scripts/evaluate_rtl.py", "--stage2", "--out", str(folder)]


def compatible_v2(old, current):
    """Only allow the known evaluator upgrade. Never relax generation checks."""
    if current.get("mode") == "base":
        return False
    sources = dict(current["sources"])
    sources.pop("engine.py")
    sources.update(V2_SOURCES)
    return old == dict(current, profile=PREVIOUS_PROFILE, sources=sources)


def check(args):
    manifest = plan(args)
    out = args.out
    path = out / "manifest.json"
    previous = read(path) if path.exists() else None
    upgrade = previous is not None and compatible_v2(previous, manifest)
    legacy_lora = not args.base and previous == dict(
        manifest, sources={**manifest["sources"], **LORA_ONLY_SOURCES})
    if path.exists() and previous != manifest and not (upgrade or legacy_lora):
        raise ValueError(f"{path}: inputs changed. Use a fresh --out")
    if not path.exists() and any((out / f"s{s}").exists() for s in SEEDS):
        raise ValueError("Existing seed directories without a series manifest")
    logs = out / "logs"
    if not path.exists() or upgrade or legacy_lora:
        if upgrade:
            print("Reusing v2 generations. Rechecking all grades under", PROFILE, flush=True)
            backup = out / "manifest-v2.json"
            if backup.exists() and read(backup) != previous:
                raise ValueError(f"Different legacy manifest: {backup}")
            write(backup, previous)
        if legacy_lora:
            write(out / "manifest-before-base-support.json", previous)
        print("Checking controls and GPU. See", logs, flush=True)
        execute(evaluation(out) + ["--controls"], logs / "controls.log")
        execute(generation(args, 0, ORDER) + ["--preflight"], logs / "gpu.log")
        write(path, manifest)
    if not args.base:
        rw = args.runs_dir / "revalidation" / MODELS[2]
        write(out / "rwkv_revalidation.json", {p.parent.name: read(p) for p in rw.glob("s*/step001335.json")})
    print("Preflight passed", flush=True)
    return manifest


def run(args):
    data = check(args)
    out = args.out
    logs = out / "logs"
    failures = []
    futures = {}
    with ThreadPoolExecutor(max_workers=1) as pool:
        for seed in SEEDS:
            for model in ORDER:
                key = f"s{seed}-{model}"
                print("Generating", key, flush=True)
                try:
                    execute(generation(args, seed, [model]), logs / (key + "-generate.log"))
                except subprocess.CalledProcessError:
                    failures.append(key + "-generate")
                    print("Generation failed:", key, flush=True)
                    continue
                futures[key] = pool.submit(execute, evaluation(out / f"s{seed}") + ["--models", model],
                                           logs / (key + "-evaluate.log"))
        for key, future in futures.items():
            try:
                future.result()
            except Exception:
                failures.append(key + "-evaluate")
                traceback.print_exc()
    if failures:
        raise RuntimeError(f"Retry the same command. Check {logs}: {failures}")
    report(out, data)
    export(out)


def table(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def report(out, manifest):
    """Recompute every score from saved simulation results without Docker or model files."""
    profile = manifest["profile"]
    if profile not in (PREVIOUS_PROFILE, PROFILE) or manifest["samples"] != SAMPLES:
        raise ValueError("Unexpected evaluation profile or sample count")
    rows, details = [], []
    for model in ORDER:
        for seed in SEEDS:
            run = out / f"s{seed}"
            folder = run / profile / model
            summary = read(folder / "summary.json")
            job = manifest["jobs"][f"s{seed}/{model}"]
            if manifest.get("mode") == "base":
                expected = {k: v for k, v in job.items() if k != "lr"}
                expected.update(seed_stride=100, seed_base=173000 + 10000 * seed)
                if summary["series"] != expected or job["adapter_sha256"] is not None:
                    raise ValueError(f"Incorrect base generation settings: {folder}")
            if (summary["profile"] != profile or summary["image"] != manifest["image"] or summary["samples"] != SAMPLES or
                    any(summary["series"][k] != job[k] for k in
                        ("seed", "step", "revision", "adapter_sha256", "config_sha256", "model"))):
                raise ValueError(f"Incorrect series: {folder}")
            scores = []
            for n in FULL:
                cid = f"RTLLM-GEN-{n:03}"
                batch = read(run / model / (cid + ".json"))
                spec = batch["spec"]
                if (spec["case"] != cid or len(batch["outputs"]) != SAMPLES
                        or spec["sampling_seed"] != 173000 + 10000 * seed + n
                        or any(spec[k] != v for k, v in summary["series"].items() if k != "seed_base")):
                    raise ValueError(f"Invalid generated batch: {model} s{seed} {cid}")
                attempts = [read(folder / cid / f"{i}.json") for i in range(SAMPLES)]
                for raw, grade in zip(batch["outputs"], attempts):
                    tests = grade["tests"]
                    expected = manifest["modes"][cid] if grade["code"] else []
                    compiled_ok = bool(tests) and all(t["checks"].get("compile", {}).get("status") == "pass"
                                                      for t in tests.values())
                    passed_ok = bool(tests) and all(t["verdict"] == "pass" for t in tests.values())
                    if (grade["image"] != manifest["image"] or
                            sorted(tests) != expected or grade["compiled"] != compiled_ok or
                            grade["passed"] != passed_ok or (passed_ok and not compiled_ok) or
                            any(t["case_id"] != cid or t["verdict"] not in ("pass", "fail") for t in tests.values()) or
                            grade["code"] != extract_case(raw["text"], cid)):
                        raise ValueError(f"Incorrect grade: {folder / cid}")
                c = sum(x["passed"] for x in attempts)
                compiled = sum(x["compiled"] for x in attempts)
                if c > compiled:
                    raise ValueError(f"Inconsistent test counts: {folder / cid}")
                score = dict(compilation_rate=compiled / SAMPLES)
                for k in (1, 5, 10):
                    score[f"pass@{k}"] = pass_at_k(SAMPLES, c, k)
                scores.append(score)
                details.append(dict(model=model, seed=seed, case=cid, compiled=compiled, passed=c,
                                    samples=SAMPLES, seconds=batch["batch_seconds"],
                                    peak_bytes=batch["peak_allocated_bytes"], **score))
            means = {k: statistics.mean(s[k] for s in scores) for k in METRICS}
            if any(abs(summary["metrics"][k] - v) > 1e-10 for k, v in means.items()):
                raise ValueError(f"Recomputed scores disagree: {folder}")
            rows.append(dict(model=model, seed=seed, lr=job["lr"], **means))
    totals = []
    for model in ORDER:
        stats = {"model": model}
        for metric in METRICS:
            values = [r[metric] for r in rows if r["model"] == model]
            stats[metric] = statistics.mean(values)
            stats[metric + "_sd"] = statistics.stdev(values)
        totals.append(stats)
    table(out / "cases.csv", details)
    table(out / "seeds.csv", rows)
    table(out / "comparison.csv", totals)
    print(out / "comparison.csv", flush=True)


def export(out):
    dest = out.parent / (out.name + ".zip")
    tmp = dest.with_suffix(".zip.tmp")
    profile = read(out / "manifest.json")["profile"]
    roots = {"logs", profile, *(f"s{s}" for s in SEEDS)}
    files = {"manifest.json", "rwkv_revalidation.json", "comparison.csv", "seeds.csv", "cases.csv"}
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(out.rglob("*")):
            rel = path.relative_to(out)
            if len(rel.parts) > 1 and rel.parts[1].startswith("local-functional-") and rel.parts[1] != profile:
                continue
            if (rel.as_posix() in files or rel.parts[0] in roots) and path.is_file() and path.suffix in (".json", ".csv", ".log"):
                z.write(path, (Path(out.name) / path.relative_to(out)).as_posix())
    with zipfile.ZipFile(tmp) as z:
        if z.testzip() is not None:
            raise ValueError("Damaged result archive")
    tmp.replace(dest)
    print(dest, sha(dest))


def status(out):
    path = out / "manifest.json"
    profile = read(path)["profile"] if path.exists() else PROFILE
    print("Evaluation profile:", profile)
    total = graded = 0
    for seed in SEEDS:
        for model in ORDER:
            base = out / f"s{seed}"
            n = sum(len(read(f)["outputs"]) for f in (base / model).glob("RTLLM-GEN-*.json"))
            g = sum(1 for _ in (base / profile / model).glob("RTLLM-GEN-*/*.json"))
            total += n
            graded += g
            if n or g:
                print(f"s{seed} {model} generated={n} graded={g}")
    print(f"Completed batches: {total}/20000 outputs, {graded}/20000 grades")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["pack", "find", "check", "run", "status", "report", "export"])
    parser.add_argument("--out", type=Path)
    parser.add_argument("--base", action="store_true", help="Use pretrained models and runs/rtllm-base")
    parser.add_argument("--runs-dir", type=Path, default=DEFAULT_RUN)
    parser.add_argument("--pythia-dir", type=Path, default=Path("runs"))
    parser.add_argument("--pythia-lr", type=float, default=0.001)
    args = parser.parse_args()
    args.out = args.out or (BASE_OUT if args.base else DEFAULT_OUT)
    if args.base and args.command in ("check", "run") and args.out.resolve() == DEFAULT_OUT.resolve():
        parser.error("Choose a separate output directory for base models")
    if args.command == "pack":
        return package()
    if args.command == "find":
        return candidates()
    if args.command == "status":
        return status(args.out)
    if args.command in ("report", "export"):
        report(args.out, read(args.out / "manifest.json"))
        if args.command == "export":
            export(args.out)
        return
    for folder in (args.out, args.runs_dir, args.pythia_dir):
        if folder.is_absolute() or not folder.resolve().is_relative_to(Path.cwd()):
            parser.error("Use relative directories inside the repository mounted in Docker")
    if args.command == "check":
        check(args)
    else:
        run(args)


if __name__ == "__main__":
    main()
