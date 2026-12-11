"""Find the figures in an answer that its cited sources do not contain.

A legal answer is only as good as its periods, ratios and amounts. The answer model
copies these figures without checking them. In the v7 answer run it wrote the decree's
"1분의 100" (which means x100) as "100분의 100" (eval item r0111).

This module compares figures by their value, not by their exact text, because the
answer often writes a figure differently from the source:

- Korean and English: "7일" in a Korean statute is "7 days" in an English answer.
  US statutes write numbers in words ("one thousand eight hundred and forty hours",
  "one and one-half times").
- Fractions and percent: "100분의 25" is 25%, and "1분의 100" is 100 (times).
- Units: 2 weeks is 14 days, 1 year is 12 months, and the other way round: 90 days is
  3 months. A month counts as 30 days, a year as 365 days or 52 weeks. This is
  lenient on purpose (see below).
- "$7.25" is a dollar amount even without the word "dollars".
- In "3~5일", both 3 days and 5 days are checked.

Only quantities are checked. A quantity is a number with a unit (days, months, years,
hours, weeks, percent, won, dollars, times, persons, years of age) or a Korean
fraction. Article numbers, list markers and dates are not checked. A year or a day of
the month in the answer is found among the source's numbers anyway (in its dates or
in its version label).

A figure passes if its value, or the value converted to another unit, appears
anywhere in the cited sources (in their heading or text). This is lenient on purpose:
a check that flags right answers would teach users to ignore it. So the check misses
a wrong figure that happens to appear somewhere else in the source. But it does catch
a figure that the source does not contain at all.
"""

import re

_ONES = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
}
_WORD_SCALES = {"hundred": 100, "thousand": 1000, "million": 10**6, "billion": 10**9}
_FRACTION_WORDS = {
    "one-half": 0.5,
    "onehalf": 0.5,
    "one-third": 1 / 3,
    "two-thirds": 2 / 3,
    "one-quarter": 0.25,
    "one-fourth": 0.25,
    "three-fourths": 0.75,
}
_WORD = "|".join(sorted([*_ONES, *_WORD_SCALES], key=len, reverse=True))
# A run of number words, for example "two thousand two hundred and forty",
# "twenty-six" or "one and one-half".
RE_WORDS = re.compile(
    rf"\b(?:{_WORD})(?:(?:[\s-]+|\s+and\s+)(?:one-half|onehalf|{_WORD}))*\b",
    re.IGNORECASE,
)
# The keys of _FRACTION_WORDS, written out in this order (a lone "half" is not read).
RE_FRACTION_WORD = re.compile(
    r"\b(?:one-half|onehalf|one-third|two-thirds|one-quarter|one-fourth|three-fourths)\b",
    re.IGNORECASE,
)
# A Korean number as used in fractions: "100분의 25", "1천분의 2" (which is 1/500),
# "1분의 100" (which is x100).
#
# How the pattern is built, and why:
# - Each scale word (천, 백, 만, 억) may have digits before it. There are at most 6
#   scale words.
# - The pattern can read any string in only one way. An older version had optional
#   digit runs nested inside each other, and a long "1천1천1천..." then took
#   exponential time.
# - Digit runs are possessive (*+). This means a run of digits is never split between
#   two groups. Without this, a long plain run of digits ("0000...", for example an
#   OCR'd barcode) took cubic time on every failed match.
# - A match never starts inside a run of digits, and "1,234" counts as one run. This is
#   what (?<!\d)(?<!\d,) does. Without it, the regex retried the run from every digit
#   (quadratic time). In "3일,5일" a match still starts at the 5.
# _LEAD_NUM is this start of a number, which the patterns below share.
_LEAD_NUM = r"(?<!\d)(?<!\d,)\d[\d,]*+(?:\.\d+)?"
_KO_NUM = _LEAD_NUM + r"(?:\s*(?:\d[\d,]*+\s*)?[천백만억]){0,6}(?:\s*\d[\d,]*+)?"
RE_FRACTION = re.compile(rf"({_KO_NUM})\s*분의\s*({_KO_NUM})")
RE_RATIO = re.compile(rf"({_LEAD_NUM})\s*(%|퍼센트|percent|배|times)", re.IGNORECASE)
RE_DIGITS = re.compile(r"(?<![\d.])\d[\d,]*(?:\.\d+)?")
# A dollar amount written with the "$" sign only, such as "$7.25" or "$1.5 million".
RE_DOLLAR = re.compile(
    r"\$\s?(\d[\d,]*(?:\.\d+)?)(?:\s*(thousand|million|billion)\b)?", re.IGNORECASE
)
# A Korean amount such as "2억" or "5천만" with no unit after it, as in a question's
# "보증금 2억에". It is read only on the sources' side. There, being lenient can never
# flag a figure by mistake.
RE_KO_BARE = re.compile(
    _LEAD_NUM + r"\s*[억만](?:\s*(?:\d[\d,]*+\s*)?[억천백만]){0,6}(?:\s*\d[\d,]*+)?"
)

