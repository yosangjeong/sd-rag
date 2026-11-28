# Retrieval evaluation set

Questions paired with gold answers, as (document, character range) in the document's
canonical text (the parsed blocks joined by blank lines; `eval/evalset.py`). Every
indexed chunk records its own range in the same text, so one gold span scores any
chunking strategy: a retrieved chunk is relevant when its range overlaps a gold range.

Naming (2026-11-29): `<field>_<gen|real>_<dev|test>`; field = `labor`, `realestate` (the
statutes added on 11-13) or `mixed` (both); `gen` = generated questions, `real` = questions
people asked (government FAQs); `dev` = tuning, `test` = reported. Old names, kept in the git
history and in older notes: dev, test, real, real_unanswerable, real_dev, dev_re, test_re,
real_re, real_re_unanswerable, real_heldout, fresh_test.

| File | Items | What | Use |
|---|---|---|---|
| `labor_gen_dev.jsonl` | 85 | labor statutes, generated, 20% of each cell | tuning (prompts, weights, thresholds); CI gate |
| `labor_gen_test.jsonl` | 338 | labor statutes, generated, 80% | reported per system; choices are made on dev, but results here were read and analysed, and the answer versions were compared on a fixed sample of it (not untouched) |
| `labor_real_dev.jsonl` | 31 | labor, real questions (easylaw), 11-14 | tuning, the real-question check (+ `labor_real_dev_unanswerable.json`) |
| `labor_real_test.jsonl` | 137 | labor, real questions (easylaw, dol.gov) | reported next to `labor_gen_test`; read and analysed like it |
| `labor_real_unanswerable.jsonl` | 27 | labor real questions the corpus does not answer | the answer should decline |
| `realestate_gen_dev.jsonl` | 21 | real-estate statutes, generated, 20% | tuning; CI gate |
| `realestate_gen_test.jsonl` | 82 | real-estate statutes, generated, 80% | reported, same rules as `labor_gen_test` |
| `realestate_real_test.jsonl` | 83 | real-estate real questions (easylaw, CFPB, HUD/DOJ) | reported |
| `realestate_real_unanswerable.jsonl` | 30 | real-estate real questions the corpus does not answer | the answer should decline |
| `mixed_real_heldout.jsonl` | 33 | real questions collected 11-14 on topics no other set uses, both fields (+ 64 unanswerable in `mixed_real_heldout_unanswerable.json`) | reported; closest to held-out before the fresh set, not clean (see README) |
| `mixed_gen_fresh.jsonl` | 374 | generated 2026-11-28 from all 70 documents, no article shared with any other set | scored **once**, at the final deploy, on the final code (untouched until then; the CI gate never reads it) |
| `unseen.jsonl`, `similar.jsonl` | 35, 60 | uploaded documents outside the corpus (below) | reported |
| `labor_real_candidates.csv`, `realestate_real_candidates.csv` | | the real questions as collected | input of the real sets |
| `labor_real_manual_gold.json`, `realestate_real_manual_gold.json` | | gold added outside the judge | see "The real questions" |
| `baseline-labor_gen_dev.json`, `baseline-realestate_gen_dev.json` | | the CI gate's baselines | `eval/gate.py` |
| `SHA256SUMS` | | hashes of the sets | each set's hash committed before any system is tuned on its dev |

Counts and breakdowns: see "Composition" below (filled by `eval/finalize_qa.py`).

## Item format (one JSON object per line)

```json
{"qid": "g0164", "question": "In Korea, when must a company establish a labor-management council ...",
 "q_lang": "en",
 "gold": [{"doc_id": "kr-worker-participation-dec", "start": 812, "end": 941, "quote": "제2조(설치범위) ..."}],
 "also": [],
 "kind": "fact", "source": "generated:qwen.qwen3-next-80b-a3b",
 "meta": {"style": "question", "answer": "...", "answer_lang": "ko", "file_type": "pdf", "overlap": 0.0}}
```

- `gold`: spans the answer needs. One for most items; two for `multi` items (an act's
  article and the decree / rule article it delegates to), and both must be found.
- `also`: other spans that answer as fully (the same rule repeated in another statute),
  found by pooling; retrieving one counts like retrieving the gold.
- `quote`: the gold text itself. If a parser change moves the text, `evalset.anchor`
  finds the quote again; an item whose quote is gone is reported, not silently scored.
- `kind`: `fact`, `table` (the value is in a table row), `multi`, `labor_real_test`.
- `meta.overlap`: share of the question's word (Korean: character) bigrams found in the
  passage, a measure of how much the question copies the text.

## How the generated items were made

