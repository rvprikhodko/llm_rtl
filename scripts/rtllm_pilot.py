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


def base_config(name):
    cfg = read(Path("configs/train") / (name + ".json"))
    return {key: cfg[key] for key in ("model", "revision", "max_len", "prompt_template",
                                      "model_kwargs", "add_bos") if key in cfg}


def base_identity(cfg, seed):
    return dict(mode="base", model=cfg["model"], revision=cfg["revision"], seed=seed,
                step=None, adapter_sha256=None,
                config_sha256=digest(json.dumps(cfg, sort_keys=True).encode()))


def decoding(cfg, rwkv, samples, max_new_tokens):
    params = dict(do_sample=True, temperature=0.8, top_p=0.95, top_k=0,
                  max_new_tokens=max_new_tokens, use_cache=True, num_beams=1,
                  repetition_penalty=1.0, num_return_sequences=min(5, samples))
    kwargs = dict(cfg.get("model_kwargs", {}))
    if rwkv:
        # Cached one-token RWKV updates can mix batch elements in Transformers 5.27.
        kwargs["rescale_every"] = 0
        params["num_return_sequences"] = 1
    return dict(generation=params, samples=samples, model_kwargs=kwargs, add_bos=cfg.get("add_bos", False))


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
    if args.out is None:
        args.out = Path("runs/rtllm-stage2") if args.stage2 else OUTPUT
        if getattr(args, "base", False):
            args.out = args.out.with_name(args.out.name + "-base")
    if args.samples < 1 or len(set(args.cases)) != len(args.cases):
        parser.error("Use positive sample count and distinct task IDs")
    return args