# The units a figure in an answer must have to be checked, and how to convert them.
# A unit that is only the start of a longer word is not a unit: 3주택자, 2회사, 5인증,
# 10세대, 3건물.
_UNITS_KO = (
    r"일|개월|달|년|시간|주(?!택|식|소|민|체|요|관)|분|퍼센트|%|원|배|명(?!의|칭|시|령)|"
    r"인(?!정|가|상|하|증|수|원)|세(?!대|금|액|법)|회(?!사|의|계|원)|건(?!강|물|설|축)|"
    r"제곱미터|㎡"  # areas, used in real-estate rules (토지거래허가 thresholds, 주거 면적)
)
_UNITS_EN = (
    r"days?|months?|years?|hours?|weeks?|minutes?|percent|per\s?cent|%|won|dollars?|"
    r"times|employees?|workers?|persons?|people|individuals?|members?|"
    r"square\s(?:feet|foot|meters?|metres?)|sq\.?\s?ft|acres?"
)
# The units of a Korean amount of money or a count (RE_KO_AMOUNT and figures)
_AMOUNT_UNITS_KO = "원|명|인|개|건|회|세대|가구"
# A Korean amount of money or a count: "5천500만원" is 55,000,000, "6억9천만원",
# "5백명" is 500.
RE_KO_AMOUNT = re.compile(
    _LEAD_NUM
    + r"\s*[억천백만](?:\s*(?:\d[\d,]*+\s*)?[억천백만]){0,6}(?:\s*\d[\d,]*+)?"
    + rf"(?=\s*(?:{_AMOUNT_UNITS_KO}))"
)
_AMOUNT_MULTIPLIERS = {
    "thousand": 1e3,
    "million": 1e6,
    "billion": 1e9,
    "천": 1e3,
    "만": 1e4,
    "백만": 1e6,
    "천만": 1e7,
    "억": 1e8,
}
RE_SCALED = re.compile(
    rf"({_LEAD_NUM})\s*(thousand|million|billion|천만|백만|만|억|천)(?=\s*(?:원|won|달러|dollars?))",
    re.IGNORECASE,
)
RE_FIGURE = re.compile(
    rf"(?P<cur>\$)?(?P<num>{_LEAD_NUM})\s*(?P<scale>(?:thousand|million|billion)\s+|천만|백만|만|억|천)?\s*"
    rf"(?P<unit>(?:{_UNITS_EN})\b|(?:{_UNITS_KO}))",
    re.IGNORECASE,
)
RE_RANGE = re.compile(
    rf"({_LEAD_NUM})\s*[~∼～]\s*(\d[\d,]*(?:\.\d+)?)\s*({_UNITS_KO}|(?:{_UNITS_EN})\b)",
    re.IGNORECASE,
)
RE_WORD_FIGURE = re.compile(
    rf"(?P<num>{RE_WORDS.pattern})[\s-]+(?P<unit>(?:{_UNITS_EN})\b)", re.IGNORECASE
)
# Numbers that are not quantities: references to articles and sections.
RE_REFERENCE = re.compile(
    r"제\s?\d+\s?(?:조|항|호|목|장|절|편)(?:의\s?\d+)?|§+\s?[\d.()a-z-]+|"
    r"\b(?:Article|Section|Sec\.|Part|Paragraph)s?\s+[\d.()a-z-]+",
    re.IGNORECASE,
)
# Dates are not checked here. Which version of a statute is in force is decided in
# code (agent/answer.py).
RE_DATE = re.compile(
    r"\d{4}\s*년(?:\s*\d{1,2}\s*월(?:\s*\d{1,2}\s*일)?)?|\d{1,2}\s*월\s*\d{1,2}\s*일|"
    r"\d{4}-\d{2}-\d{2}|\d{4}\.\s?\d{1,2}\.\s?\d{1,2}\.?|"
    r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2},?\s+\d{4}"
)
# List markers: "1." at the start of a line, or "(3)". Circled numbers (①) are not
# digits, so they need no pattern.
RE_LIST = re.compile(r"(?m)^\s*\d+\.(?!\d)|\(\d+\)")
_CONVERT = {
    "week": [7, 1 / 52],
    "year": [12, 365, 52],
    "month": [1 / 12, 30],
    "day": [24, 1 / 7, 1 / 30, 1 / 365],
    "hour": [1 / 24],
}
_UNIT_KIND = {
    "일": "day",
    "개월": "month",
    "달": "month",
    "년": "year",
    "시간": "hour",
    "주": "week",
}


