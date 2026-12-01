"""Decide which country's law a question is about, so search can leave out the other.

The public corpus holds Korean and US statutes on the same subjects, such as
dismissal, wages and leases. When a legal question names no country, we assume the
asker means their own country: a Korean question means Korean law, and an English
question means US law (the only two countries in the corpus). Without this filter,
an English question about paid leave still got Korean articles ranked first, and the
answer step had to sort them out (docs/decisions.md, section on jurisdiction).

One short LLM call answers KR, US, BOTH or NONE:
- The question names a country, its law or one of its statutes: that country.
- It is a legal question but names no country: the country of the question's language.
- It compares the two countries, or asks about both: BOTH (no filter).
- It is not about law (for example, a question on an uploaded report or a manual):
  NONE (no filter).

Only the public statutes are filtered. The user's own uploads are always searched,
whatever their language or country.
"""

import re

from sdrag.common.text import is_korean, strip_think

JURISDICTION_SYSTEM = """You route questions for a search engine whose shared collection holds Korean law and US federal law (labor, employment, workplace safety, real estate, leases, housing). Users also search documents they uploaded, on any topic.
Decide which country's law the question is about:
- KR or US: the question names that country, its government or agencies, its law or one of its statutes (근로기준법, FLSA, OSHA, 주택임대차보호법, the Fair Housing Act, ...).
- If it names none but is a legal question (rights, duties, rules, penalties, procedures, amounts, deadlines set by law, workplace or property matters), answer the country of its language: {own} for this question.
- BOTH: it compares the two countries or asks about both.
- NONE: it is not about law (a question about a specific report, manual, paper, product, or general knowledge).
Answer with one word: KR, US, BOTH or NONE."""

LABELS = {"KR": "kr", "US": "us"}


def jurisdiction(chat, question: str) -> str | None:
    """Return "kr" or "us" to search only that country's public statutes, or None
    for no filter."""
    # The default for a legal question that names no country is the country of its
    # language.
    if is_korean(question):
        own = "KR (the question is in Korean)"
    else:
        own = "US (the question is in English)"
    c = chat.complete(JURISDICTION_SYSTEM.format(own=own), question, max_tokens=300)
    text = strip_think(c.text)
    # only upper case counts, so the "us" in "let us" is not read as a label
    words = re.findall(r"\b(KR|US|BOTH|NONE)\b", text)
    if not words:  # we cannot read the reply, so we use no filter
        return None
    # the last label the model wrote; BOTH and NONE are not in LABELS, so they give None
    return LABELS.get(words[-1])
