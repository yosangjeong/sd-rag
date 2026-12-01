"""Text embeddings with Amazon Titan Text Embeddings v2 on Bedrock.

An embedding is a list of numbers (a vector) that stands for the meaning of a text.

We chose Titan v2 with eval/embed_bench.py (see docs/decisions.md). On our corpus it was
ahead when the question and the document are in different languages, and level with
the others within one language. It also takes inputs of up to 8,192 tokens and runs in
our Region. The API takes one text per request, so we send the requests at the same
time from several threads. ``CachedEmbedder`` keeps vectors on disk, keyed by the
model, the dimensions and the text, so building the index again does not pay again.
"""

import hashlib
import json
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Protocol

import boto3
from botocore.config import Config

from sdrag.common.files import write_atomic


class Embedder(Protocol):
    name: str
    dims: int

    def embed(self, texts: list[str]) -> list[list[float]]: ...


class TitanEmbedder:
    def __init__(self, model_id: str, region: str, dims: int = 1024, client=None) -> None:
        if (
            not client
        ):  # no client was given (tests pass a fake one), so make the real Bedrock client
            client = boto3.client(
                "bedrock-runtime",
                region_name=region,
                config=Config(
                    retries={"max_attempts": 8, "mode": "adaptive"}, max_pool_connections=16
                ),
            )
        self.client = client
        self.model_id = model_id
        self.dims = dims
        self.name = f"{model_id}:{dims}"
        self.input_tokens = 0  # the total so far, used to report the cost
        self._lock = threading.Lock()  # needed because "+=" from 8 threads at once is not safe

    def _one(self, text: str) -> list[float]:
        request = {"inputText": text, "dimensions": self.dims, "normalize": True}
        r = self.client.invoke_model(modelId=self.model_id, body=json.dumps(request))
        body = json.loads(r["body"].read())
        with self._lock:
            self.input_tokens += body["inputTextTokenCount"]
        return body["embedding"]

    def embed(self, texts: list[str]) -> list[list[float]]:
        with ThreadPoolExecutor(8) as pool:
            return list(pool.map(self._one, texts))


class CachedEmbedder:
    def __init__(self, inner: Embedder, cache_dir: Path) -> None:
        self.inner = inner
        self.dir = Path(cache_dir)
        self.name = inner.name
        self.dims = inner.dims

    def _path(self, text: str) -> Path:
        key = hashlib.sha256(f"{self.name}\n{text}".encode()).hexdigest()
        return self.dir / key[:2] / f"{key}.json"

    def embed(self, texts: list[str]) -> list[list[float]]:
        out: list[list[float] | None] = []  # one entry per text; None until we have its vector
        missing: list[int] = []  # the positions of the texts that are not in the cache
        for i, t in enumerate(texts):
            p = self._path(t)
            vector = None
            try:
                if p.exists():
                    vector = json.loads(p.read_text())
            except ValueError:  # a broken file (half written), so embed the text again
                vector = None
            out.append(vector)
            if vector is None:
                missing.append(i)
        if missing:
            # embed all the missing texts in one call, then save each vector in the cache
            missing_texts = [texts[i] for i in missing]
            new_vectors = self.inner.embed(missing_texts)
            for i, vec in zip(missing, new_vectors, strict=True):
                write_atomic(self._path(texts[i]), json.dumps(vec))
                out[i] = vec
        return out  # type: ignore[return-value]