def _num(s: str) -> float:
    return float(s.replace(",", ""))


def _word_number_value(s: str) -> float | None:
    """Return the value of an English number phrase.

    For example, "two thousand two hundred and forty" is 2240, and "one and one-half"
    is 1.5. Returns None when the phrase has no number word.
    """
    total, cur, frac, seen = 0, 0, 0.0, False
    for tok in re.split(r"[\s-]+|\band\b", s.lower().replace("one-half", "onehalf")):
        if not tok:
            continue
        if tok in ("onehalf", "half"):
            frac = 0.5
        elif tok in _ONES:
            cur += _ONES[tok]
            seen = True
        elif tok in _WORD_SCALES:
            cur = max(cur, 1) * _WORD_SCALES[tok]
            if _WORD_SCALES[tok] >= 1000:  # "thousand" and larger words close a group
                total = total + cur
                cur = 0
            seen = True
    if seen:
        return total + cur + frac
    if frac:
        return frac  # "half" alone
    return None


def korean_amount(s: str) -> float:
    """Return the value of a Korean amount: "6억9천만" is 690000000.

    억 and 만 close a group of digits. 천 and 백 multiply digits inside a group.
    """
    total, group = 0.0, 0.0
    for num, unit in re.findall(r"(\d[\d,]*(?:\.\d+)?)?\s*(억|만|천|백|$)", s.strip()):
        v = _num(num) if num else None
        if unit in ("천", "백"):
            # 천 and 백 multiply the digits before them. With no digits, "천" alone is 1000.
            count = v if v is not None else 1
            scale = 1000 if unit == "천" else 100
            group += count * scale
        elif unit in ("만", "억"):
            # 만 and 억 close the group: the group's value so far, times 10^4 or 10^8.
            digits = v or 0
            group_value = group + digits
            if not group_value:  # "만" alone means one 만
                group_value = 1
            scale = 1e4 if unit == "만" else 1e8
            total += group_value * scale
            group = 0.0
        else:  # the end of the string: add what is left over
            digits = v or 0
            total += group + digits
            group = 0.0
    return total


def _unit_kind(unit: str) -> str:
    """Return the kind of a time unit ("day", "month", ...), or "" for any other unit."""
    if unit in _UNIT_KIND:  # a Korean unit
        return _UNIT_KIND[unit]
    u = unit.lower().rstrip("s")  # "Days" -> "day"
    if u in _CONVERT:
        return u
    return ""


