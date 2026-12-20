from huggingface_hub import snapshot_download
from dotenv import load_dotenv
import os

load_dotenv()
snapshot_download(
    os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"),
    allow_patterns=["*.json", "model.safetensors", "vocab.txt"],
    ignore_patterns=["onnx/*", "openvino/*"],
    max_workers=2,
    token=False,
)
