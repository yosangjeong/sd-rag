"""Search over the chunk index: BM25 (keywords), dense (vectors), and the two merged.

The search methods of `Searcher` (the class also has ablation variants, e.g. bilingual_union):

- ``bm25``: keyword search of the query over search_text, with both analyzers
  (Korean nori and English).
- ``dense``: k-NN (nearest neighbour) search with the Titan embedding of the query.
- ``hybrid``: both of the above, merged by Reciprocal Rank Fusion (RRF).
- ``bilingual``: the hybrid search run twice, with the question and with its
  translation into the other corpus language (rerank.LlmTranslator), then merged.
- ``wide`` (the one the service uses): hybrid search for the question, its translation
  and the statute-terms query, each first-stage list on its own, the decree and rule
  articles that cite the law articles found, and the definition articles: about 70
  candidates for the reranker (docs/decisions.md, "Wider candidate pool").
- ``per_language``: the hybrid search run once per corpus language, then merged. Both
  embedding models we measured prefer chunks in the query's language: for a Korean
  query, 74% of Titan's top 10 were Korean chunks. The corpus also holds 4.5 times
  more Korean chunks than English ones. So an English answer to a Korean question was
  easily pushed down. (eval/embed_bench.py: recall@10 from Korean questions to
  English chunks was 38.8% over the whole corpus, and 62.5% within the English
  chunks only.)

RRF gives each chunk the score "sum of 1 / (k + rank)" over the lists. It merges by
rank, not by score, so lists whose scores are on different scales (BM25 scores,
cosine similarity) need no normalization. k = 60 is the usual constant (Cormack et
al., 2009). We merge here in Python, not in an OpenSearch search pipeline, so the
same code can also merge the per-language lists.
"""

import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

from opensearchpy import OpenSearch

from sdrag.retrieval.embed import Embedder
from sdrag.retrieval.terms import expand

RRF_K = 60
EF_SEARCH = 500  # how many candidates HNSW looks at per vector search (Searcher.dense)
LANGS = ("ko", "en")
SOURCE = [
    "chunk_id",
    "doc_id",
    "owner",
    "title",
    "heading",
    "lang",
    "file_type",
    "page_start",
    "page_end",
    "start",
    "end",
    "text",
    "ocr",
]


@dataclass
class Hit:
    """One search result.

    It holds the chunk id, its score in the list it came from, and `source`. `source` is
    the stored OpenSearch document (`_source`: text, heading, doc_id, owner, offsets).
    Do not confuse it with the answer's sources (agent/answer.py): those are Citations
    made from the Hits passed on to the answer step."""

    chunk_id: str
    score: float
    source: dict = field(repr=False)


# public document ids start with the country code: kr-..., us-...
COUNTRIES = ("kr", "us")


def _filters(langs, doc_ids, owners=None, scope=None, country=None) -> list[dict]:
    """The filter clauses every search adds: owners, country, documents and languages."""
    f = []
    if owners:
        f.append({"terms": {"owner": owners}})
    if country:  # leave out the other country's public statutes (uploads always stay)
        # match a public document whose id starts with the other country's code
        others = []
        for c in COUNTRIES:
            if c != country:
                others.append({"prefix": {"doc_id": f"{c}-"}})
        public = {"term": {"owner": "public"}}
        other_country_public = {
            "bool": {"filter": [public], "should": others, "minimum_should_match": 1}
        }
        f.append({"bool": {"must_not": [other_country_public]}})
    if scope:
        f.append({"terms": {"doc_id": scope}})
    if langs:
        f.append({"terms": {"lang": langs}})
    if doc_ids:
        f.append({"terms": {"doc_id": doc_ids}})
    return f


def _hits(resp: dict) -> list[Hit]:
    return [Hit(h["_id"], h["_score"], h["_source"]) for h in resp["hits"]["hits"]]


def rrf(*lists: list[Hit], k: int = RRF_K, size: int = 10, weights=None) -> list[Hit]:
    """Merge ranked lists by Reciprocal Rank Fusion and return the top `size`.

    `weights` has one number per list (1 by default). A chunk at `rank` in a list gets
    weight / (k + rank) from that list, and its scores from all lists are added up."""
    if not weights:
        weights = [1.0] * len(lists)
    scores: dict[str, float] = {}
    first_hit: dict[str, Hit] = {}
    for hits, w in zip(lists, weights, strict=True):
        for rank, h in enumerate(hits, start=1):
            scores[h.chunk_id] = scores.get(h.chunk_id, 0.0) + w / (k + rank)
            first_hit.setdefault(h.chunk_id, h)
    # highest score first; on a tie, the smaller chunk id comes first, so the order is
    # always the same
    best = sorted(scores, key=lambda c: (-scores[c], c))[:size]
    return [Hit(c, scores[c], first_hit[c].source) for c in best]


