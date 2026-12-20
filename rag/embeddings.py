import os

os.environ.setdefault("HF_HUB_OFFLINE", "1")
import logging
from functools import lru_cache
from threading import RLock

import numpy as np

from backend.config import cfg

lock = RLock()


@lru_cache(maxsize=1)
def model():
    if not cfg.embedding_model:
        return None
    try:
        from sentence_transformers import SentenceTransformer

        return SentenceTransformer(
            cfg.embedding_model,
            device="cpu",
            local_files_only=True,
            trust_remote_code=False,
        )
    except Exception as e:
        logging.warning("Embeddings unavailable: %s", type(e).__name__)
        return None


def encode(texts):
    with lock:
        encoder = model()
        if encoder is None:
            return None
        groups = [
            [words[i : i + 160] for i in range(0, len(words), 160)] or [[]]
            for words in (s.split() for s in texts)
        ]
        vectors = encoder.encode(
            [" ".join(chunk) for group in groups for chunk in group],
            normalize_embeddings=True,
            show_progress_bar=False,
            batch_size=16,
        )
        means = np.array(
            [
                g.mean(axis=0)
                for g in np.split(vectors, np.cumsum(list(map(len, groups)))[:-1])
            ]
        )
        return means / np.maximum(np.linalg.norm(means, axis=1, keepdims=True), 1e-9)
