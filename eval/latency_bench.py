"""Answer latency of the deployed service, per stage, as a user sees it.

Streams each question through /api/chat/stream (the page's path, through CloudFront) and
records when each event arrives: the stages (searching, ranking, writing), the first
answer piece and the final result, next to the server's own total (latency_ms). The
server logs only the total, so the stages are timed here, on the client.

The questions are real ones from a development set (mixed_real_dev2 by default, a fixed
sample): latency does not depend on which questions they are, and the test sets are
answered once, by eval/answers.py. Each question starts a new conversation; use an
account with no uploads of its own (its searches then cover the public corpus only).

    cd backend && uv run python ../eval/latency_bench.py --api https://<site> --token "$T" \
        --out ../data/eval/results/latency-aws.json
    cd backend && uv run python ../eval/latency_bench.py --api https://<site> --token "$T" --n 2   # a quick check
"""

import argparse
import json
import random
import statistics
import time
from pathlib import Path

import httpx
from evalset import DATA, load_items

STAGES = ("searching", "ranking", "writing")
SEED = 20261204


def ask(client: httpx.Client, question: str, mode: str) -> dict:
    """Seconds from sending to each event, and the server's own total."""
    t0 = time.perf_counter()
    at: dict[str, float] = {}
    final_event = None
    with client.stream("POST", "/api/chat/stream", json={"message": question, "mode": mode}) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            if not line.strip():
                continue
            e = json.loads(line)
            t = round(time.perf_counter() - t0, 2)
            kind = e.get("type")
            if kind == "stage":
                at.setdefault(e["stage"], t)
            elif kind == "delta":
                at.setdefault("first_text", t)
            elif kind == "done":
                at["done"], final_event = t, e
            elif kind == "error":
                return {"error": e.get("error", ""), "request_id": e.get("request_id"), "at": at}
    if final_event is None:
        return {"error": "stream ended without a result", "at": at}
    return {"at": at, "server_s": round(final_event["latency_ms"] / 1000, 2),
            "mode": final_event.get("mode"),
            "citations": len(final_event.get("citations", []))}  # fmt: skip


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--api", required=True)
    parser.add_argument("--token", required=True, help="Cognito ID token (infra/scripts/id_token.sh)")
    parser.add_argument("--set", default="mixed_real_dev2")
    parser.add_argument("--n", type=int, default=10)
    parser.add_argument("--mode", choices=("basic", "agent"), default="basic")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    items = sorted(load_items(DATA / "eval" / f"{args.set}.jsonl", anchored=False), key=lambda i: i.qid)
    picked = random.Random(SEED).sample(items, min(args.n, len(items)))
    rows = []
    headers = {"Authorization": f"Bearer {args.token}"}
    with httpx.Client(base_url=args.api, headers=headers, timeout=httpx.Timeout(10, read=90)) as c:
        for it in picked:  # one at a time: the time of one user's question
            try:
                r = ask(c, it.question, args.mode)
            except httpx.HTTPError as e:
                r = {"error": f"{type(e).__name__}: {e}"}
            rows.append({"qid": it.qid, "q_lang": it.q_lang} | r)
            print(it.qid, r.get("at"), r.get("server_s", r.get("error")), flush=True)
    ok = [r for r in rows if "error" not in r]
    marks = (*STAGES, "first_text", "done")
    summary = {
        "set": args.set, "mode": args.mode, "questions": len(rows), "errors": len(rows) - len(ok),
        "median_s": {m: statistics.median(v) if (v := [r["at"][m] for r in ok if m in r["at"]]) else None
                     for m in marks},
        "max_done_s": max((r["at"]["done"] for r in ok), default=None),
        "median_server_s": statistics.median(r["server_s"] for r in ok) if ok else None,
    }  # fmt: skip
    print(json.dumps(summary, indent=1))
    if args.out:
        args.out.write_text(json.dumps({"summary": summary, "rows": rows}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