def _dollar_value(m: re.Match) -> float:
    """Return the amount of a RE_DOLLAR match: "$7.25" is 7.25, "$1.5 million" is 1500000."""
    amount = _num(m.group(1))
    scale_word = m.group(2)
    if scale_word:
        amount = amount * _AMOUNT_MULTIPLIERS[scale_word.lower()]
    return amount


def _drop_non_quantities(text: str) -> str:
    """The text without article references and list markers, which are not quantities."""
    text = RE_REFERENCE.sub(" ", text)
    return RE_LIST.sub(" ", text)


def source_values(text: str) -> tuple[set[float], set[float]]:
    """Return two sets of numbers found in a source text, after _drop_non_quantities.

    The first set has every number in the source: numbers in digits, numbers in words,
    and each fraction both as a ratio and as a percent.
    The second set has only the ratios: fractions, percents divided by 100, and
    multipliers ("3배", "1.5 times").
    The caller drops the references first (unsupported does it once, for this and for
    its own search of bare numbers).
    """
    vals: set[float] = set()
    ratios: set[float] = set()
    for m in RE_FRACTION.finditer(text):
        den = korean_amount(m.group(1))
        num = korean_amount(m.group(2))
        if den:
            ratios.add(round(num / den, 6))
            vals.add(round(num / den, 6))  # as a ratio
            vals.add(round(100 * num / den, 6))  # as percent
    rest = RE_FRACTION.sub(" ", text)
    for m in RE_DIGITS.finditer(rest):
        vals.add(round(_num(m.group()), 6))
    for m in RE_KO_AMOUNT.finditer(rest):
        vals.add(round(korean_amount(m.group()), 6))
    for m in RE_KO_BARE.finditer(rest):
        vals.add(round(korean_amount(m.group()), 6))
    for m in RE_SCALED.finditer(rest):  # 50만원 is 500000, 1.5 million won is 1500000
        vals.add(round(_num(m.group(1)) * _AMOUNT_MULTIPLIERS[m.group(2).lower()], 6))
    # "$1.5 million", read the same way as in an answer (see figures below)
    for m in RE_DOLLAR.finditer(rest):
        vals.add(round(_dollar_value(m), 6))
    for m in RE_RATIO.finditer(rest):
        v = _num(m.group(1))
        unit = m.group(2)
        is_multiplier = unit == "배" or unit.lower().startswith("time")
        if is_multiplier:  # "3배", "1.5 times": the ratio is the number itself
            ratios.add(round(v, 6))
        else:  # a percent: 25% is the ratio 0.25
            ratios.add(round(v / 100, 6))
    for m in RE_WORDS.finditer(text):
        v = _word_number_value(m.group())
        if v is not None:
            vals.add(round(v, 6))
    for m in RE_FRACTION_WORD.finditer(text):
        vals.add(round(_FRACTION_WORDS[m.group().lower()], 6))
    return vals, ratios


