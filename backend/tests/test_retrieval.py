from sdrag.ingest.corpus import load_corpus
from sdrag.retrieval.embed import CachedEmbedder
from sdrag.retrieval.search import Hit, Searcher, rrf


def hits(*ids):
    return [Hit(i, 0.0, {"chunk_id": i}) for i in ids]


def test_rrf_favors_chunks_high_in_both_lists():
    fused = rrf(hits("a", "b", "c"), hits("c", "a", "d"), size=4)
    assert [h.chunk_id for h in fused] == ["a", "c", "b", "d"]
    assert fused[0].score == 1 / 61 + 1 / 62


def test_rrf_breaks_ties_by_id():
    assert [h.chunk_id for h in rrf(hits("b"), hits("a"))] == ["a", "b"]


def test_cached_embedder_pays_once(tmp_path):
    class Counting:
        name, dims, calls = "fake:2", 2, 0

        def embed(self, texts):
            Counting.calls += len(texts)
            return [[float(len(t)), 1.0] for t in texts]

    e = CachedEmbedder(Counting(), tmp_path)
    assert e.embed(["가", "나다"]) == [[1.0, 1.0], [2.0, 1.0]]
    assert e.embed(["나다", "라"]) == [[2.0, 1.0], [1.0, 1.0]]
    assert Counting.calls == 3  # "나다" came from the cache


class FakeClient:
    def __init__(self):
        self.bodies = []

    def search(self, index, body):
        self.bodies.append(body)
        return {"hits": {"hits": [{"_id": "x#0", "_score": 1.0, "_source": {}}]}}


class FakeEmbedder:
    name, dims = "fake", 2

    def embed(self, texts):
        return [[0.1, 0.2] for _ in texts]


def test_filters_reach_bm25_and_knn():
    client = FakeClient()
    s = Searcher(client, "chunks-structure", FakeEmbedder())
    s.hybrid("해고 예고", size=5, depth=20, langs=["ko"], doc_ids=["kr-labor-standards-law"])
    bm25, dense = client.bodies
    want = [{"terms": {"lang": ["ko"]}}, {"terms": {"doc_id": ["kr-labor-standards-law"]}}]
    assert bm25["query"]["bool"]["filter"] == want
    knn = dense["query"]["knn"]["embedding"]
    assert knn["filter"] == {"bool": {"filter": want}} and knn["k"] == 20


def test_per_language_searches_each_language_once_with_one_embedding():
    client = FakeClient()

    class Once(FakeEmbedder):
        calls = 0

        def embed(self, texts):
            Once.calls += 1
            return super().embed(texts)

    Searcher(client, "i", Once()).per_language("overtime pay")
    langs = [
        b["query"]["bool"]["filter"][0]["terms"]["lang"]
        for b in client.bodies
        if "bool" in b["query"]
    ]
    assert langs == [["ko"], ["en"]] and Once.calls == 1


def test_corpus_resolves_scans_and_skips_eval_truth(tmp_path):
    (tmp_path / "manifest.csv").write_text(
        "id,lang,source,title,url,format,tags,license,acquisition,sha256\n"
        "kr-a-law,ko,s,법,u,scan,legal;scan,KR-CA-7,manual,x\n"
        "kr-a-law-truth,ko,s,법,u,hwpx,legal;eval-truth,KR-CA-7,manual,x\n"
        "us-b,en,s,Act,u,pdf,legal,US-PD-105,auto,x\n",
        encoding="utf-8",
    )
    corpus = tmp_path / "raw" / "corpus"
    corpus.mkdir(parents=True)
    docs = load_corpus(tmp_path)
    assert [(d.id, d.file_type) for d in docs] == [("kr-a-law", "scan"), ("us-b", "pdf")]
    assert docs[0].path == corpus / "kr" / "labor" / "scans" / "kr-a-law.pdf"
    assert docs[1].path == corpus / "us" / "labor" / "us-b.pdf"
    # a fresh clone has no data/raw/: the packed copies in data/corpus/ are used
    corpus.rmdir()
    assert [d.path.name for d in load_corpus(tmp_path)] == ["kr-a-law.pdf", "us-b.pdf"]
    assert load_corpus(tmp_path)[0].path.parent == tmp_path / "corpus"


