"""Generate sampled completions from a pinned base model or a saved LoRA checkpoint."""
import argparse
import gc
import time
import traceback
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from rtllm_pilot import FULL, arguments, base_config, base_identity, decoding, digest, read, task, write


def generate(args, name):
    adapter = None
    if args.base:
        cfg = base_config(name)
        rwkv_model = name.startswith("rwkv-")
        meta = base_identity(cfg, args.seed)
    else:
        root = args.pythia_dir if name.startswith("pythia") else args.runs_dir
        run = root / "main" / name / f"s{args.seed}"
        manifest = read(run / "run_manifest.json")
        cfg = manifest["config"]
        step = args.step or manifest["total_steps"]
        adapter = run / "checkpoints" / f"step{step:06}"
        rwkv_model = manifest["model_type"] == "rwkv"
        meta = dict(model=cfg["model"], revision=cfg["revision"], seed=args.seed, step=step,
                    adapter_sha256=digest((adapter / "adapter_model.safetensors").read_bytes()),
                    config_sha256=digest((adapter / "adapter_config.json").read_bytes()))
    meta.update(decoding(cfg, rwkv_model, args.samples, args.max_new_tokens))
    params, kwargs = meta["generation"], meta["model_kwargs"]
    if args.preflight and not (torch.cuda.is_available() and torch.cuda.is_bf16_supported()):
        raise RuntimeError("CUDA with BF16 required")
    jobs = []
    for number in args.cases:
        case, instruction = task(number)
        path = args.out / name / (case["id"] + ".json")
        spec = dict(meta, case=case["id"], sampling_seed=args.sampling_seed + number,
                    prompt=cfg["prompt_template"].format(instruction=instruction))
        if args.stage2:
            spec["seed_stride"] = 100
        if path.exists() and not args.preflight:
            saved = read(path)
            if saved["spec"] != spec or len(saved["outputs"]) != args.samples or any(
                    not isinstance(o["text"], str) for o in saved["outputs"]):
                raise ValueError(f"{path} differs. Select a new --out")
            continue
        jobs.append((path, spec))
    if not jobs:
        return
    print(f"Loading {name}: {len(jobs)} tasks", flush=True)
    if rwkv_model:
        import transformers.models.rwkv.modeling_rwkv as rwkv
        from rwkv_cuda import load_rwkv_cuda
        rwkv.rwkv_cuda_kernel = load_rwkv_cuda(kwargs["context_length"])
    tok = AutoTokenizer.from_pretrained(cfg["model"], revision=cfg["revision"])
    base = AutoModelForCausalLM.from_pretrained(cfg["model"], revision=cfg["revision"],
                                               dtype=torch.bfloat16, **kwargs)
    if adapter is None:
        if getattr(base, "peft_config", None) or any("lora_" in k for k, _ in base.named_parameters()):
            raise RuntimeError(f"Unexpected adapter in base model {name}")
        model = base.to("cuda").eval()
        print(f"Base model without LoRA: {name} @ {cfg['revision']}", flush=True)
    else:
        from peft import PeftModel, get_peft_model_state_dict
        from safetensors.torch import load_file
        model = PeftModel.from_pretrained(base, str(adapter)).to("cuda").eval()
        actual = get_peft_model_state_dict(model)
        weights = load_file(str(adapter / "adapter_model.safetensors"))
        if set(actual) != set(weights) or any(
                not torch.equal(actual[k].cpu(), v.to(actual[k].dtype)) for k, v in weights.items()):
            raise RuntimeError(f"Adapter tensors did not load exactly: {adapter}")
        del actual, weights
    if rwkv_model and base.config.rescale_every != 0:
        raise RuntimeError("RWKV rescaling must be disabled")
    if args.preflight:
        lengths = [len(tok(cfg["prompt_template"].format(instruction=task(i)[1]),
                           add_special_tokens=False)["input_ids"]) + int(meta["add_bos"]) for i in FULL]
        if max(lengths) + args.max_new_tokens > cfg["max_len"]:
            raise ValueError(f"{name}: context exceeded, longest input {max(lengths)}")
        for i in sorted({lengths.index(max(lengths)), 0}):
            ids = tok(cfg["prompt_template"].format(instruction=task(i+1)[1]), add_special_tokens=False).input_ids
            if meta["add_bos"]:
                ids.insert(0, tok.bos_token_id)
            x = torch.tensor([ids], device="cuda")
            with torch.inference_mode():
                y = model.generate(input_ids=x, attention_mask=torch.ones_like(x), pad_token_id=tok.eos_token_id,
                                   **dict(params, max_new_tokens=8, min_new_tokens=8))
            if y.shape != (params["num_return_sequences"], len(ids)+8):
                raise RuntimeError(f"Invalid decode shape: {y.shape}")
        print(f"Preflight OK: {name}, prompts={len(lengths)}, max={max(lengths)}, "
              f"GPU={torch.cuda.get_device_name()}, torch={torch.__version__}", flush=True)
        return
    for path, spec in jobs:
        ids = tok(spec["prompt"], add_special_tokens=False)["input_ids"]
        if meta["add_bos"]:
            ids.insert(0, tok.bos_token_id)
        if len(ids) + args.max_new_tokens > cfg["max_len"]:
            raise ValueError(f"{path}: prompt and completion exceed context")
        x = torch.tensor([ids], device="cuda")
        partial = path.with_suffix(".partial")
        result = dict(spec=spec, outputs=[], prompt_tokens=len(ids), batch_seconds=0, peak_allocated_bytes=0)
        if args.stage2 and partial.exists():
            result = read(partial)
            count = len(result["outputs"])
            if (result["spec"] != spec or count > args.samples or
                    (count < args.samples and count % params["num_return_sequences"]) or
                    any(not isinstance(o["text"], str) for o in result["outputs"])):
                raise ValueError(f"{partial} differs. Select a new --out")
        samples = result["outputs"]
        torch.manual_seed(spec["sampling_seed"])
        while len(samples) < args.samples:
            if args.stage2:
                torch.manual_seed(spec["sampling_seed"] + spec["seed_stride"] * len(samples))
            batch = min(params["num_return_sequences"], args.samples - len(samples))
            torch.cuda.synchronize()
            torch.cuda.reset_peak_memory_stats()
            start = time.perf_counter()
            with torch.inference_mode():
                outputs = model.generate(input_ids=x, pad_token_id=tok.eos_token_id,
                                         attention_mask=torch.ones_like(x),
                                         **dict(params, num_return_sequences=batch))
            torch.cuda.synchronize()
            result["batch_seconds"] += time.perf_counter() - start
            result["peak_allocated_bytes"] = max(result["peak_allocated_bytes"], torch.cuda.max_memory_allocated())
            if len(outputs) != batch:
                raise RuntimeError(f"Unexpected batch size for {path}")
            for output in outputs:
                row = output[len(ids):].tolist()
                eos = tok.eos_token_id in row
                if eos:
                    row = row[:row.index(tok.eos_token_id)]
                samples.append(dict(text=tok.decode(row, skip_special_tokens=True), tokens=len(row), eos=eos))
            if args.stage2:
                write(partial, result)
                print(f"{name} {spec['case']} {len(samples)}/{args.samples}", flush=True)
        if args.stage2:
            partial.replace(path)
        else:
            write(path, result)
        elapsed = result["batch_seconds"]
        print(f"{name} {spec['case']} {len(samples)} outputs, {elapsed:.1f}s", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight", action="store_true", help="Check all prompts and run short GPU decodes only")
    parser.add_argument("--runs-dir", type=Path, default=Path("runs/alternatives-20261211-130452"))
    parser.add_argument("--pythia-dir", type=Path, default=Path("experiments/runs"))
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--sampling-seed", type=int)
    parser.add_argument("--max-new-tokens", type=int, default=1024)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--step", type=int)
    mode.add_argument("--base", action="store_true", help="Load only pretrained weights without LoRA")
    args = arguments(parser)
    if args.sampling_seed is None:
        args.sampling_seed = 73000 if args.stage2 else 42000
    failed = []
    for name in args.models:
        try:
            generate(args, name)
        except Exception:
            traceback.print_exc()
            failed.append(name)
        gc.collect()
        torch.cuda.empty_cache()
    if failed:
        raise SystemExit(f"Failed: {failed}")