1. **Answer first** (`eval/sample_passages.py`): passages are drawn from the canonical
   text (not from the index, which would favor one chunking), per (answer language,
   file type) cell, round-robin over the cell's documents; front matter, 부칙 and
   repealed sections are skipped. 15% table rows, 12% act + decree pairs (Korean),
   and a third (Korean answers) to 45% (English answers) are asked in the other
   language.
2. **Question** (`eval/generate_qa.py`, `qwen.qwen3-next-80b-a3b`): one question per
   passage in a given language and style (full question 50%, 2-6 word query 20%, a
   described situation 30%), in its own words, without article numbers; the country
   is named only when asking in the other language. The model also quotes the
   shortest evidence, which becomes the gold span (located exactly, ignoring
   whitespace and amendment notes, or at least 90% similar).
3. **Check** (`deepseek.v3.2`, another model family): answerable from the passage(s)?
   unambiguous? for `multi`, needs both? Anything short of "yes" is dropped.
4. **Pooling** (`eval/finalize_qa.py`): the top 5 of each of 8 systems (bm25, dense,
   hybrid, per_language x two chunkings) are judged (`deepseek.v3.2`) against the
   reference answer; candidates giving the same answer become `also`.
5. **Cleaning**: an OCR error the generator copied from a scan into its question
   ("용자" for 융자) is fixed, and logged in `meta.edited`; Korean questions with
   Chinese characters (a generation slip) are dropped; a question with the same answer
   as an earlier one in the same language is dropped.
6. **Split**: 20% of each cell to `labor_gen_dev`, 80% to `labor_gen_test` (seeded).

All prompts are in the scripts named above; all model calls are cached under
`data/raw/cache/eval/llm/` (not committed), so the set is reproducible from the cache.

## The real-estate set

Added after the labor sets were frozen, with the 17 real-estate documents (manifest
tag `realestate`). Built by the same scripts with `--set realestate`, sampling only from those
documents (targets `sample_passages.TARGET_RE`, question ids `r0001`...): 185
passages, 107 pass the check, pooling over the 70-document indexes adds 54 confirmed
`also` spans, 4 duplicates dropped; 82 test, 21 dev. The labor sets are unchanged:
`sample_passages --set labor` reproduces their passages byte for byte with the new
documents present, and their files and hashes did not change.

## The real questions

Question titles (no answers) from public FAQ pages, kept verbatim:

- 법제처 찾기쉬운 생활법령정보, 백문백답 (easylaw.go.kr): 9 topics, 92 questions. Free
  use including commercial; source credited here and in `data/SOURCES.md`.
- U.S. Department of Labor, Wage and Hour Division, FMLA and FLSA FAQs (dol.gov): 72
  questions (FMLA questions longer than 125 characters were left out). Public domain.

The pages were read with a fetching tool that returns page text through a summarizing
model; spot checks against the pages matched character for character (including a
typo of the source, "알르바이트"), but not every title was checked against its page.

Gold spans: the same 8-system pool (top 10 each) is judged with the source's
jurisdiction stated (easylaw: Korean law, dol.gov: US federal law; the other
country's law never counts). The best answering passage is `gold`, others `also`.
Questions nothing in the corpus answers (court cases, guidance, laws not in the
corpus) go to `labor_real_unanswerable.jsonl`. Every real question is in its source's own
language, so the real set has no cross-lingual items; cross-lingual retrieval is
measured on the generated set.

## The real-estate real questions

Built after the real-estate statutes, the same way as the labor real set, by
`eval/realestate_real.py` (the labor files are not touched; their hashes are unchanged):

- 법제처 찾기쉬운 생활법령정보, 백문백답, 부동산/임대차 (easylaw.go.kr): the topics the
  corpus covers, 주택임대차, 상가임대차, 공인중개사 1·2, 부동산 매매: 68 questions.
- CFPB RESPA FAQs (14) and Mortgage Servicing FAQs (2021; escrow and bankruptcy
  statements, read from the PDF) and the HUD / DOJ joint statement on reasonable
  modifications under the Fair Housing Act (2008, read from the PDF): 45 questions, those
  over 125 characters left out as for dol.gov. HUD's own FAQ pages refused automated
  access, hence the joint statement (also a federal work).
- The easylaw titles came through the same summarizing fetch tool as before; the
  English ones were extracted from the source PDFs directly.

Gold: the same pool and judge, the prompts saying "real-estate law" for "labor law".
83 answered (43 Korean, 40 English), 30 unanswerable (25 Korean, 5 English): many
easylaw questions are about the Civil Act (repairs, subletting, prescription,
co-ownership), registration, taxes or the Housing Act, none in the corpus. Three the
judge missed were annotated outside the judge, by Claude Code searching the statutes
(`realestate_real_manual_gold.json`): RESPA section 8(a)
and 8(b) are 12 U.S.C. 2607(a) and (b), and moving out before the deposit is returned
is answered by the 임차권등기명령 article.

## Faulty items and the answer judge

"Manual" checks in this folder (extra gold spans, item flags, the reference grading of
the judge) were done by Claude Code (the AI coding assistant this project was built with; Claude is used nowhere in the pipeline), reading the statutes directly; they are a second,
better-informed model's reading, not a human one.

Answer grading compares an answer with the item's reference answer (written by the
question model). Every item used for answer grading was checked (`eval/check_items.py`,
gpt-oss; its flags were then checked against the statutes by Claude Code); the 8
found faulty, with reasons, are in `item_flags.json`. A random sample graded the same
way found 2 of them, so about 5-10% of
references may be faulty; retrieval scores are unaffected (the gold spans are right).
The correctness judge's prompts and its agreement with the reference grading:
`eval/judges.py`, `results/answers/judge-agreement.md`.

