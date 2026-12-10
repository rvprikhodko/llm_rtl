"""Check Mamba and Mamba-2 CUDA forward and backward passes."""

import torch
from mamba_ssm import Mamba, Mamba2


def main():
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is unavailable inside the container")
    if not torch.cuda.is_bf16_supported():
        raise RuntimeError("The GPU does not support bf16")

    print(f"PyTorch {torch.__version__}; CUDA {torch.version.cuda}", flush=True)
    print(f"GPU: {torch.cuda.get_device_name(0)}", flush=True)

    for model_class in (Mamba, Mamba2):
        print(f"Checking {model_class.__name__}...", flush=True)
        model = model_class(d_model=128, d_state=64, d_conv=4, expand=2).cuda()
        inputs = torch.randn(2, 256, 128, device="cuda", requires_grad=True)

        with torch.autocast("cuda", dtype=torch.bfloat16):
            outputs = model(inputs)
            loss = outputs.float().square().mean()

        loss.backward()
        torch.cuda.synchronize()

        if not torch.isfinite(outputs).all().item():
            raise RuntimeError(f"{model_class.__name__}: non-finite output")
        if inputs.grad is None or not torch.isfinite(inputs.grad).all().item():
            raise RuntimeError(f"{model_class.__name__}: invalid input gradient")

        gradients = [p.grad for p in model.parameters() if p.grad is not None]
        if not gradients or not all(torch.isfinite(g).all().item() for g in gradients):
            raise RuntimeError(f"{model_class.__name__}: invalid parameter gradients")

        print(
            f"{model_class.__name__}: forward/backward OK; loss={loss.item():.6f}",
            flush=True,
        )
        del model, inputs, outputs, loss, gradients
        torch.cuda.empty_cache()

    print("All Mamba kernel checks passed", flush=True)


if __name__ == "__main__":
    main()
