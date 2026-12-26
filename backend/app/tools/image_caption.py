import os
from typing import Any, Dict, List

import polars as pl

from app.paths import resolve_input
from app.tools.base import BaseNode, ConfigurationError
from app.utils import gemini, local_ai

CLOUD = "Gemini (cloud, no GPU needed)"
SMALL, LARGE = "Qwen2-VL 2B (Fast / 4GB VRAM)", "Qwen2-VL 7B (High Quality / 8GB+ VRAM)"
PROMPT = "Describe this image in detail. If there is text, write it out. If there is a table, format it as a markdown table."
SCHEMA = {"ImagePath": pl.String, "ResolvedPath": pl.String, "Description": pl.String, "Dimensions": pl.String, "Format": pl.String}


class ImageCaptionNode(BaseNode):
    MANIFEST = {
        "id": "imageCaption",
        "name": "Image Ingest",
        "category": "ai",
        "icon": "Image",
        "description": "Turn pictures into text: describe them, read their text or pull out tables. Takes one image or a list of paths.",
        "inputs": [{"id": "input", "label": "Image paths", "optional": True}],
        "ui_schema": [
            {"field": "imagePath", "type": "file", "label": "Image", "default": "", "help": "Not needed when a list of image paths is connected."},
            {"field": "modelName", "type": "select", "label": "Model", "options": [CLOUD, SMALL, LARGE], "default": CLOUD},
            {"field": "api_key", "type": "password", "label": "Gemini API Key", "default": "", "placeholder": "Uses GEMINI_API_KEY if empty", "show_if": {"modelName": [CLOUD]}},
            {"field": "customPrompt", "type": "textarea", "label": "Question or Instruction", "default": PROMPT},
        ] + local_ai.fields({"modelName": [SMALL, LARGE]}),
    }

    def execute(self, inputs: Dict[str, Any]) -> pl.DataFrame:
        from PIL import Image
        paths = self._paths(inputs.get("input"))
        model = self.text("modelName", SMALL)
        prompt = self.text("customPrompt") or PROMPT
        if model == CLOUD:
            conn = gemini.client(self.secret("api_key"))
            describe = lambda path: gemini.generate(conn, gemini.DEFAULT_MODEL, prompt, path)
        else:
            describe = self._local(model, prompt)
        rows = []
        for i, raw in enumerate(paths, 1):
            self.check_cancelled()
            path = resolve_input(raw)
            if not os.path.isfile(path):
                self.log(f"Warning: image not found: {raw}")
                continue
            self.log(f"Image {i} of {len(paths)}: {os.path.basename(path)}")
            with Image.open(path) as image:
                size, kind = f"{image.width}x{image.height}", image.format or "Unknown"
            rows.append((raw, path, describe(path), size, kind))
        if not rows:
            raise RuntimeError("None of the images could be found.")
        return pl.DataFrame(rows, schema=SCHEMA, orient="row")

    def _paths(self, df: Any) -> List[str]:
        if df is not None:
            texts = [c for c, t in df.schema.items() if t == pl.String]
            column = next((c for c in ("ResolvedPath", "FilePath", "ImagePath") if c in texts), texts[0] if texts else None)
            if column is None:
                raise ConfigurationError("The incoming data has no column with image paths.")
            return [p for p in df[column].to_list() if p]
        if not self.text("imagePath"):
            raise ConfigurationError("Choose an image, or connect a list of image paths.")
        return [self.text("imagePath")]

    def _local(self, name: str, prompt: str) -> Any:
        local_ai.require()
        from qwen_vl_utils import process_vision_info
        from transformers import AutoProcessor, Qwen2VLForConditionalGeneration
        model_id = "Qwen/Qwen2-VL-7B-Instruct" if "7B" in name else "Qwen/Qwen2-VL-2B-Instruct"
        settings = [self.text("execution_mode"), self.text("gpu_vram", "Max Available"), self.text("precision", "FP16")]
        model, processor = local_ai.load("|".join([model_id, *settings]), lambda: (
            Qwen2VLForConditionalGeneration.from_pretrained(model_id, **local_ai.options(*settings)),
            AutoProcessor.from_pretrained(model_id, min_pixels=256 * 28 * 28, max_pixels=1024 * 28 * 28)), self.log)

        def describe(path: str) -> str:
            messages = [{"role": "user", "content": [{"type": "image", "image": path}, {"type": "text", "text": prompt}]}]
            text = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
            images, videos = process_vision_info(messages)
            batch = processor(text=[text], images=images, videos=videos, return_tensors="pt").to(model.device)
            output = model.generate(**batch, max_new_tokens=1024)
            return processor.batch_decode(output[:, batch.input_ids.shape[1]:], skip_special_tokens=True)[0].strip()
        return describe
