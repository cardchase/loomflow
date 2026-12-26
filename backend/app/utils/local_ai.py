"""Loads AI models that run on this computer. They need PyTorch, which is a large separate download."""
import gc
from typing import Any, Callable, Dict

INSTALL = "pip install torch torchvision transformers accelerate qwen-vl-utils pillow"
_loaded: Dict[str, Any] = {}


def require() -> None:
    """Installing gigabytes in the middle of a run surprised people, so now it is their call."""
    try:
        import torch  # noqa: F401
        import transformers  # noqa: F401
    except ImportError:
        raise RuntimeError(f"This option runs an AI model on your computer and needs extra packages. Install them once with: {INSTALL}")


def load(key: str, build: Callable[[], Any], log: Callable[[str], None]) -> Any:
    """Keep one model in memory at a time."""
    if key not in _loaded:
        _loaded.clear()
        gc.collect()
        import torch
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        log("Loading the model. The first time downloads it, which can take several minutes.")
        _loaded[key] = build()
    return _loaded[key]


def options(engine: str, vram: str, precision: str) -> Dict[str, Any]:
    import torch
    gpu = torch.cuda.is_available() and "CPU" not in engine
    if "NVIDIA" in engine and not gpu:
        raise RuntimeError("No NVIDIA GPU was found. Choose Auto or CPU.")
    # Half precision is slow or unsupported on most processors.
    out: Dict[str, Any] = {"dtype": torch.float16 if gpu and "FP16" in precision else torch.float32, "device_map": "auto" if gpu else "cpu"}
    if gpu and "Max" not in vram:
        out["max_memory"] = {0: vram, "cpu": "16GB"}
    return out


FIELDS = [
    {"field": "execution_mode", "type": "select", "label": "Run On", "options": ["Auto (GPU if available)", "NVIDIA GPU (CUDA)", "CPU Only"], "default": "Auto (GPU if available)"},
    {"field": "gpu_vram", "type": "select", "label": "Graphics Memory Limit", "options": ["Max Available", "2GB", "4GB", "6GB", "8GB", "12GB", "16GB", "24GB"], "default": "Max Available"},
    {"field": "precision", "type": "select", "label": "Precision", "options": ["FP16 (Fast/Low VRAM)", "FP32 (High VRAM)"], "default": "FP16 (Fast/Low VRAM)"},
]


def fields(show_if: Dict[str, Any]) -> list:
    return [{**f, "show_if": show_if, "advanced": True} for f in FIELDS]
