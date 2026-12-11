"""Map everyday words to the words the statutes use, to help keyword search.

People ask "집주인이 월세를 올린대요" or "my landlord won't fix the heater", but the
statutes say 임대인, 차임 and lessor. BM25 matches words, so a question written in
everyday words misses the article that answers it. (The embedding search is less
affected.) `expand` adds the statute's terms to the query that BM25 searches. The
question itself is kept, and the vector search embeds the question unchanged.

A word is in the table only if the statutes themselves rarely use it: fewer than
`STATUTE_WORD_MIN_USES` times in that country's corpus (tests/test_terms.py checks
this). Where the statutes use the everyday word too (퇴직금, 산재보험, 연차, landlord,
tenant), adding the formal term only made the query less precise. We measured this on
the evaluation sets: expanding 산재 to "산업재해 업무상 재해" pushed the right article
down in three real questions.

The table is the general vocabulary of Korean labor and housing law and of the US
statutes in the corpus. It was written from the statutes' own terms, not from the
evaluation questions. One part is different, and we say so: popular section names
(such as "RESPA Section 8") mapped to their codified sections. That part was added
after two real CFPB questions that used those names were missed (docs/decisions.md,
"Statute terms").
"""

import re

STATUTE_WORD_MIN_USES = 10

# everyday or administrative Korean words, and the statute terms for them
# (from 주택임대차보호법, 근로기준법 and others)
KO = {
    "집주인": "임대인",
    "건물주": "임대인",
    "세입자": "임차인",
    "월세": "차임",
    "전세금": "보증금",
    "재계약": "계약갱신",
    "계약 연장": "계약갱신",
    "이사하": "인도 주민등록 대항력",
    "이사를": "인도 주민등록 대항력",
    "이사 가": "인도 주민등록 대항력",
    "전입신고": "주민등록 대항력",
    "복비": "중개보수",
    "중개수수료": "중개보수",
    "부동산 사무실": "중개사무소 개업공인중개사",
    "부동산중개업소": "중개사무소 개업공인중개사",
    "공인중개사 사무소": "중개사무소",
    "알바": "단시간근로자",
    "아르바이트": "단시간근로자",
    "파트타임": "단시간근로자",
    "계약직": "기간제근로자",
    "비정규직": "기간제근로자 단시간근로자",
    "월급": "임금",
    "봉급": "임금",
    "연봉": "임금",
    "월급이 밀": "임금 체불",
    "임금이 밀": "임금 체불",
    "못 받은 월급": "체불 임금",
    "잘렸": "해고",
    "짤렸": "해고",
    "해고 통보": "해고의 예고",
    "야근": "연장근로 야간근로",
    "잔업": "연장근로",
    "주말 근무": "휴일근로",
    "휴일 근무": "휴일근로",
    "주휴수당": "주휴일 유급휴일",
    "출산휴가": "출산전후휴가",
    "육휴": "육아휴직",
    "4대보험": "고용보험 산업재해보상보험",
    "고용센터": "직업안정기관",
    "회사가 망": "도산 대지급금",
    "외국인 노동자": "외국인근로자",
}

# everyday English words, and the terms the US statutes in the corpus use for them
# (FLSA, FMLA, OSH Act, Fair Housing Act, RESPA and Regulation X)
EN = {
    "fired": "discharge termination",
    "laid off": "layoff termination",
    "unpaid wages": "back wages",
    "back pay": "back wages",
    "whistleblower": "discrimination complaint retaliation",
    "retaliat": "discrimination complaint",
    "mortgage company": "servicer",
    "loan servicer": "servicer",
    "kickback": "referral fee unearned fees",
    "disabled": "handicap disability",
    "wheelchair": "handicap reasonable modification accommodation",
}

# popular section names, and the codified section (with its heading) each one means
SECTIONS = [
    (r"\bRESPA\s+Section\s+8\b", "12 U.S.C. 2607 prohibition against kickbacks and unearned fees"),
    (r"\bRESPA\s+Section\s+6\b", "12 U.S.C. 2605 servicing of mortgage loans"),
    (r"\bRESPA\s+Section\s+9\b", "12 U.S.C. 2608 title companies"),
    (r"\bRESPA\s+Section\s+10\b", "12 U.S.C. 2609 escrow accounts"),
    (r"\bFLSA\s+Section\s+7\b", "29 U.S.C. 207 maximum hours"),
    (r"\bFLSA\s+Section\s+6\b", "29 U.S.C. 206 minimum wage"),
    (r"\bFLSA\s+Section\s+13\b", "29 U.S.C. 213 exemptions"),
    (r"\bOSH Act\s+Section\s+11\(c\)", "29 U.S.C. 660(c) discharge or discrimination"),
]
# The same tables as compiled patterns. They ignore upper and lower case. An English
# word is matched from its start, so "retaliat" matches "retaliated" and "retaliation".
_SECTIONS = [(re.compile(p, re.IGNORECASE), t) for p, t in SECTIONS]
_EN = []
for _word, _terms in EN.items():
    _EN.append((re.compile(rf"\b{re.escape(_word)}", re.IGNORECASE), _terms))


def expand(query: str) -> str:
    """Query expansion: add to the query the statute terms of the everyday words in it.

    For example, a query with 집주인 gets 임대인 added at the end. This is for BM25 only."""
    add: list[str] = []
    for word, terms in KO.items():
        if word in query:
            add.append(terms)
    for pattern, terms in _EN:
        if pattern.search(query):
            add.append(terms)
    for pattern, terms in _SECTIONS:
        if pattern.search(query):
            add.append(terms)
    # Keep each added word once. dict.fromkeys keeps the first copy and the order.
    # Also skip the words that the query already contains.
    added_words = dict.fromkeys(" ".join(add).split())
    extra = []
    for t in added_words:
        if t.lower() not in query.lower():
            extra.append(t)
    if not extra:
        return query
    return f"{query} {' '.join(extra)}"