def figures(text: str) -> list[tuple[str, list[float], bool]]:
    """Return the quantities in an answer.

    Each quantity is a tuple of three things: the figure as written, the values that
    would confirm it, and whether it is a fraction.
    A fraction is matched only against the source's ratios. Otherwise its value (1 for
    "100분의 100") would be found among almost any source's plain numbers.
    """
    text = re.sub(r"\[\d+\]", " ", text)  # citation markers "[2]"
    text = RE_REFERENCE.sub(" ", text)  # article references
    text = RE_DATE.sub(" ", text)  # dates
    out = []
    for m in RE_FRACTION.finditer(text):
        den = korean_amount(m.group(1))
        num = korean_amount(m.group(2))
        if den:
            out.append((m.group(), [round(num / den, 6)], True))
    rest = RE_FRACTION.sub(" ", text)
    for m in RE_KO_AMOUNT.finditer(rest):
        unit = re.match(rf"\s*({_AMOUNT_UNITS_KO})", rest[m.end() :])
        raw = m.group().strip()
        if unit:  # the unit after the amount, as written
            raw = raw + unit.group(1)
        out.append((raw, [round(korean_amount(m.group()), 6)], False))
    rest = RE_KO_AMOUNT.sub(" ", rest)
    for m in RE_DOLLAR.finditer(rest):
        v = _dollar_value(m)
        out.append((m.group().strip(), [round(v, 6)], False))
    rest = RE_DOLLAR.sub(" ", rest)

    # In a range, the lower number takes the unit of the upper one: "3~5일" also means
    # 3 days.
    def spell_out_range(m: re.Match) -> str:
        """Write a range with its unit on both numbers: "3~5일" becomes "3일 ~ 5일"."""
        low, high, unit = m.group(1), m.group(2), m.group(3)
        return f"{low}{unit} ~ {high}{unit}"

    rest = RE_RANGE.sub(spell_out_range, rest)
    # figures in digits first, then figures in words ("forty hours")
    matches = list(RE_FIGURE.finditer(rest)) + list(RE_WORD_FIGURE.finditer(rest))
    for m in matches:
        raw = m.group("num")
        in_words = raw[0].isalpha()
        text_before = rest[: m.start()].rstrip()
        if in_words and text_before[-1:].isdigit():
            # the words "million won" in "1.5 million won": RE_FIGURE reads it already
            continue
        if in_words:
            v = _word_number_value(raw)
        else:
            v = _num(raw)
        if v is None:
            continue
        unit = re.sub(r"\s", "", m.group("unit"))
        scale = m.groupdict().get("scale") or ""
        scale = scale.strip().lower()
        if scale:
            v *= _AMOUNT_MULTIPLIERS[scale]
        elif v == 1 and _unit_kind(unit):
            # "1일 8시간", "1년마다", "per day": a rate, not a period, so not checked
            continue
        # the values that would confirm this figure in a source
        if unit.lower() in ("%", "퍼센트") or unit.lower().startswith("per"):
            cands = [v, v / 100]  # 25% is 25 or 0.25
        else:
            cands = [v]
            for factor in _CONVERT.get(_unit_kind(unit), []):  # 2 weeks is also 14 days
                cands.append(v * factor)
        out.append((m.group().strip(), [round(c, 6) for c in cands], False))
    return out


# A number written alone in a source, with no scale word or unit after it. This is
# usually a table cell ("| 해안단구 생태공원 | ... | 5,657 |"), and the table may not
# say the unit.
RE_BARE_NUMBER = re.compile(
    r"(?<![\d.])(\d[\d,]*(?:\.\d+)?)(?![\d,.]|\s*[천백만억원%]|\s*(?:{}))".format(
        "일|개월|년|시간|주|명|건|회|배|세"
    )
)
# A figure as the answer writes it: a number, one scale word and a unit
# ("100,665백만원").
RE_SCALED_FIGURE = re.compile(
    r"^\$?\s*(\d[\d,]*(?:\.\d+)?)\s*(?:thousand|million|billion|천만|백만|만|억|천)\s*\S*$",
    re.IGNORECASE,
)
# A worked step of arithmetic in the answer, such as "100,665 - 5,657 = 95,008" or
# "12,197 + 7,897 = 20,094".
_N = r"(\d[\d,]*(?:\.\d+)?)\s*(?:천만|백만|만|억|천)?\s*(?:원|명|일|시간|개월|년)?"
RE_ARITH = re.compile(rf"{_N}\s*([+\-−–×x*÷/])\s*{_N}\s*=\s*{_N}")
RE_ABOUT = re.compile(r"(?:약|대략|about|approximately|roughly|around)\s*$", re.IGNORECASE)


def _add(a: float, b: float) -> float:
    return a + b


def _subtract(a: float, b: float) -> float:
    return a - b


def _multiply(a: float, b: float) -> float:
    return a * b


def _divide(a: float, b: float) -> float | None:
    if b:
        return a / b
    return None  # division by zero: no result


