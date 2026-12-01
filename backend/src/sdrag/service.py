"""The RAG pipeline the API serves: retrieve, then answer with citations.

Two modes, compared in the evaluation (eval/run_retrieval.py):

- ``basic``: Searcher.wide (served since 2026-11-13): hybrid search (BM25 + dense, RRF)
  for the question, its translation into the other corpus language and its
  statute-terms rewrite, with referenced and defining articles (about 70 candidates, 78 at most),
  all reranked by the LLM (docs/decisions.md, "Wider candidate pool"). Fusing the lists
  instead let the translation's results push out the question's own.
- Optional steps (country, translation, statute terms, reranking) that fail are
  skipped and logged as ``degraded``; the request goes on without them.
- ``agent``: the tool-use agent (agent/search.py) decides the searches, then the same
  reranker orders what it found.

Before either, a legal question is labelled with its country (retrieval/jurisdiction.py)
and the other country's public statutes are left out of every search. Both answer
from the top ANSWER_SOURCES chunks (agent/answer.py). Every search is limited to the
user's own documents and the public corpus.
"""

import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

from sdrag.agent.answer import Answer, answer
from sdrag.agent.search import SearchAgent, add_agent_hits
from sdrag.common import versions
from sdrag.common.logs import log
from sdrag.common.prices import cost_usd
from sdrag.retrieval.index import PUBLIC, list_documents
from sdrag.retrieval.jurisdiction import jurisdiction
from sdrag.retrieval.rerank import LlmReranker, LlmTranslator, condense
from sdrag.retrieval.search import COUNTRIES, Hit, Searcher

ANSWER_SOURCES = 6  # 8 tried on 2026-11-17: declined 74% -> 59% on unanswerable questions
QUESTION_TOP = 20  # the question's own hybrid top in the pool (Searcher.wide size); the reranker reads the whole pool
EXTRA_PER_QUERY = 10


def _overlap(a: str, b: str) -> int:
    return len(set(a.split()) & set(b.split()))


def with_versions(client, index: str, owners: list[str], hits: list[Hit],
                  pool: list[Hit]) -> list[Hit]:  # fmt: skip
    """The answer's sources (`hits`), each amended article with its other version next to it.
    The answer step must say which version is in force today and what changes when
    (agent/answer.py SYSTEM); with only one version among the sources it cannot (two
    versions share most words and compete for the same places). The sibling is taken
    from the reranked pool, else from the index (same document, same heading); of a long
    article's pieces, the one sharing most words with the source."""
    out = list(hits)
    for h in hits:
        base, kind, _ = versions.split_label(h.source.get("heading") or "")
        if not kind:
            continue
        doc_id = h.source.get("doc_id")

        def sibling(x, doc_id=doc_id, base=base, kind=kind) -> bool:
            b, k, _ = versions.split_label(x.source.get("heading") or "")
            return bool(x.source.get("doc_id") == doc_id and b == base and k and k != kind)

        if any(sibling(x) for x in out):
            continue
        cands = [x for x in pool if sibling(x)]
        if not cands:
            body = {"size": 20, "query": {"bool": {"filter": [
                {"term": {"doc_id": doc_id}}, {"terms": {"owner": owners}},
                {"prefix": {"heading": base + " ["}}]}}}  # fmt: skip
            try:
                raw_hits = client.search(index=index, body=body)["hits"]["hits"]
            except Exception:  # noqa: BLE001 - the answer goes on without the sibling
                raw_hits = []
            cands = [x for x in (Hit(f["_id"], 0.0, f["_source"]) for f in raw_hits) if sibling(x)]
        if cands:
            best = max(
                cands, key=lambda x: _overlap(x.source.get("text", ""), h.source.get("text", ""))
            )
            out.insert(out.index(h) + 1, best)
    return out


def _result_or_none(future, step: str, request_id: str):
    """The result of an optional step, or None (logged) if it failed."""
    if future is None:
        return None
    try:
        return future.result()
    except Exception as e:  # noqa: BLE001 - see the caller
        log("degraded", request_id=request_id, step=step, error=f"{type(e).__name__}: {e}"[:300])
        return None


