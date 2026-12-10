"""Build the official RWKV WKV kernels for a configurable sequence length."""

import hashlib
import os
import re
from pathlib import Path
from types import SimpleNamespace
from urllib.request import urlopen

import torch
from filelock import FileLock
from torch.utils.cpp_extension import load


SOURCE_REVISION = "5fe9dbb3d45f6f2652958c1f70e5381891fa7aa0"
SOURCE_URL = f"https://raw.githubusercontent.com/huggingface/kernels-community/{SOURCE_REVISION}"
FUNCTIONS = (
    "forward", "forward_bf16", "forward_with_state", "forward_with_state_bf16",
    "backward", "backward_bf16",
)


def load_rwkv_cuda(max_seq_length):
    """Compile once per PyTorch/CUDA/GPU combination and keep artifacts in HF_HOME."""
    if max_seq_length < 1:
        raise ValueError("RWKV kernel sequence length must be positive")
    root = Path(os.environ.get("HF_HOME", str(Path.home() / ".cache/huggingface")))
    sources = root / "rwkv-source" / SOURCE_REVISION
    sources.mkdir(parents=True, exist_ok=True)
    with FileLock(str(sources / "download.lock")):
        for relative in (
            "rwkv/torch-ext/torch_binding.cpp", "rwkv/rwkv/wkv_cuda.cu",
            "rwkv/rwkv/wkv_cuda_bf16.cu", "rwkv/CARD.md", "rwkv/build.toml",
        ):
            destination = sources / Path(relative).name
            if not destination.exists():
                with urlopen(f"{SOURCE_URL}/{relative}", timeout=120) as response:
                    payload = response.read()
                temporary = destination.with_suffix(destination.suffix + ".tmp")
                temporary.write_bytes(payload)
                temporary.replace(destination)

        # Keep the upstream tensor wrappers and CUDA sources. Replace only the
        # kernel-hub registration with the standard PyTorch extension bindings.
        binding = (sources / "torch_binding.cpp").read_text(encoding="utf-8")
        marker = "TORCH_LIBRARY_EXPAND(TORCH_EXTENSION_NAME, ops)"
        if marker not in binding or '#include "registration.h"' not in binding:
            raise RuntimeError("Unexpected RWKV source bindings")
        binding = binding.split(marker)[0].replace(
            '#include "registration.h"', "#include <torch/extension.h>"
        )
        # CUDA writes one decay/first gradient per batch row. Transformers
        # supplies a channel vector, so reduce the temporary B x C buffers.
        def batch_gradients(match):
            block = match.group(0)
            block = block.replace(
                "    const int C = k.size(2);",
                "    const int C = k.size(2);\n"
                "    auto gw_batch = torch::empty({B, C}, gw.options());\n"
                "    auto gu_batch = torch::empty({B, C}, gu.options());",
            )
            block = block.replace("gw.data_ptr<", "gw_batch.data_ptr<")
            block = block.replace("gu.data_ptr<", "gu_batch.data_ptr<")
            return block[:-2] + "    gw.copy_(gw_batch.sum(0));\n    gu.copy_(gu_batch.sum(0));\n}\n"

        binding, count = re.subn(
            r"void backward(?:_bf16)?\([^)]*\) \{.*?\n}\n", batch_gradients, binding, flags=re.DOTALL
        )
        if count != 2:
            raise RuntimeError("Unexpected RWKV backward bindings")
        binding += "\nPYBIND11_MODULE(TORCH_EXTENSION_NAME, m) {\n"
        for function in FUNCTIONS:
            binding += f'    m.def("{function}", &{function});\n'
        binding += "}\n"
        local_binding = sources / "binding_local.cpp"
        if not local_binding.exists() or local_binding.read_text(encoding="utf-8") != binding:
            local_binding.write_text(binding, encoding="utf-8")

    capability = torch.cuda.get_device_capability()
    architecture = f"{capability[0]}.{capability[1]}"
    # Include the toolchain and source identity in the persistent build path.
    binding_hash = hashlib.sha256(binding.encode()).hexdigest()
    identity = f"{torch.__version__}:{torch.version.cuda}:{architecture}:{SOURCE_REVISION}:{max_seq_length}:{binding_hash}"
    tag = hashlib.sha256(identity.encode()).hexdigest()[:16]
    build = root / "rwkv-build" / tag
    build.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("MAX_JOBS", "2")
    previous_architecture = os.environ.get("TORCH_CUDA_ARCH_LIST")
    os.environ["TORCH_CUDA_ARCH_LIST"] = architecture
    print(f"Loading RWKV CUDA source kernel, Tmax={max_seq_length}, revision={SOURCE_REVISION}", flush=True)
    try:
        extension = load(
            name=f"rwkv_wkv_{tag}",
            sources=[str(sources / name) for name in (
                "binding_local.cpp", "wkv_cuda.cu", "wkv_cuda_bf16.cu"
            )],
            extra_cflags=["-O3"],
            extra_cuda_cflags=["-O3", "--use_fast_math", f"-DTmax={max_seq_length}"],
            build_directory=str(build),
            verbose=True,
        )
    finally:
        if previous_architecture is None:
            os.environ.pop("TORCH_CUDA_ARCH_LIST", None)
        else:
            os.environ["TORCH_CUDA_ARCH_LIST"] = previous_architecture

    def checked(function):
        def invoke(*args):
            length = args[2].shape[1]
            if length > max_seq_length:
                raise ValueError(f"RWKV kernel Tmax={max_seq_length}, requested {length} tokens")
            return function(*args)
        return invoke

    return SimpleNamespace(
        **{name: checked(getattr(extension, name)) for name in FUNCTIONS},
        max_seq_length=max_seq_length,
        compiled_max_seq_length=max_seq_length,
        source_revision=SOURCE_REVISION,
    )
