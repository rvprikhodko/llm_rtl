"""Shared inputs for local RTLLM generation and functional evaluation."""
import hashlib
import json
from pathlib import Path

ROOT = Path("benchmarks/rtllm")
CASES = ROOT / "cases"
CORPUS = ROOT / "manifests/rtllm-corpus-v5.json"
IMPORT = ROOT / "manifests/import.json"
OUTPUT = Path("runs/rtllm-pilot-v2")
PILOT = [1, 11, 24, 33, 39]
FULL = list(range(1, 51))
MODELS = ["pythia-1.4b", "mamba-1.4b", "rwkv-4-1.5b", "zamba2-1.2b"]


def read(path):
    return json.loads(path.read_bytes())


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def task(number):
    folder = CASES / f"RTLLM-GEN-{number:03}"
    case = read(folder / "case.json")
    prompt = folder / "prompt.md"
    # The final newline belongs to the file, not to the training template.
    instruction = prompt.read_text(encoding="utf-8").removesuffix("\n")
    if case["id"] != folder.name or "module " + case["target_module"] not in instruction:
        raise ValueError(f"{prompt}: missing or mismatched module interface")
    return case, instruction


def arguments(parser):
    parser.add_argument("--models", nargs="+", choices=MODELS, default=MODELS)
    parser.add_argument("--cases", nargs="+", type=int, choices=FULL)
    parser.add_argument("--stage2", action="store_true", help="50 tasks, 20 samples, separate results")
    parser.add_argument("--samples", type=int)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    args.cases = args.cases or (FULL if args.stage2 else PILOT)
    if args.samples is None:
        args.samples = 20 if args.stage2 else 5
    args.out = args.out or (Path("runs/rtllm-stage2") if args.stage2 else OUTPUT)
    if args.samples < 1 or len(set(args.cases)) != len(args.cases):
        parser.error("Use positive sample count and distinct task IDs")
    return args
