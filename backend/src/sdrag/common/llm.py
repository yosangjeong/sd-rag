"""Calls to text LLMs on Bedrock (the Converse API), with an optional cache on disk.

There is one small interface (``complete``), so the evaluation set builder, the judge
and the answer step can switch models just by changing the model id. The cache key is
made from the model, the system prompt, the user prompt and the settings. So running a
pipeline step again costs nothing and gives the same output. This also means the
generated evaluation data can be rebuilt exactly from the cache.
"""

import hashlib
import json
import re
import threading
from dataclasses import asdict, dataclass
from pathlib import Path

import boto3
from botocore.config import Config

from sdrag.common.files import write_atomic
from sdrag.common.text import strip_think


@dataclass
class Completion:
    """One model reply: its text, token counts and why it stopped."""

    text: str
    input_tokens: int
    output_tokens: int
    stop_reason: str


def _system_blocks(system: str) -> list[dict]:
    """The Converse `system` argument: the system prompt as one block, or none."""
    if system:
        return [{"text": system}]
    return []


class BedrockChat:
    """Calls a Bedrock model, and counts the tokens of all its calls."""

    def __init__(
        self,
        model_id: str,
        region: str,
        client=None,
        read_timeout: int = 300,
        attempts: int = 8,
    ) -> None:
        """read_timeout and attempts: the defaults suit batch evaluation, which can wait
        until throttling passes. The API passes shorter ones (api/main.py), because
        CloudFront gives a request only 60 s, and a call still retrying after that only
        costs money."""
        if client:
            self.client = client  # a test passes a fake client
        else:
            config = Config(
                retries={"max_attempts": attempts, "mode": "adaptive"},
                read_timeout=read_timeout,
                connect_timeout=5,
                max_pool_connections=16,
            )
            self.client = boto3.client("bedrock-runtime", region_name=region, config=config)
        self.model_id = model_id
        self.name = model_id
        self.input_tokens = 0
        self.output_tokens = 0
        self._lock = threading.Lock()

    def complete(
        self,
        system: str,
        user: str,
        max_tokens: int = 1024,
        temperature: float = 0.0,
        on_delta=None,
    ) -> Completion:
        """Send one prompt and return the reply.

        on_delta(text), if given, is called with each piece of the reply as the model
        writes it (Converse streaming). The full Completion is returned either way."""
        if on_delta is not None:
            return self._stream(system, user, max_tokens, temperature, on_delta)
        r = self.client.converse(
            modelId=self.model_id,
            system=_system_blocks(system),
            messages=[{"role": "user", "content": [{"text": user}]}],
            inferenceConfig={"maxTokens": max_tokens, "temperature": temperature},
        )
        text = "".join(c.get("text", "") for c in r["output"]["message"]["content"])
        u = r["usage"]
        self._count(u)
        return Completion(text, u["inputTokens"], u["outputTokens"], r["stopReason"])

    def _stream(self, system, user, max_tokens, temperature, on_delta) -> Completion:
        """The streaming version of complete()."""
        r = self.client.converse_stream(
            modelId=self.model_id,
            system=_system_blocks(system),
            messages=[{"role": "user", "content": [{"text": user}]}],
            inferenceConfig={"maxTokens": max_tokens, "temperature": temperature},
        )
        parts = []  # the pieces of the reply text, in order
        stop = ""  # why the model stopped
        u = {"inputTokens": 0, "outputTokens": 0}  # token counts (sent at the end)
        for event in r["stream"]:
            if "contentBlockDelta" in event:
                piece = event["contentBlockDelta"]["delta"].get("text", "")
                if piece:
                    parts.append(piece)
                    on_delta(piece)
            elif "messageStop" in event:
                stop = event["messageStop"].get("stopReason", "")
            elif "metadata" in event:
                u = event["metadata"].get("usage", u)
        self._count(u)
        return Completion("".join(parts), u["inputTokens"], u["outputTokens"], stop)

    def _count(self, usage: dict) -> None:
        """Add one call's tokens to the totals. (Calls may run in parallel threads.)"""
        with self._lock:
            self.input_tokens += usage["inputTokens"]
            self.output_tokens += usage["outputTokens"]


class CachedChat:
    """Wraps a chat client: a reply already on disk is read from there, not paid for again."""

    def __init__(self, inner: BedrockChat, cache_dir: Path) -> None:
        self.inner = inner
        self.dir = Path(cache_dir)
        self.name = inner.name

    def complete(
        self, system: str, user: str, max_tokens: int = 1024, temperature: float = 0.0
    ) -> Completion:
        # the cache file's name: a hash of everything that changes the reply
        request = json.dumps([self.name, system, user, max_tokens, temperature])
        key = hashlib.sha256(request.encode()).hexdigest()
        path = self.dir / key[:2] / f"{key}.json"
        if path.exists():
            return Completion(**json.loads(path.read_text(encoding="utf-8")))
        c = self.inner.complete(system, user, max_tokens, temperature)
        # whole or not at all: a run stopped while writing must not leave half a file
        # that every later run fails to read
        write_atomic(path, json.dumps(asdict(c), ensure_ascii=False))
        return c


def parse_json(text: str) -> dict | list | None:
    """Find the JSON value in a model's answer. Models may wrap it in ```json fences or
    write a sentence before it. Reasoning models may put a <think> block in front."""
    text = strip_think(text)
    m = re.search(r"```(?:json)?\s*(.*?)```", text, flags=re.DOTALL)
    if m:
        text = m.group(1)
    # Try to decode at every "{" or "[", in order. An object is preferred: in
    # "Passage [3] is best. {"ranking": ...}" the first bracket decodes as [3], which is
    # not the answer. If no object is found, return the first value that decoded.
    first = None
    for m in re.finditer(r"[{\[]", text):
        try:
            value, _ = json.JSONDecoder().raw_decode(text[m.start() :])
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            return value
        if first is None:
            first = value
    return first