## Known limits

- **Pooling**: an answer that no system retrieved stays unknown, so absolute recall
  is an upper bound; comparisons between the pooled systems are fair, a new system
  that finds unpooled answers is underrated.
- **Model-written and model-judged**: generation, check and pooling are models (two
  families); the real set is the check on it: if systems rank the same on both, the
  generated set reflects real questions.
- **English tables**: the only English table is in one Federal Register notice; CFR
  tables have no ruling lines and are parsed as text.
- **English scan**: one labor document (a short notice), so few labor items; the
  real-estate set adds 24 CFR 100 as a scan.
- **Real-estate questions were written with the labor-law generation prompt** (it
  says "labor law" and "a worker, employer or HR person"): the set was built before
  the prompts were made domain-neutral. Checked: 3 of 82 test questions use
  employment words, one of them rightly (RESPA referral fees paid to employees); the
  set is kept as built.

## Composition

| | labor_gen_test | labor_gen_dev | labor_real_test | labor_real_unanswerable | realestate_gen_test | realestate_gen_dev | realestate_real_test | realestate_real_unanswerable |
|---|---|---|---|---|---|---|---|---|
| items | 338 | 85 | 137 | 27 | 82 | 21 | 83 | 30 |
| question -> answer: en -> en | 68 | 16 | 60 | 0 | 18 | 5 | 40 | 0 |
| question -> answer: en -> ko | 66 | 21 | 0 | 0 | 15 | 7 | 0 | 0 |
| question -> answer: ko -> en | 49 | 13 | 0 | 0 | 8 | 2 | 0 | 0 |
| question -> answer: ko -> ko | 155 | 35 | 77 | 0 | 41 | 7 | 43 | 0 |
| answer file type: docx | 57 | 15 | 22 | 0 | 13 | 3 | 17 | 0 |
| answer file type: docx+hwpx | 3 | 1 | 0 | 0 | 1 | 0 | 0 | 0 |
| answer file type: docx+pdf | 4 | 1 | 0 | 0 | 0 | 1 | 0 | 0 |
| answer file type: hwpx | 58 | 14 | 17 | 0 | 17 | 5 | 19 | 0 |
| answer file type: hwpx+pdf | 2 | 1 | 0 | 0 | 2 | 0 | 0 | 0 |
| answer file type: pdf | 160 | 39 | 98 | 0 | 32 | 7 | 36 | 0 |
| answer file type: scan | 54 | 14 | 0 | 0 | 17 | 5 | 11 | 0 |
| kind: fact | 293 | 75 | 0 | 0 | 69 | 18 | 0 | 0 |
| kind: multi | 9 | 3 | 0 | 0 | 3 | 1 | 0 | 0 |
| kind: real | 0 | 0 | 137 | 0 | 0 | 0 | 83 | 0 |
| kind: table | 36 | 7 | 0 | 0 | 10 | 2 | 0 | 0 |
| style: keywords | 66 | 22 | 0 | 0 | 17 | 6 | 0 | 0 |
| style: question | 183 | 44 | 0 | 0 | 50 | 8 | 0 | 0 |
| style: real | 0 | 0 | 137 | 0 | 0 | 0 | 83 | 0 |
| style: situation | 89 | 19 | 0 | 0 | 15 | 7 | 0 | 0 |
| with also-spans | 116 | 30 | 68 | 0 | 40 | 9 | 48 | 0 |
| gold annotated outside the judge | 0 | 0 | 4 | 0 | 0 | 0 | 3 | 0 |

A real question's language is its source's: easylaw questions are Korean, dol.gov questions English, so the real set has no cross-lingual items.
