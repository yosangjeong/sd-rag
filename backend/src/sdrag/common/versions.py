"""Labels that tell apart the two versions of an amended statute article.

The label format is defined only here: this module both writes and reads it.

In law.go.kr statutes, an amendment that is not in force yet comes right after the
article that is in force now (see mark_versions in ingest/parse.py). The parser adds
a label to each heading:

    "제18조의3(난임치료휴가) [2026. 11. 27. 시행]"            the amended version
    "제18조의3(난임치료휴가) [개정 전, 2026. 11. 27. 전까지]"   the version before it

The labels hold only dates. Which version is in force is decided later with today's
date: when answering (agent/answer.py) and in the web page (frontend/src/versions.jsx,
which uses the same format).
"""

import datetime as dt
import re

RE_AMENDED = re.compile(r"\s*\[(\d{4})\. (\d{1,2})\. (\d{1,2})\. 시행\]$")
RE_BEFORE = re.compile(r"\s*\[개정 전, (\d{4})\. (\d{1,2})\. (\d{1,2})\. 전까지\]$")


def amended_label(heading: str, date: str) -> str:
    """The heading of the amended version. `date` is written as the statute writes it,
    for example "2026. 11. 27." """
    return f"{heading} [{date} 시행]"


def before_label(heading: str, date: str) -> str:
    """The heading of the version before the amendment (in force until `date`)."""
    return f"{heading} [개정 전, {date} 전까지]"


def split_label(heading: str) -> tuple[str, str | None, dt.date | None]:
    """Split a heading into three parts.

    Returns (the heading without its label, the kind, the date the amendment takes
    effect). The kind is "amended", "before", or None when there is no label."""
    for rx, kind in ((RE_AMENDED, "amended"), (RE_BEFORE, "before")):
        m = rx.search(heading or "")
        if m:
            year, month, day = (int(g) for g in m.groups())
            try:
                return heading[: m.start()], kind, dt.date(year, month, day)
            except ValueError:  # not a real date, e.g. "2026. 13. 1." (a typo, or an OCR misread)
                break  # so it is not a version label, and the heading stays as it is
    return heading or "", None, None