def is_other_country(doc: dict, country: str) -> bool:
    """A public statute of another country than `country` (what Searcher leaves out)."""
    prefix = doc["id"].split("-", 1)[0]
    return doc["owner"] == PUBLIC and prefix in COUNTRIES and prefix != country


class PerRequestChat:
    """The shared chat client with token counters of its own, so concurrent requests
    each log their own usage."""

    def __init__(self, chat) -> None:
        self.inner, self.name = chat, chat.name
        self.model_id, self.client = chat.model_id, chat.client
        self.input_tokens = self.output_tokens = 0
        self.lock = threading.Lock()  # two calls of one request may run at once

    def complete(self, system, user, max_tokens=1024, temperature=0.0, on_delta=None):
        if on_delta is None:
            reply = self.inner.complete(system, user, max_tokens, temperature)
        else:
            reply = self.inner.complete(system, user, max_tokens, temperature, on_delta=on_delta)
        with self.lock:
            self.input_tokens += reply.input_tokens
            self.output_tokens += reply.output_tokens
        return reply


@dataclass
class Reply:
    answer: Answer
    mode: str
    latency_ms: float
    input_tokens: int
    output_tokens: int
    steps: list[dict] = field(default_factory=list)  # agent tool calls
    retrieved: list[str] = field(default_factory=list)  # chunk ids, in order
    question: str = ""  # what was searched: the follow-up made standalone