# the operator signs an answer may write, and what each one computes
_OPS = {
    "+": _add,
    "-": _subtract,
    "−": _subtract,
    "–": _subtract,
    "×": _multiply,
    "x": _multiply,
    "*": _multiply,
    "÷": _divide,
    "/": _divide,
}
_SCALES = (1, 1e3, 1e4, 1e6, 1e8)


def _worked(answer: str, known: set[float]) -> set[float]:
    """Return the results of the answer's arithmetic steps that can be trusted.

    A step is trusted when both of its inputs are in the sources and its result is
    right. For example, "100,665 - 5,657 = 95,008" gives 95008 when both 100,665 and
    5,657 are in the sources.
    """
    out = set()
    for m in RE_ARITH.finditer(answer):
        # "a op b = c"
        a = _num(m.group(1))
        op = m.group(2)
        b = _num(m.group(3))
        c = _num(m.group(4))
        result = _OPS[op](a, b)
        if result is None:
            continue
        inputs_in_sources = a in known and b in known
        tolerance = max(1e-6, abs(c) * 1e-3)
        if inputs_in_sources and abs(result - c) <= tolerance:
            out.add(round(c, 6))
    return out


def _near_a_scaled_value(cands: list[float], unscaled: set[float]) -> bool:
    """Return True if a candidate is within 1% of a known value times a scale.

    The scales are 1, 천, 만, 백만 and 억. For example, "약 950억 원" is close to a
    worked result of 95,008 (in 백만원).
    """
    for c in cands:
        for u in unscaled:
            for k in _SCALES:
                if abs(c - u * k) <= abs(c) * 0.01:
                    return True
    return False


def unsupported(answer: str, sources: list[str], question: str = "") -> list[str]:
    """Return the figures in `answer` that none of `sources` contains.

    The figures are returned as the answer writes them. A figure that the question
    itself gives ("보증금 1억5천만원으로 계약했는데") may be repeated in the answer.

    Two kinds of figures pass even though the sources do not contain their value:
    - A number that a source writes alone (a table cell with no unit), when the answer
      adds a unit to it ("100,665" written as "100,665백만원").
    - The result of a right arithmetic step whose inputs are in the sources
      ("100,665 - 5,657 = 95,008"), also when the answer rounds it ("약 950억 원").
    """
    vals: set[float] = set()
    ratios: set[float] = set()
    bare: set[float] = set()
    texts = list(sources) + [question]
    for s in texts:
        text = _drop_non_quantities(s)
        v, r = source_values(text)
        vals |= v
        ratios |= r
        for m in RE_BARE_NUMBER.finditer(text):
            digits = m.group(1).replace(",", "")
            if len(digits) >= 3:  # a lone "5" or "12" would let too much pass
                bare.add(round(_num(m.group(1)), 6))
    derived = _worked(answer, vals | bare)
    unscaled = bare | derived
    seen = set()
    out = []
    for raw, cands, fraction in figures(answer):
        # Check 1: the value itself is in a source. A fraction is looked up only
        # among the ratios.
        if fraction:
            allowed = ratios
        else:
            allowed = vals | derived
        ok = any(c in allowed for c in cands)
        # Check 2: a bare number from a source, with a unit added by the answer
        # ("100,665백만원").
        if not ok and not fraction:
            scaled = RE_SCALED_FIGURE.match(raw)
            if scaled:
                ok = round(_num(scaled.group(1)), 6) in unscaled
        # Check 3: a rounded figure ("약 950억 원") close to a known value at some scale.
        if not ok and not fraction:
            lead = re.match(r"\$?\s*(\d[\d,]*(?:\.\d+)?)", raw)
            about = False
            if lead:
                # Is this number written anywhere right after "약", "about" or a
                # similar word?
                for place in re.finditer(re.escape(lead.group(1)), answer):
                    if RE_ABOUT.search(answer[: place.start()]):
                        about = True
                        break
            if about:
                ok = _near_a_scaled_value(cands, unscaled)
        if not ok and raw not in seen:
            seen.add(raw)
            out.append(raw)
    return out
