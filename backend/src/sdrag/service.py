"""The RAG pipeline that the API serves: first find the sources, then answer with
citations.

There are two modes. The evaluation compares them (eval/run_retrieval.py).

- ``basic`` uses Searcher.wide (served since 2026-11-13). It runs a hybrid search
  (BM25 + dense vectors, merged with RRF) three times: for the question, for its
  translation into the other corpus language, and for the question rewritten in
  statute terms. It adds the articles that the results refer to and the articles that
  define their terms. That gives about 70 candidates (78 at most), and the LLM
  reranks all of them (docs/decisions.md, "Wider candidate pool"). Merging the lists
  instead let the translation's results push out the question's own results.
- ``agent``: the tool-use agent (agent/search.py) decides what to search. Then the
  same reranker orders what it found.

Some steps are optional: the follow-up rewrite, the country label, the translation,
the statute terms, the agent's searches and the reranking. If one fails, it is skipped,
logged as ``degraded``, and the request goes on without it.

Before either mode runs, a legal question is labelled with its country
(retrieval/jurisdiction.py), and the other country's public statutes are left out of
every search. Both modes answer from the top ANSWER_SOURCES chunks (agent/answer.py).
Every search is limited to the user's own documents and the public corpus.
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

# How many chunks the answer step sees. 8 was tried on 2026-11-17: the share of
# unanswerable questions correctly declined fell from 74% to 59%.
ANSWER_SOURCES = 6
# How many of the question's own hybrid results go into the pool (Searcher.wide's
# size). The reranker reads the whole pool.
QUESTION_TOP = 20
EXTRA_PER_QUERY = 10


def _overlap(a: str, b: str) -> int:
    """How many distinct words the two texts share."""
    return len(set(a.split()) & set(b.split()))


def with_versions(
    client, index: str, owners: list[str], hits: list[Hit], pool: list[Hit]
) -> list[Hit]:
    """The answer's sources (`hits`), with the other version of each amended article
    placed right after it.

    The answer step must say which version is in force today, and what changes when
    (agent/answer.py SYSTEM). With only one version among the sources it cannot do that.
    (The two versions share most of their words, so they compete for the same places in
    the ranking.) The other version (the "sibling") is taken from the reranked pool if
    it is there, else from the index (same document, same heading). If the article is
    long and cut into pieces, the piece that shares the most words with the source is
    taken."""
    out = list(hits)
    for h in hits:
        # A heading like "제2조(정의) [시행 ...]" splits into the base "제2조(정의)" and
        # its version label (kind).
        base, kind, _ = versions.split_label(h.source.get("heading") or "")
        if not kind:  # not an amended article
            continue
        doc_id = h.source.get("doc_id")

        # Is x the other version of this article? Same document, same base, another
        # label. (The default arguments keep this loop's values inside the function.)
        def sibling(x, doc_id=doc_id, base=base, kind=kind) -> bool:
            b, k, _ = versions.split_label(x.source.get("heading") or "")
            return bool(x.source.get("doc_id") == doc_id and b == base and k and k != kind)

        # already among the sources: nothing to add
        has_sibling = False
        for x in out:
            if sibling(x):
                has_sibling = True
                break
        if has_sibling:
            continue
        # look for it in the reranked pool first
        cands = []
        for x in pool:
            if sibling(x):
                cands.append(x)
        if not cands:
            # Then look in the index: this document's chunks whose heading starts with
            # "<base> [".
            filters = [
                {"term": {"doc_id": doc_id}},
                {"terms": {"owner": owners}},
                {"prefix": {"heading": base + " ["}},
            ]
            body = {"size": 20, "query": {"bool": {"filter": filters}}}
            try:
                raw_hits = client.search(index=index, body=body)["hits"]["hits"]
            except Exception:  # noqa: BLE001 - the answer goes on without the sibling
                raw_hits = []
            for f in raw_hits:
                x = Hit(f["_id"], 0.0, f["_source"])
                if sibling(x):
                    cands.append(x)
        if cands:
            # If the article is cut into pieces, take the piece that shares the most
            # words with the source.
            def shared_words(x, h=h) -> int:
                return _overlap(x.source.get("text", ""), h.source.get("text", ""))

            best = max(cands, key=shared_words)
            out.insert(out.index(h) + 1, best)  # right after its source
    return out


def _result_or_none(future, step: str, request_id: str):
    """The result of an optional step, or None if it failed (the failure is logged)."""
    if future is None:
        return None
    try:
        return future.result()
    except Exception as e:  # noqa: BLE001 - optional: the caller goes on without it
        log("degraded", request_id=request_id, step=step, error=f"{type(e).__name__}: {e}"[:300])
        return None


def is_other_country(doc: dict, country: str) -> bool:
    """True for a public statute of a country other than `country`. These are the
    documents that Searcher leaves out."""
    prefix = doc["id"].split("-", 1)[0]  # for example "kr" from "kr-..."
    return doc["owner"] == PUBLIC and prefix in COUNTRIES and prefix != country


class PerRequestChat:
    """Wraps the shared chat client, with token counters for one request only. This way,
    requests that run at the same time each log their own usage."""

    def __init__(self, chat) -> None:
        self.inner = chat
        self.name = chat.name
        self.model_id = chat.model_id
        self.client = chat.client
        self.input_tokens = 0
        self.output_tokens = 0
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
    """Everything one question produced: the answer and how it was made."""

    answer: Answer
    mode: str
    latency_ms: float
    input_tokens: int
    output_tokens: int
    steps: list[dict] = field(default_factory=list)  # agent tool calls
    retrieved: list[str] = field(default_factory=list)  # chunk ids, in order
    # what was searched: a follow-up question rewritten to stand on its own
    question: str = ""


class RagService:
    """Answers questions: search, rerank, then write the answer."""

    def __init__(self, client, index: str, embedder, chat, answer_chat=None) -> None:
        """answer_chat: a different model for the answer step only (eval/answer_models.py
        compares models this way). Translation, reranking and the agent still use
        ``chat``."""
        self.client = client
        self.index = index
        self.embedder = embedder
        self.chat = chat
        self.answer_chat = answer_chat

    def ask(
        self,
        user_id: str,
        question: str,
        mode: str = "basic",
        request_id: str = "",
        history: list[dict] | None = None,
        scope: list[str] | None = None,
        on_event=None,
    ) -> Reply:
        """Answer one question.

        history: the conversation so far. A follow-up question is first rewritten so
            that it stands on its own.
        scope: the document ids to search in. If none are given, search everything the
            user can see.
        on_event: the streaming endpoint's callback. It gets {"type": "stage", "stage":
            ...} as each step starts, then the pieces of the answer (agent/answer.py)."""

        def ignore(event) -> None:  # no streaming: events go nowhere
            return None

        if on_event:
            emit = on_event
        else:
            emit = ignore
        emit({"type": "stage", "stage": "searching"})
        t0 = time.perf_counter()
        chat = PerRequestChat(self.chat)
        try:
            standalone = condense(chat, history or [], question)
        # If the rewrite fails, search the question as asked (like the optional steps
        # below).
        except Exception as e:  # noqa: BLE001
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
        # A legal question that names no country is about the country of its language
        # (jurisdiction.py). A search limited to chosen documents needs no such guess.
        # The translation and the statute-terms rewrite do not depend on the country,
        # so all three calls run at the same time.
        translator = LlmTranslator(chat)
        with ThreadPoolExecutor(3) as pool:
            if not scope:
                country_f = pool.submit(jurisdiction, chat, question)
            else:
                country_f = None
            # Both modes need these: the agent starts from the same wide pool
            # (agent/search.add_agent_hits).
            translation_f = pool.submit(translator.to_other_language, question)
            terms_f = pool.submit(translator.to_statute_terms, question)
            # Each of these only widens or narrows the search. If one fails, the request
            # goes on without it (no country filter, no translation, no terms query).
            country = _result_or_none(country_f, "jurisdiction", request_id)
            # A failed one becomes "" (not None), because Searcher.wide would ask the
            # model again when it gets None.
            translated = _result_or_none(translation_f, "translation", request_id)
            translation = translated[0] if translated else ""
            terms = _result_or_none(terms_f, "statute_terms", request_id)
            statute_terms = terms or ""
        if scope:
            search_scope = scope
        else:
            search_scope = None  # an empty list means no scope: everything
        searcher = Searcher(
            self.client,
            self.index,
            self.embedder,
            translator,
            owners=[user_id, PUBLIC],
            scope=search_scope,
            country=country,
        )
        steps: list[dict] = []
        if mode == "agent":
            docs = list_documents(self.client, self.index, [user_id, PUBLIC])
            if scope:  # only the chosen documents
                in_scope = []
                for d in docs:
                    if d["id"] in scope:
                        in_scope.append(d)
                docs = in_scope
            if country:  # the agent's document list matches what it can search
                same_country = []
                for d in docs:
                    if not is_other_country(d, country):
                        same_country.append(d)
                docs = same_country
            wide_pool = searcher.wide(
                question,
                size=QUESTION_TOP,
                extra=EXTRA_PER_QUERY,
                translation=translation,
                statute_terms=statute_terms,
            )
            # The agent's own searches are added to searcher.last_queries, for the
            # reranker.
            try:
                agent = SearchAgent(chat.client, chat.model_id, searcher, docs)
                agent_result = agent.run(question)
            # The agent only adds to the wide pool, so if it fails, keep the wide pool.
            except Exception as e:  # noqa: BLE001
                log(
                    "degraded",
                    request_id=request_id,
                    step="agent",
                    error=f"{type(e).__name__}: {e}"[:300],
                )
                agent_result = None
            if agent_result is not None:
                # the agent calls Converse directly, so add its tokens here
                chat.input_tokens += agent_result.input_tokens
                chat.output_tokens += agent_result.output_tokens
                hits = add_agent_hits(wide_pool, agent_result.hits[:QUESTION_TOP])
                steps = agent_result.steps
            else:
                hits = wide_pool
            for st in steps:
                log("tool_call", request_id=request_id, tool=st["tool"], input=st["input"])
        else:
            # The wide pool (search.Searcher.wide): the served retrieval since 2026-11-13.
            hits = searcher.wide(
                question,
                size=QUESTION_TOP,
                extra=EXTRA_PER_QUERY,
                translation=translation,
                statute_terms=statute_terms,
            )
        try:
            emit({"type": "stage", "stage": "ranking"})
            if searcher.last_queries:
                queries = searcher.last_queries  # every query searched, for long passages
            else:
                queries = None
            hits = LlmReranker(chat).rerank(question, hits, queries)
        # If the reranker fails, the order from the first search stays.
        except Exception as e:  # noqa: BLE001
            log(
                "degraded",
                request_id=request_id,
                step="rerank",
                error=f"{type(e).__name__}: {e}"[:300],
            )
        top10 = []  # the first 10 results, for the log
        for h in hits[:10]:
            top10.append({"chunk_id": h.chunk_id, "doc_id": h.source.get("doc_id")})
        log("retrieval", request_id=request_id, mode=mode, country=country, results=top10)
        if self.answer_chat is None:
            emit({"type": "stage", "stage": "writing"})
            answer_hits = with_versions(
                self.client, self.index, [user_id, PUBLIC], hits[:ANSWER_SOURCES], hits
            )
            if len(answer_hits) > ANSWER_SOURCES:
                log("versions_added", request_id=request_id, n=len(answer_hits) - ANSWER_SOURCES)
            ans = answer(chat, question, answer_hits, on_event=on_event)
        else:
            answer_hits = with_versions(
                self.client, self.index, [user_id, PUBLIC], hits[:ANSWER_SOURCES], hits
            )
            ans = answer(self.answer_chat, question, answer_hits)
        latency_ms = 1000 * (time.perf_counter() - t0)
        # The log gets the answer itself (masked and cut), the tokens and an estimated cost.
        cost = cost_usd(self.chat.model_id, chat.input_tokens, chat.output_tokens)
        if self.answer_chat is not None:
            # the answer step ran on its own model: priced at that model's rate
            answer_cost = cost_usd(self.answer_chat.model_id, ans.input_tokens, ans.output_tokens)
            if cost is None or answer_cost is None:
                # a model not in the price table: no estimate rather than a guess
                cost = None
            else:
                cost = cost + answer_cost
            chat.input_tokens += ans.input_tokens
            chat.output_tokens += ans.output_tokens
        log(
            "answer",
            request_id=request_id,
            mode=mode,
            latency_ms=round(latency_ms),
            answer=ans.text[:2000],
            cost_usd_est=cost,
            llm_input_tokens=chat.input_tokens,
            llm_output_tokens=chat.output_tokens,
            cited=[c.chunk_id for c in ans.citations],
            rewritten_for=ans.rewritten_for,
            unchecked_figures=ans.unchecked_figures,
        )
        return Reply(
            ans,
            mode,
            latency_ms,
            chat.input_tokens,
            chat.output_tokens,
            steps,
            [h.chunk_id for h in hits],
            standalone,
        )