class RagService:
    def __init__(self, client, index: str, embedder, chat, answer_chat=None) -> None:
        """answer_chat: a different model for the answer step only (eval/answer_models.py
        compares them); translation, reranking and the agent keep ``chat``."""
        self.client, self.index, self.embedder, self.chat = client, index, embedder, chat
        self.answer_chat = answer_chat

    def ask(self, user_id: str, question: str, mode: str = "basic", request_id: str = "",
            history: list[dict] | None = None, scope: list[str] | None = None,
            on_event=None) -> Reply:  # fmt: skip
        """history: the conversation so far (follow-ups are made standalone first);
        scope: document ids to search in (none: everything the user can see);
        on_event: the streaming endpoint's callback: {"type": "stage", "stage": ...} as
        the steps start, then the answer's deltas (agent/answer.py)."""
        emit = on_event or (lambda e: None)
        emit({"type": "stage", "stage": "searching"})
        t0 = time.perf_counter()
        chat = PerRequestChat(self.chat)
        try:
            standalone = condense(chat, history or [], question)
        except Exception as e:  # noqa: BLE001 - like the optional steps below: search the question as asked
            log(
                "degraded",
                request_id=request_id,
                step="condense",
                error=f"{type(e).__name__}: {e}"[:300],
            )
            standalone = question
        if standalone != question:
            log("rewrite", request_id=request_id, question=question, standalone=standalone)
        question = standalone
        # a legal question naming no country means its language's (jurisdiction.py);
        # a search limited to chosen documents needs no guess. The translation does
        # not depend on it, nor does the question in statute terms: the calls run at once.
        translator = LlmTranslator(chat)
        with ThreadPoolExecutor(3) as pool:
            country_f = pool.submit(jurisdiction, chat, question) if not scope else None
            # both modes: the agent starts from the same wide pool (agent/search.add_agent_hits)
            translation_f = pool.submit(translator.to_other_language, question)
            terms_f = pool.submit(translator.to_statute_terms, question)
            # each of these only widens or narrows the search: if one fails, the request
            # goes on without it (no country filter, no translation, no terms query)
            country = _result_or_none(country_f, "jurisdiction", request_id)
            # "" (not None) for a failed one: Searcher.wide would ask again for None
            translated = _result_or_none(translation_f, "translation", request_id)
            translation = translated[0] if translated else ""
            terms = _result_or_none(terms_f, "statute_terms", request_id)
            statute_terms = terms or ""
        searcher = Searcher(self.client, self.index, self.embedder, translator,
                     owners=[user_id, PUBLIC], scope=scope or None, country=country)  # fmt: skip
        steps: list[dict] = []
        if mode == "agent":
            docs = list_documents(self.client, self.index, [user_id, PUBLIC])
            if scope:
                docs = [d for d in docs if d["id"] in scope]
            if country:  # the agent's document list matches what it can search
                docs = [d for d in docs if not is_other_country(d, country)]
            wide_pool = searcher.wide(
                question, size=QUESTION_TOP, extra=EXTRA_PER_QUERY,
                translation=translation, statute_terms=statute_terms)  # fmt: skip
            try:  # the agent's own searches are added to searcher.last_queries for the reranker
                agent_result = SearchAgent(chat.client, chat.model_id, searcher, docs).run(question)
            except Exception as e:  # noqa: BLE001 - the agent only adds to the wide pool: keep that
                log(
                    "degraded",
                    request_id=request_id,
                    step="agent",
                    error=f"{type(e).__name__}: {e}"[:300],
                )
                agent_result = None
            if agent_result is not None:
                chat.input_tokens += agent_result.input_tokens  # the agent calls Converse directly
                chat.output_tokens += agent_result.output_tokens
                hits = add_agent_hits(wide_pool, agent_result.hits[:QUESTION_TOP])
                steps = agent_result.steps
            else:
                hits = wide_pool
            for st in steps:
                log("tool_call", request_id=request_id, tool=st["tool"], input=st["input"])
        else:
            # the wider pool (search.Searcher.wide): served retrieval since 2026-11-13
            hits = searcher.wide(question, size=QUESTION_TOP, extra=EXTRA_PER_QUERY,
                          translation=translation, statute_terms=statute_terms)  # fmt: skip
        try:
            emit({"type": "stage", "stage": "ranking"})
            hits = LlmReranker(chat).rerank(question, hits, searcher.last_queries or None)
        except Exception as e:  # noqa: BLE001 - the first-stage order is the fallback
            log(
                "degraded",
                request_id=request_id,
                step="rerank",
                error=f"{type(e).__name__}: {e}"[:300],
            )
        log("retrieval", request_id=request_id, mode=mode, country=country,
            results=[{"chunk_id": h.chunk_id, "doc_id": h.source.get("doc_id")} for h in hits[:10]])  # fmt: skip
        if self.answer_chat is None:
            emit({"type": "stage", "stage": "writing"})
            answer_hits = with_versions(self.client, self.index, [user_id, PUBLIC],
                                        hits[:ANSWER_SOURCES], hits)  # fmt: skip
            if len(answer_hits) > ANSWER_SOURCES:
                log("versions_added", request_id=request_id, n=len(answer_hits) - ANSWER_SOURCES)
            ans = answer(chat, question, answer_hits, on_event=on_event)
        else:
            answer_hits = with_versions(self.client, self.index, [user_id, PUBLIC],
                                        hits[:ANSWER_SOURCES], hits)  # fmt: skip
            ans = answer(self.answer_chat, question, answer_hits)
        latency_ms = 1000 * (time.perf_counter() - t0)
        # the response itself (masked, cut) and an estimated cost, besides the tokens
        cost = cost_usd(self.chat.model_id, chat.input_tokens, chat.output_tokens)
        if self.answer_chat is not None:
            # the answer step ran on its own model: priced at that model's rate
            answer_cost = cost_usd(self.answer_chat.model_id, ans.input_tokens, ans.output_tokens)
            if cost is None or answer_cost is None:
                cost = None  # a model not in the price table: no estimate, not a guess
            else:
                cost = cost + answer_cost
            chat.input_tokens += ans.input_tokens
            chat.output_tokens += ans.output_tokens
        log("answer", request_id=request_id, mode=mode, latency_ms=round(latency_ms),
            answer=ans.text[:2000], cost_usd_est=cost,
            llm_input_tokens=chat.input_tokens, llm_output_tokens=chat.output_tokens,
            cited=[c.chunk_id for c in ans.citations], rewritten_for=ans.rewritten_for,
            unchecked_figures=ans.unchecked_figures)  # fmt: skip
        return Reply(ans, mode, latency_ms, chat.input_tokens, chat.output_tokens, steps,
                     [h.chunk_id for h in hits], standalone)  # fmt: skip