def test_owners_filter_reaches_every_query():
    client = FakeClient()
    s = Searcher(client, "i", FakeEmbedder(), owners=["user-1", "public"])
    s.hybrid("해고")
    bm25, dense = client.bodies
    want = {"terms": {"owner": ["user-1", "public"]}}
    assert bm25["query"]["bool"]["filter"] == [want]
    assert dense["query"]["knn"]["embedding"]["filter"] == {"bool": {"filter": [want]}}


def test_scope_limits_every_query_to_the_chosen_documents():
    client = FakeClient()
    Searcher(client, "i", FakeEmbedder(), owners=["u", "public"], scope=["kr-a-law"]).hybrid("해고")
    bm25, dense = client.bodies
    want = [{"terms": {"owner": ["u", "public"]}}, {"terms": {"doc_id": ["kr-a-law"]}}]
    assert bm25["query"]["bool"]["filter"] == want
    assert dense["query"]["knn"]["embedding"]["filter"] == {"bool": {"filter": want}}


def test_country_filter_drops_only_the_other_countrys_public_statutes():
    client = FakeClient()
    Searcher(
        client, "chunks-structure", FakeEmbedder(), owners=["u1", "public"], country="kr"
    ).hybrid("notice of dismissal", size=5, depth=20)
    for f in (client.bodies[0]["query"]["bool"]["filter"],
              client.bodies[1]["query"]["knn"]["embedding"]["filter"]["bool"]["filter"]):  # fmt: skip
        dropped = f[1]["bool"]["must_not"][0]["bool"]
        assert dropped["filter"] == [{"term": {"owner": "public"}}]  # uploads are kept
        assert dropped["should"] == [{"prefix": {"doc_id": "us-"}}]


class Reply:
    def __init__(self, text):
        self.text, self.input_tokens, self.output_tokens = text, 0, 0


class OneWord:
    def __init__(self, text):
        self.text, self.systems = text, []

    def complete(self, system, user, max_tokens=1024, temperature=0.0):
        self.systems.append(system)
        return Reply(self.text)


def test_jurisdiction_reads_the_label_and_defaults_to_no_filter():
    from sdrag.retrieval.jurisdiction import jurisdiction

    assert jurisdiction(OneWord("<think>maybe KR?</think>US"), "Is overtime paid?") == "us"
    assert jurisdiction(OneWord("KR"), "Severance pay in Korea?") == "kr"
    for text in ("BOTH", "NONE", "I cannot tell"):
        assert jurisdiction(OneWord(text), "question") is None
    chat = OneWord("KR")
    jurisdiction(chat, "해고 예고는 언제 해야 하나요?")
    assert "KR (the question is in Korean)" in chat.systems[0]


def test_agent_document_list_follows_the_country():
    from sdrag.service import is_other_country

    docs = [{"id": "kr-a-law", "owner": "public"}, {"id": "us-b", "owner": "public"},
            {"id": "u-x", "owner": "u1"}]  # fmt: skip
    assert [d["id"] for d in docs if not is_other_country(d, "kr")] == ["kr-a-law", "u-x"]


class ArticleClient(FakeClient):
    """Returns one law article for every search; records the reference queries."""

    def search(self, index, body):
        self.bodies.append(body)
        src = {
            "doc_id": "kr-equal-employment-law",
            "heading": "제39조(과태료) [2026. 11. 27. 시행]",
        }
        return {
            "hits": {"hits": [{"_id": "kr-equal-employment-law#90", "_score": 1.0, "_source": src}]}
        }


def test_references_look_for_decree_and_rule_chunks_citing_the_article():
    client = ArticleClient()
    s = Searcher(client, "chunks-structure", FakeEmbedder(), country="kr")
    s.references(
        "육아기 근로시간 단축 거부 과태료",
        [Hit("x", 1.0, client.search("", {})["hits"]["hits"][0]["_source"])],
    )
    body = client.bodies[-1]["query"]["bool"]
    assert {"match_phrase": {"search_text": "법 제39"}} in body["filter"]
    assert {"terms": {"doc_id": ["kr-equal-employment-dec", "kr-equal-employment-rul"]}} in body[
        "filter"
    ]


