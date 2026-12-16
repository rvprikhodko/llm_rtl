"""Re-score saved RWKV LoRA checkpoints without inference-time weight rescaling."""
import argparse
import json
import math
from pathlib import Path

import torch

from train_lora import evaluate, file_sha256, load_jsonl, prepare_examples


MODEL = "rwkv-4-1.5b"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def select(args):
    main = args.runs_dir / "main" / MODEL
    folders = [main / f"s{s}" for s in args.seeds] if args.seeds else sorted(main.glob("s[0-9]*"))
    if not folders:
        raise ValueError(f"No seed directories under {main}")
    if args.include_lr:
        trials = sorted((args.runs_dir / "lr_search" / MODEL).glob("lr_*/run_manifest.json"))
        if not trials:
            raise ValueError("No LR trials found")
        folders.extend(p.parent for p in trials)
    for folder in folders:
        manifest = read(folder / "run_manifest.json")
        if manifest["model_type"] != "rwkv":
            raise ValueError(f"Unexpected model in {folder}")
        rows = load_jsonl(folder / "checkpoints" / "index.jsonl")
        if folder.parent != main:
            rows = [r for r in rows if "final" in r["reason"].split("+")]
        elif args.steps:
            rows = [r for r in rows if r["step"] in args.steps]
            missing = set(args.steps) - {r["step"] for r in rows}
            if missing:
                raise ValueError(f"{folder}: missing steps {sorted(missing)}")
        if not rows:
            raise ValueError(f"No matching checkpoints in {folder}")
        for row in rows:
            yield folder, manifest, row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs-dir", type=Path, required=True)
    parser.add_argument("--seeds", type=int, nargs="+", help="Default: all recorded seeds")
    parser.add_argument("--steps", type=int, nargs="+", help="Default: every indexed main checkpoint")
    parser.add_argument("--include-lr", action="store_true", help="Also score final LR trial checkpoints")
    parser.add_argument("--val-file", type=Path, help="Relocated copy of the original validation file")
    parser.add_argument("--force", action="store_true", help="Recompute previously scored checkpoints")
    args = parser.parse_args()
    jobs = list(select(args))
    first = jobs[0][1]
    cfg = first["config"]
    val_path = args.val_file or Path(cfg["val_file"])
    digest = file_sha256(val_path)
    keys = ("model", "revision", "model_kwargs", "prompt_template", "max_len", "add_bos",
            "bf16", "pass_attention_mask", "micro_batch_size")
    for folder, manifest, row in jobs:
        if manifest["val_file_sha256"] != digest:
            raise ValueError(f"{folder}: validation SHA256 mismatch for {val_path}. "
                             "Use --val-file with the original validation split.")
        if any(manifest["config"].get(k) != cfg.get(k) for k in keys):
            raise ValueError(f"Incompatible evaluation configuration in {folder}")

    from peft import LoraConfig, get_peft_model, get_peft_model_state_dict, set_peft_model_state_dict
    from safetensors.torch import load_file
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(cfg["model"], revision=cfg["revision"])
    pad_id = tokenizer.pad_token_id if tokenizer.pad_token_id is not None else tokenizer.eos_token_id
    val, _, dropped = prepare_examples(load_jsonl(val_path), tokenizer, cfg["prompt_template"],
                                       cfg["max_len"], cfg.get("add_bos", False))
    if not val or any(len(val) != m["val_examples"] or dropped != m["val_dropped_no_targets"]
                      for _, m, _ in jobs):
        raise ValueError("Validation example selection differs from training")

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    amp = torch.bfloat16 if device.type == "cuda" and cfg.get("bf16", True) else None
    kwargs = dict(cfg["model_kwargs"], rescale_every=0)
    output = args.runs_dir / "revalidation" / MODEL
    model = None
    scores = {}
    print(f"{len(jobs)} checkpoints, {len(val)} examples, device={device}, rescale_every=0", flush=True)
    for i, (folder, manifest, row) in enumerate(jobs, 1):
        checkpoint = folder / "checkpoints" / row["checkpoint"]
        weights = checkpoint / "adapter_model.safetensors"
        dest = output / folder.name / (row["checkpoint"] + ".json")
        info = dict(step=row["step"], epoch=row["epoch"], lr=manifest["config"]["lr"],
                    original_val_loss=row["val_loss"], rescale_every=0, val_file_sha256=digest,
                    adapter_sha256=file_sha256(weights), revision=cfg["revision"], dtype=str(amp or torch.float32))
        adapter = read(checkpoint / "adapter_config.json")
        # PEFT serializes a set, so the order varies between training processes.
        adapter["target_modules"] = sorted(adapter["target_modules"])
        info["adapter_config_sha256"] = file_sha256(checkpoint / "adapter_config.json")
        old = read(dest) if dest.exists() and not args.force else {}
        if old and all(old.get(k) == v for k, v in info.items()):
            loss = old["val_loss"]
        else:
            if model is None:
                if device.type == "cuda" and kwargs["context_length"] > 1024:
                    import transformers.models.rwkv.modeling_rwkv as rwkv
                    from rwkv_cuda import load_rwkv_cuda
                    rwkv.rwkv_cuda_kernel = load_rwkv_cuda(kwargs["context_length"])
                base = AutoModelForCausalLM.from_pretrained(cfg["model"], revision=cfg["revision"],
                                                           dtype=amp or torch.float32, **kwargs)
                base.config.use_cache = False
                if base.config.model_type != "rwkv" or base.config.rescale_every != 0:
                    raise ValueError("Expected RWKV with rescaling disabled")
                model = get_peft_model(base, LoraConfig.from_pretrained(str(checkpoint))).to(device)
                expected = set(get_peft_model_state_dict(model))
                reference = adapter
            state = load_file(str(weights))
            if adapter != reference or set(state) != expected:
                raise ValueError(f"Incompatible LoRA configuration or incomplete weights in {checkpoint}")
            set_peft_model_state_dict(model, state)
            loss = evaluate(model, val, cfg, pad_id, device, amp)
            if not math.isfinite(loss):
                raise ValueError(f"Non-finite loss for {checkpoint}")
            dest.parent.mkdir(parents=True, exist_ok=True)
            tmp = dest.with_suffix(".tmp")
            tmp.write_text(json.dumps(dict(info, val_loss=loss), indent=2), encoding="utf-8")
            tmp.replace(dest)
        print(f"[{i}/{len(jobs)}] {folder.name}/{row['checkpoint']} "
              f"val_loss {row['val_loss']:.5f} -> {loss:.5f}", flush=True)
        if folder.name.startswith("lr_"):
            scores[info["lr"]] = loss
    if scores:
        print(f"Best revalidated LR: {min(scores, key=scores.get):g}")


if __name__ == "__main__":
    main()
