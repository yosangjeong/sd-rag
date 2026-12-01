"""Structured logs: one JSON object per line, printed to stdout, with private data
masked.

ECS sends stdout to CloudWatch Logs (the awslogs driver). There, CloudWatch Logs
Insights can query the JSON fields directly (docs/operations.md lists the queries).
Each request logs one ``event`` record per step: the request, the retrieval (its
results), tool calls, the answer and any error. The records also carry latency,
tokens and cost. An ``audit`` record says who searched or opened which document.

Masking: free text that a user writes (questions, file names) can contain personal
data and secrets. So before a record is written, every string in it goes through
``mask``. It replaces these with a tag: e-mail addresses, Korean resident registration
numbers, phone numbers, runs of digits that look like card numbers, AWS access keys,
API keys, bearer tokens, and key=value secrets (password=..., api_key: ...).
User ids are logged as a short hash, not as the Cognito id itself.
"""

import hashlib
import json
import re
import sys
import time
from typing import Any

# Runs of digits are marked off by "not a digit" rather than by \b (a word boundary).
# Hangul counts as a word character, so "010-1234-5678입니다" has no word boundary
# after the 8.
_ND = r"(?<!\d)"  # "no digit just before this point"
_NA = r"(?!\d)"  # "no digit just after this point"
PATTERNS = [
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "<email>"),
    (re.compile(_ND + r"\d{6}\s*-\s*[1-8]\d{6}" + _NA), "<rrn>"),  # 주민등록번호
    (
        re.compile(r"(?:\+82[-\s.]?|" + _ND + r"0)1[016789][-\s.]?\d{3,4}[-\s.]?\d{4}" + _NA),
        "<phone>",
    ),
    # Landlines: 02-123-4567, 031-123-4567. The separators are required, so that
    # statute numbers are not taken for phone numbers.
    (
        re.compile(r"(?:\+82[-\s.]?|" + _ND + r"0)(?:2|[3-6][1-5])[-.)]\s?\d{3,4}[-.]\d{4}" + _NA),
        "<phone>",
    ),
    # Cards: groups of 4 digits, all with the same separator. (A table row of single
    # digits does not match.)
    (re.compile(_ND + r"\d{4}([ -]?)\d{4}\1\d{4}\1\d{1,7}" + _NA), "<card>"),
    (re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"), "<aws-key>"),
    (re.compile(r"(?i)bearer\s+[\w\-.~+/]+=*"), "Bearer <token>"),
    (re.compile(r"\beyJ[\w-]+\.[\w-]+\.[\w-]+"), "<jwt>"),
    (re.compile(r"\bsk-[A-Za-z0-9_-]{16,}"), "<api-key>"),
    # Secrets written as key=value: password=..., "secret": "...",
    # aws_secret_access_key = ...
    (
        re.compile(
            r"(?i)(?<![a-z])(password|passwd|pwd|secret|api[_-]?key|access[_-]?key|token|비밀번호)"
            r"(\w*[\"']?\s*[:=]\s*[\"']?)[^\s\"',}]+"
        ),
        r"\1\2<secret>",
    ),
]


def mask(text: str) -> str:
    """The text with every pattern above replaced by its tag."""
    for pat, tag in PATTERNS:
        text = pat.sub(tag, text)
    return text


def _masked(value: Any) -> Any:
    """The value with every string inside it masked (also inside dicts and lists)."""
    if isinstance(value, str):
        return mask(value)
    if isinstance(value, dict):
        return {k: _masked(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [_masked(v) for v in value]
    return value


def user_hash(user_id: str) -> str:
    """A short hash of the user id: the same user always gets the same hash."""
    return hashlib.sha256(user_id.encode()).hexdigest()[:12]


def log(event: str, **fields: Any) -> None:
    """Write one log record: the time, the event name and the masked fields."""
    record = {"ts": round(time.time(), 3), "event": event}
    record.update(_masked(fields))
    sys.stdout.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")
    sys.stdout.flush()