class Searcher:
    def __init__(
        self,
        client: OpenSearch,
        index: str,
        embedder: Embedder,
        translator=None,
        owners: list[str] | None = None,
        scope: list[str] | None = None,
        country: str | None = None,
    ) -> None:
        """Set up a searcher. The three optional limits apply to every query.

        - owners: only chunks of these owners. The service passes [user id, "public"].
          None searches everything (used by the evaluation).
        - scope: only these documents (the "search this file" option).
        - country: "kr" or "us". The public statutes of the other country are left out
          (retrieval/jurisdiction.py). Uploads are not affected."""
        self.client = client
        self.index = index
        self.embedder = embedder
        self.translator = translator
        self.owners = owners
        self.scope = scope
        self.country = country
        self.last_queries: list[str] = []  # wide()'s queries, then the agent's (agent/search.py)

    def bm25(self, query: str, size: int = 10, langs=None, doc_ids=None) -> list[Hit]:
        body = {
            "size": size,
            "_source": SOURCE,
            "query": {
                "bool": {
                    "must": {
                        "multi_match": {
                            "query": query,
                            "fields": ["search_text", "search_text.en"],
                            "type": "most_fields",
                        }
                    },
                    "filter": _filters(langs, doc_ids, self.owners, self.scope, self.country),
                }
            },
        }
        return _hits(self.client.search(index=self.index, body=body))

    def dense(self, query: str, size: int = 10, langs=None, doc_ids=None, vector=None) -> list[Hit]:
        if not vector:  # no vector given: embed the query now
            vector = self.embedder.embed([query])[0]
        # A wide HNSW search. With the default (ef = k), a filtered search missed the
        # truly nearest chunk of an English translation over Korean statutes (question
        # elr-016: rank 1 in an exact search, but not in the top 50). With ef 500 the
        # results matched an exact search on 60 dev questions (recall@50 went from 0.995
        # to 1.000), and it cost only 0.2 ms more on 8k vectors.
        knn = {
            "vector": vector,
            "k": size,
            "method_parameters": {"ef_search": max(EF_SEARCH, size)},
        }
        filters = _filters(langs, doc_ids, self.owners, self.scope, self.country)
        if filters:
            # Lucene applies the filters during the search, not after it
            knn["filter"] = {"bool": {"filter": filters}}
        body = {"size": size, "_source": SOURCE, "query": {"knn": {"embedding": knn}}}
        return _hits(self.client.search(index=self.index, body=body))

    def hybrid(
        self, query: str, size: int = 10, depth: int = 50, langs=None, doc_ids=None, vector=None
    ) -> list[Hit]:
        if not vector:  # no vector given: embed the query now
            vector = self.embedder.embed([query])[0]
        bm25_hits = self.bm25(query, depth, langs, doc_ids)
        dense_hits = self.dense(query, depth, langs, doc_ids, vector)
        return rrf(bm25_hits, dense_hits, size=size)

    def per_language(self, query: str, size: int = 10, depth: int = 50, doc_ids=None) -> list[Hit]:
        vector = self.embedder.embed([query])[0]
        # one hybrid list per corpus language, then merged
        lists = []
        for lang in LANGS:
            lists.append(self.hybrid(query, depth, depth, [lang], doc_ids, vector))
        return rrf(*lists, size=size)

    def bilingual(
        self,
        query: str,
        size: int = 10,
        depth: int = 50,
        doc_ids=None,
        translation: str | None = None,
        translation_weight: float = 1.0,
    ) -> list[Hit]:
        if translation is None:
            translation, _ = self.translator.to_other_language(query)
        if not translation.strip():  # the model returned no translation: use the question alone
            return self.hybrid(query, size, depth, None, doc_ids)
        question_hits = self.hybrid(query, depth, depth, None, doc_ids)
        translation_hits = self.hybrid(translation, depth, depth, None, doc_ids)
        return rrf(question_hits, translation_hits, size=size, weights=[1.0, translation_weight])

    def bilingual_union(
        self,
        query: str,
        size: int = 20,
        extra: int = 10,
        doc_ids=None,
        translation: str | None = None,
        base: str = "hybrid",
    ) -> list[Hit]:
        """The question's own top `size`, then up to `extra` more from its translation.

        This is made for a reranker. All the question's candidates are kept. (When the
        two lists were merged by RRF instead, the translation's results pushed some of
        them out, and questions answered in their own language lost.) The translation
        still adds the best chunks of the other language.
        `base` is the first-stage search used for both: "hybrid" (the one the service
        uses) or "dense" (for the ablation)."""
        if translation is None:
            translation, _ = self.translator.to_other_language(query)

        def first_stage(q: str) -> list[Hit]:
            if base == "dense":
                return self.dense(q, size, None, doc_ids)
            return self.hybrid(q, size, 50, None, doc_ids)

        own = first_stage(query)
        if not translation.strip():
            return own
        seen = {h.chunk_id for h in own}
        # the translation's results that the question's list does not have yet
        more = []
        for h in first_stage(translation):
            if h.chunk_id not in seen:
                more.append(h)
        return own + more[:extra]

    def bilingual_union_dense(
        self, query: str, size: int = 20, extra: int = 10, doc_ids=None
    ) -> list[Hit]:
        """bilingual_union with dense search only, for the ablation (eval/run_retrieval.py)."""
        return self.bilingual_union(query, size, extra, doc_ids, base="dense")

    def wide(
        self,
        query: str,
        size: int = 20,
        extra: int = 10,
        each: int = 5,
        refs: int = 5,
        defs: int = 3,
        doc_ids=None,
        translation: str | None = None,
        statute_terms: str | None = None,
        fused: bool = False,
    ) -> list[Hit]:
        """Build the reranker's candidate pool: about 70 chunks, and 78 at most.

        We keep the name "wide" because it is also the name of the evaluation system
        (`wide+rerank+jur`). The pool is built in five parts, in this order. Each part
        adds only chunks that are not in the pool yet.

        1. Hybrid lists: the question's top `size`, then up to `extra` new chunks from
           the top `size` of its translation, and the same from the statute-terms query
           (see part 4).
        2. Each first-stage list on its own: the top `each` of BM25 and of dense, for
           each of the three queries. Why: RRF ranks a chunk that only one list puts
           high below chunks that both lists put in the middle. Of 49 misses of the
           service (gold chunk not in the top 6), one gold chunk was 3rd in BM25 but
           38th after the merge.
        3. Cross-references (`references`): a Korean statute often leaves a figure, an
           authority or a procedure to a decree or rule ("대통령령으로 정한다"). Then the
           answer is in the decree article that cites it ("법 제39조제3항제6호"), and that
           article shares few words with the question. 15 of the 49 misses were such a
           decree or rule article, while the law article it cites was found.
        4. The question in the statute's own terms (`LlmTranslator.to_statute_terms`),
           used like the translation in parts 1 and 2. A question that describes a
           situation ("주변에서 계약기간을 1년으로 하라는데"), or one that uses a
           provision's popular name, shares few words with the article. Giving this
           query its own lists (2026-11-28) brought in 3 of 10 chunks that the test-set
           pool had missed, and made the pool about 10 chunks larger. After reranking,
           the dev sets came out even (134 of 137 in the top 6 either way). We kept it so
           that all three queries follow the same rule. Since 2026-11-28 its hybrid list
           comes together with the other two hybrid lists (first all hybrid lists, then
           all single lists), not after the single lists of the question and its
           translation.
        5. Definition articles (`definitions`): a question like "평균임금은 어떻게
           계산하나요" is answered by 제2조(정의). That article lists dozens of terms, so
           it matches no single question well.

        BM25 (here and in parts 3 and 5) searches the question and its translation with
        the statute terms of their everyday words added at the end (terms.expand: for
        집주인 it adds 임대인). It searches the statute-terms query as it is. The vector
        search embeds each query as it is.
        """
        if translation is None:
            translation, _ = self.translator.to_other_language(query)
        if statute_terms is None and hasattr(self.translator, "to_statute_terms"):
            statute_terms = self.translator.to_statute_terms(query)
        # the question, and its translation if there is one
        queries = [query]
        if translation.strip():
            queries.append(translation)
        terms_query = ""
        if statute_terms:
            terms_query = statute_terms.strip()
        # the same text as the question or the translation: do not search it twice
        if terms_query in queries:
            terms_query = ""
        # the texts the vector search embeds: the queries, then the statute-terms query
        texts = list(queries)
        if terms_query:
            texts.append(terms_query)
        # All but the cross-references (they need this pool) are independent: sent at once.
        # Sent one after another (the BM25 and vector searches of each query, their
        # embeddings, the definitions search, then the cross-reference searches), wide
        # took 0.78 s at the median on 40 dev questions; sent at once, 0.27 s with the
        # same pool (2026-11-28, docs/decisions.md).
        # What every BM25 search here sends (the main one, definitions and references):
        # the question and its translation, each with the statute terms of its everyday
        # words added (집주인 gets 임대인), and the statute-terms query as it is (it is
        # already in those terms).
        bm25_queries = [expand(q) for q in queries]
        if terms_query:
            bm25_queries.append(terms_query)
        vectors = self.embedder.embed(texts)
        with ThreadPoolExecutor(8) as pool:
            # Submit every search first, so they run in parallel. Then collect the results.
            bm25_jobs = []
            for q in bm25_queries:
                bm25_jobs.append(pool.submit(self.bm25, q, 50, None, doc_ids))
            dense_jobs = []
            for text, vector in zip(texts, vectors, strict=True):
                dense_jobs.append(pool.submit(self.dense, text, 50, None, doc_ids, vector))
            definitions_job = pool.submit(self.definitions, bm25_queries, doc_ids)
            bm25_lists = [job.result() for job in bm25_jobs]
            dense_lists = [job.result() for job in dense_jobs]
        # one (hybrid, bm25, dense) triple per query: the question, its translation, and
        # the statute-terms query
        lists = []
        for bm25_hits, dense_hits in zip(bm25_lists, dense_lists, strict=True):
            hybrid_hits = rrf(bm25_hits, dense_hits, size=size)
            lists.append((hybrid_hits, bm25_hits, dense_hits))
        out: dict[str, Hit] = {}  # the pool, in the order chunks were added

        def add(hits, n):
            """Add the first n of `hits` that are not in the pool yet."""
            new_hits = []
            for h in hits:
                if h.chunk_id not in out:
                    new_hits.append(h)
            for h in new_hits[:n]:
                out[h.chunk_id] = h

        for i, (hybrid_list, _, _) in enumerate(lists):  # part 1: all hybrid lists first
            if i == 0:  # the question's own list
                add(hybrid_list, size)
            else:
                add(hybrid_list, extra)
        for _, bm25_hits, dense_hits in lists:  # part 2: then each single list
            add(bm25_hits, each)
            add(dense_hits, each)
        # every single (BM25 or dense) list, used when `fused` is set
        result_lists = []
        for _, bm25_hits, dense_hits in lists:
            result_lists.append(bm25_hits)
            result_lists.append(dense_hits)
        if terms_query:
            queries.append(terms_query)
        reference_hits = self.references(bm25_queries, list(out.values()), doc_ids)
        definition_hits = definitions_job.result()
        add(reference_hits, refs)
        add(definition_hits, defs)
        result_lists += [reference_hits, definition_hits]
        # Saved for the reranker's passage windows: the queries as asked. (The statute
        # words that BM25 adds are only synonyms, and the statute-terms query already
        # contains such words.)
        self.last_queries = queries
        candidates = list(out.values())
        # Order the pool by one RRF over all its lists, instead of the order the chunks
        # were added in.
        if fused:
            fused_rank = {}  # chunk id -> its place in one RRF over every list
            for i, h in enumerate(rrf(*result_lists, size=10_000)):
                fused_rank[h.chunk_id] = i

            def fused_place(h: Hit) -> int:
                # a chunk not in that ranking goes last
                return fused_rank.get(h.chunk_id, len(fused_rank))

            candidates.sort(key=fused_place)
        return candidates

    def wide_no_terms(self, query: str, size: int = 20, **kw) -> list[Hit]:
        """wide without the statute-terms query (an ablation that shows what that LLM call adds)."""
        return self.wide(query, size, statute_terms="", **kw)

    def wide_fused(self, query: str, size: int = 20, **kw) -> list[Hit]:
        """wide with the pool ordered by RRF over all its lists (an ablation)."""
        return self.wide(query, size, fused=True, **kw)

    def references(
        self,
        queries: list[str],
        hits: list[Hit],
        doc_ids=None,
        per_article: int = 3,
        articles: int = 15,
    ) -> list[Hit]:
        """Find the decree and rule chunks that cite the law (or decree) articles in `hits`.

        For example, for "제39조(과태료)" of kr-equal-employment-law, it finds the chunks
        of the -dec and -rul documents that contain the phrase "법 제39". (For a decree
        article, the phrase is "영 제N조".) For each article it keeps the best
        `per_article` chunks by BM25 on the queries. The queries are the question, its
        translation and the statute-terms query (`wide`'s BM25 queries), because an
        English question shares no words with a Korean decree table. All the chunks found
        are returned ordered by that score.

        The first version looked only at the first 8 articles and scored with the
        question alone. For a question about a fine asked in English, the 제39조(과태료)
        article was 9th among the candidates, so the decree's table of fines never came
        up."""
        seen = set()  # the (family, kind, article number) triples already looked up
        found = {}  # chunk id: its best hit over all the searches
        bodies = []  # one search per cited article
        for h in hits:
            doc_id = h.source.get("doc_id", "")
            article_match = RE_ARTICLE.match(h.source.get("heading") or "")
            family, _, kind = doc_id.rpartition("-")
            if not article_match or not doc_id.startswith("kr-") or kind not in CITED_BY:
                continue
            key = (family, kind, article_match.group(1))
            if key in seen:
                continue
            seen.add(key)
            if len(seen) > articles:
                break
            article_no = article_match.group(1)
            # the documents that cite this kind of document: the family's decree, rule, or both
            targets = [f"{family}-{k}" for k in CITED_BY[kind]]
            if doc_ids:  # only the documents the search is limited to
                allowed = []
                for t in targets:
                    if t in doc_ids:
                        allowed.append(t)
                targets = allowed
            if not targets:
                continue
            filters = _filters(None, targets, self.owners, self.scope, self.country)
            # nori keeps the word 법. ("「근로기준법」 제39조" also matches, because nori
            # splits it into 근로 / 기준 / 법 39.)
            if kind == "law":
                cites = {"match_phrase": {"search_text": f"법 제{article_no}"}}
            else:
                # But nori drops 영 and 제: "영 제2" became just "2", which matched 1,390
                # of the 1,852 rule chunks. The standard (English) analyzer keeps "영",
                # and keeps "제2조제1항" as one token, so we search that field instead.
                prefix = {"query": f"영 제{article_no}조", "max_expansions": 50}
                cites = {"match_phrase_prefix": {"search_text.en": prefix}}
            filters.append(cites)
            # Scored like the main BM25 search (most_fields). There is no minimum match:
            # a decree article that cites the act shares few words with the question,
            # and that is exactly why we fetch it this way.
            should = _bm25_clauses(queries)
            query_body = {"bool": {"should": should, "filter": filters}}
            bodies.append({"size": per_article, "_source": SOURCE, "query": query_body})

        def run_search(body: dict) -> dict:
            return self.client.search(index=self.index, body=body)

        # up to 15 searches, independent of each other, so they are sent at once
        with ThreadPoolExecutor(8) as pool:
            results = list(pool.map(run_search, bodies))
        # merged in article order, the same as when they were run one by one
        for res in results:
            for r in _hits(res):
                # keep each chunk once, with its highest score
                if r.chunk_id not in found or r.score > found[r.chunk_id].score:
                    found[r.chunk_id] = r
        return sorted(found.values(), key=lambda r: (-r.score, r.chunk_id))

    def definitions(self, queries: list[str], doc_ids=None, size: int = 3) -> list[Hit]:
        """Find the definition articles that best match the queries by BM25.

        Definition articles are headed like "제2조(정의)" or "§ 1024.2 Definitions.". A
        question about what a term means, or how it is computed, is answered there. The
        70-document corpus has 133 such chunks. `queries` are given in the form BM25
        searches them (`wide` passes them already expanded)."""
        should = _bm25_clauses(queries)
        # Match "제2조(정의)" and "제10조의3(권리금의 정의 등)": the word 정의 on its own,
        # not inside "조정의" or "결정의".
        heading_patterns = [
            {"wildcard": {"heading": "*(정의*"}},
            {"wildcard": {"heading": "* 정의*"}},
            {"wildcard": {"heading": {"value": "*definition*", "case_insensitive": True}}},
        ]
        heading = {"bool": {"should": heading_patterns, "minimum_should_match": 1}}
        filters = _filters(None, doc_ids, self.owners, self.scope, self.country)
        filters.append(heading)
        query_body = {"bool": {"should": should, "minimum_should_match": 1, "filter": filters}}
        body = {"size": size, "_source": SOURCE, "query": query_body}
        return _hits(self.client.search(index=self.index, body=body))


def _bm25_clauses(queries: list[str]) -> list[dict]:
    """One BM25 clause (both analyzers, most_fields) for each query that is not blank."""
    clauses = []
    for q in queries:
        if q.strip():
            match = {"query": q, "fields": ["search_text", "search_text.en"], "type": "most_fields"}
            clauses.append({"multi_match": match})
    return clauses


# a Korean article heading: "제39조(과태료)", "제18조의3(난임치료휴가) [2026. 11. 27. 시행]"
RE_ARTICLE = re.compile(r"제(\d+)조(?:의\d+)?\(")
# Which documents cite a law or decree article. The decree and the rule cite a law
# article as "법 제N조". The rule cites a decree article as "영 제N조".
CITED_BY = {"law": ("dec", "rul"), "dec": ("rul",)}