def test_wide_keeps_bilingual_union_first_and_adds_each_list():
    client = FakeClient()
    s = Searcher(client, "chunks-structure", FakeEmbedder())
    hits = s.wide("해고 예고", translation="dismissal notice")
    assert [h.chunk_id for h in hits] == ["x#0"]  # every list returned the same chunk: no repeats
    assert (
        len(client.bodies) == 5
    )  # bm25 and dense for the question and its translation, definitions


def test_wide_searches_the_statute_terms_too():
    client = FakeClient()
    s = Searcher(client, "chunks-structure", FakeEmbedder())
    s.wide("집주인이 계약기간을 1년으로 하재요", translation="landlord one-year lease",
           statute_terms="주택임대차보호법 임대차기간 2년")  # fmt: skip
    assert len(client.bodies) == 7  # bm25 + dense for question, translation, terms; definitions
    bm25_queries = [b["query"]["bool"]["must"]["multi_match"]["query"]
                    for b in client.bodies if "must" in b["query"].get("bool", {})]  # fmt: skip
    assert "주택임대차보호법 임대차기간 2년" in bm25_queries  # sent at once: in no fixed order


def test_wide_adds_the_statute_terms_own_lists():
    s = Searcher(FakeClient(), "chunks-structure", FakeEmbedder())
    terms = "주택임대차보호법 임대차기간"

    def listed(prefix, q):
        return [Hit(f"{prefix}{'t' if q == terms else 'q'}#{i}", 1.0, {}) for i in range(30)]

    s.bm25 = lambda q, *a, **k: listed("b", q)
    s.dense = lambda q, *a, **k: listed("d", q)
    s.references = lambda *a, **k: []
    s.definitions = lambda *a, **k: []
    ids = {h.chunk_id for h in s.wide("집주인이 1년만 살래요", translation="", statute_terms=terms)}
    # the fused top 10 takes the first 5 of each; each list then adds its next 5
    assert {"bt#7", "dt#7"} <= ids and "bt#10" not in ids


def test_wide_takes_every_hybrid_list_before_the_single_lists():
    s = Searcher(FakeClient(), "chunks-structure", FakeEmbedder())
    tag = {"해고 예고": "q", "dismissal notice": "t", "근로기준법 해고의 예고": "s"}

    def listed(kind, q):
        return [Hit(f"{kind}{tag[q.split(' ', 1)[0] if q not in tag else q]}#{i}", 1.0, {})
                for i in range(30)]  # fmt: skip

    s.bm25 = lambda q, *a, **k: listed("b", next(x for x in tag if q.startswith(x)))
    s.dense = lambda q, *a, **k: listed("d", q)
    s.references = lambda *a, **k: []
    s.definitions = lambda *a, **k: []
    order = [h.chunk_id for h in s.wide("해고 예고", translation="dismissal notice",
                                         statute_terms="근로기준법 해고의 예고")]  # fmt: skip
    first_single = len(order) - 30  # the six single lists add 5 new ones each, last
    hybrid, single = order[:first_single], order[first_single:]
    assert len(hybrid) == 40 and {x[1] for x in hybrid} == {"q", "t", "s"}
    assert hybrid[20][1] == "t" and hybrid[30][1] == "s"  # question 20, translation 10, terms 10
    assert [x[:2] for x in single[::5]] == ["bq", "dq", "bt", "dt", "bs", "ds"]


def test_definitions_search_only_definition_articles():
    client = FakeClient()
    Searcher(client, "chunks-structure", FakeEmbedder(), country="kr").definitions(
        ["평균임금 계산"]
    )
    f = client.bodies[0]["query"]["bool"]["filter"]
    assert any("wildcard" in str(x) and "(정의*" in str(x) and " 정의*" in str(x) for x in f)


def test_reranker_reads_numbers_as_strings_and_a_cut_off_reply():
    from sdrag.common.llm import Completion
    from sdrag.retrieval.rerank import LlmReranker

    class Chat:
        name = "fake"

        def __init__(self, text):
            self.text = text

        def complete(self, system, user, max_tokens=1024, temperature=0.0):
            return Completion(self.text, 1, 1, "end_turn")

    hits = [Hit(f"c{i}", 1.0, {"text": f"t{i}"}) for i in range(1, 5)]
    order = lambda text: [h.chunk_id for h in LlmReranker(Chat(text)).rerank("q", hits)]
    assert order('{"ranking": ["3", "1"]}') == ["c3", "c1", "c2", "c4"]
    assert order('{"ranking": [4, 2, 1') == ["c4", "c2", "c1", "c3"]  # max_tokens cut it
    assert order('{"ranking": [true, 2]}') == ["c2", "c1", "c3", "c4"]  # true is not 1
    assert order('{"ranking": 5}') == ["c1", "c2", "c3", "c4"]  # not a list: first-stage order


def test_a_chunk_is_marked_ocr_if_any_of_its_pages_was_scanned():
    from pathlib import Path

    from sdrag.ingest.chunk import Chunk
    from sdrag.ingest.corpus import DocInfo
    from sdrag.retrieval.index import to_source

    doc = DocInfo("d", "ko", "t", "pdf", (), Path("d.pdf"))

    def ocr(start, end):
        return to_source(doc, Chunk("d", 0, "x", 0, 1, "text", None, start, end), [0.0], {3})["ocr"]

    assert ocr(2, 3) and ocr(3, None) and not ocr(1, 2) and not ocr(None, None)


class BusyNode:
    """A fake search node that refuses some documents as busy (429), or for good."""

    def __init__(self, busy_times: int, bad_id: str = ""):
        self.busy_times = busy_times  # how many requests refuse document "a" as busy
        self.bad_id = bad_id  # a document refused for good (400)
        self.sent = []  # the ids of each request, in order
        # the helper turns each document into JSON with the client's own serializer
        from types import SimpleNamespace

        from opensearchpy.serializer import JSONSerializer

        self.transport = SimpleNamespace(serializer=JSONSerializer())

    def bulk(self, body, **kwargs):
        import json

        lines = body.strip().split("\n")
        ids = []
        for line in lines[0::2]:  # action lines; the source lines are in between
            ids.append(json.loads(line)["index"]["_id"])
        self.sent.append(ids)
        items = []
        for i in ids:
            status = 201
            if i == "a" and len(self.sent) <= self.busy_times:
                status = 429
            if i == self.bad_id:
                status = 400
            items.append({"index": {"_id": i, "status": status}})
        return {"errors": status != 201, "items": items}


def _sources(*ids):
    sources = []
    for i in ids:
        sources.append({"chunk_id": i, "text": i})
    return sources


def test_bulk_index_sends_again_only_the_documents_refused_as_busy(monkeypatch):
    import opensearchpy.helpers.actions

    from sdrag.retrieval import index

    monkeypatch.setattr(opensearchpy.helpers.actions.time, "sleep", lambda s: None)
    node = BusyNode(busy_times=2)
    index.bulk_index(node, "i", _sources("a", "b", "c"))
    assert node.sent == [["a", "b", "c"], ["a"], ["a"]]


def test_bulk_index_raises_for_a_document_refused_for_good(monkeypatch):
    import opensearchpy.helpers.actions
    import pytest
    from opensearchpy.helpers import BulkIndexError

    from sdrag.retrieval import index
    from sdrag.worker.job import _transient

    monkeypatch.setattr(opensearchpy.helpers.actions.time, "sleep", lambda s: None)
    node = BusyNode(busy_times=0, bad_id="b")
    with pytest.raises(BulkIndexError) as e:
        index.bulk_index(node, "i", _sources("a", "b"))
    assert not _transient(e.value)  # a bad document is not worth another try
    # busy every time: after the helper's 5 retries, an error the worker tries again
    node = BusyNode(busy_times=99)
    with pytest.raises(BulkIndexError) as e:
        index.bulk_index(node, "i", _sources("a", "b"))
    assert len(node.sent) == 6 and _transient(e.value)
