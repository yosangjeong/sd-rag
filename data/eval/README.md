# Retrieval evaluation sets

Questions paired with gold answers, as (document, character range) in the document's
canonical text (the parsed blocks joined by blank lines; `eval/evalset.py`). Every
indexed chunk records its own range in the same text, so one gold span scores any
chunking strategy: a retrieved chunk is relevant when its range overlaps a gold range.

## Names and roles

Since 2026-11-29 a set's name says its role: `<field>_<gen|real>_<dev|dev2|test>`. Field =
`labor`, `realestate` (the statutes added on 11-13) or `mixed` (both); `gen` = generated
questions, `real` = questions people asked (government FAQs).

| Role | Sets | Use |
|---|---|---|
| tuning (`_dev`) | `labor_gen_dev`, `realestate_gen_dev`, `labor_real_dev` | every prompt, weight and threshold was chosen on these; the CI gate runs the two `gen` ones |
| development record (`_dev2`) | `labor_gen_dev2`, `labor_real_dev2`, `realestate_gen_dev2`, `realestate_real_dev2`, `mixed_real_dev2` | the test sets until 2026-11-29: kept out of the choices, but their results were read and analysed after each measurement, so they are no longer untouched. Their numbers stay in the README as the development record; they are not measured again |
| test (`_test`) | `mixed_gen_test`, `mixed_real_test` (+ `_unanswerable`), `mixed_gen_test_supplement` | built after the last retrieval change and untouched until their single scoring, on the final code, on 12/3; the README's headline retrieval and answer tables are from them (the unseen, look-alike, one-file and deployment numbers keep their own sets) |
| other | `unseen`, `similar` | uploaded documents outside the corpus; reported with their own numbers |

Old names (git history, older notes): dev, test, real, real_unanswerable, real_dev, dev_re,
test_re, real_re, real_re_unanswerable, real_heldout, fresh_test (docs/decisions.md, "Set
names follow their role").

## Files

| File | Items | Role | What, how built |
|---|---|---|---|
| `labor_gen_dev.jsonl` | 85 | tuning, CI gate | labor statutes, generated, 20% of each cell |
| `realestate_gen_dev.jsonl` | 21 | tuning, CI gate | real-estate statutes, generated, 20% |
| `labor_real_dev.jsonl` | 31 | tuning | labor real questions (easylaw), 11-14; + 2 unanswerable in `labor_real_dev_unanswerable.json` |
| `labor_gen_dev2.jsonl` | 338 | development record | labor statutes, generated, 80%; the answer versions were compared on a fixed 100-item sample of it |
| `labor_real_dev2.jsonl` | 137 | development record | labor real questions (easylaw, dol.gov) |
| `labor_real_dev2_unanswerable.jsonl` | 27 | development record | labor real questions the corpus does not answer (the answer should decline) |
| `realestate_gen_dev2.jsonl` | 82 | development record | real-estate statutes, generated, 80% |
| `realestate_real_dev2.jsonl` | 83 | development record | real-estate real questions (easylaw, CFPB, HUD/DOJ) |
| `realestate_real_dev2_unanswerable.jsonl` | 30 | development record | real-estate real questions the corpus does not answer |
| `mixed_real_dev2.jsonl` | 33 | development record | real questions collected 11-14 on topics no other set uses, both fields; + 64 unanswerable in `mixed_real_dev2_unanswerable.json` |
| `mixed_gen_test.jsonl` | 396 | **test** | generated 2026-11-28, rebuilt 11-29, from all 70 documents, no article shared with any other set, each field in its own wording |
| `mixed_real_test.jsonl` | 79 | **test** | real questions from FAQ pages no other set used (2026-11-29), both fields; candidates in `mixed_real_test_candidates.csv` |
| `mixed_real_test_unanswerable.jsonl` | 21 | **test** | its questions the corpus does not answer |
| `mixed_gen_test_supplement.jsonl` | 19 | **test**, reported apart | scanned table rows and US statute + regulation pairs, which `mixed_gen_test` lacks; only passages are excluded, so tuning items saw other parts of the same tables and US Code sections |
| `unseen.jsonl`, `similar.jsonl` | 35, 60 | other | uploaded documents outside the corpus (below) |
| `single_file/` | 20 | other | one uploaded file asked about, against Claude and ChatGPT (`single_file/README.md`) |
| `labor_real_candidates.csv`, `realestate_real_candidates.csv` | | input | the real questions as collected |
| `labor_real_manual_gold.json`, `realestate_real_manual_gold.json` | | input | gold added outside the judge ("The real questions") |
| `real_references.json` | 363 | grading | a reference answer per answerable real question (below) |
| `reference_fixes.json` | 71 | grading | reference answers corrected against the statutes |
| `item_flags.json`, `answer_agreement.json` | | grading | faulty items, and whether each generated item's two answers agree (below) |
| `answer_models.json` | | result | answer models compared (`eval/answer_models.py`) |
| `unseen_docs.json`, `similar_docs.json` | 8, 35 | input | source URL and license of each uploaded document |
| `baseline-labor_gen_dev.json`, `baseline-realestate_gen_dev.json` | | CI | the gate's baselines (`eval/gate.py`) |
| `SHA256SUMS` | | hashes | see "Hashes" |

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
  article and the decree / rule article it delegates to, or a US Code section and its
  regulation), and both must be found.
- `also`: other spans that answer as fully (the same rule repeated in another statute),
  found by pooling; retrieving one counts like retrieving the gold.
- `quote`: the gold text itself. If a parser change moves the text, `evalset.anchor`
  finds the quote again; an item whose quote is gone is reported, not silently scored.
- `kind`: `fact`, `table` (the value is in a table row), `multi`, `real` (the real-question sets).
- `meta.overlap`: share of the question's word (Korean: character) bigrams found in the
  passage, a measure of how much the question copies the text.

## The generated sets

### How the items are made

1. **Answer first** (`eval/sample_passages.py`): passages are drawn from the canonical
   text (not from the index, which would favor one chunking), per (answer language,
   file type) cell, round-robin over the cell's documents; front matter, 부칙 and
   repealed sections are skipped. 15% table rows, 12% act + decree pairs (Korean),
   and some questions are asked in the other language: a third of those with a
   Korean answer, 45% of those with an English one.
2. **Question** (`eval/generate_qa.py`, `qwen.qwen3-next-80b-a3b`): one question per
   passage in a given language and style (full question 50%, 2-6 word query 20%, a
   described situation 30%), in its own words, without article numbers; the country
   is named only when asking in the other language. The model also quotes the
   shortest evidence, which becomes the gold span (located exactly, ignoring
   whitespace and amendment notes, or at least 90% similar).
3. **Check** (`deepseek.v3.2`, another model family): answerable from the passage(s)?
   unambiguous? for `multi`, needs both? Anything short of "yes" is dropped.
4. **Pooling** (`eval/finalize_qa.py`): first pooling round (see "Gold spans by pooling").
5. **Cleaning**: an OCR error the generator copied from a scan into its question
   ("용자" for 융자) is fixed, and logged in `meta.edited`; Korean questions with
   Chinese characters (a generation slip) are dropped; a question with the same answer
   as an earlier one in the same language is dropped.
6. **Split** (labor and real estate): 20% of each cell to `_gen_dev`, 80% to `_gen_dev2` (seeded).

All prompts are in the scripts named above; all model calls are cached under
`data/raw/cache/eval/llm/` (not committed), so the sets are reproducible from the cache.

### labor_gen_dev / labor_gen_dev2

The first sets, from the 53 labor documents (`--set labor`, question ids `g...`).

### realestate_gen_dev / realestate_gen_dev2

Added after the labor sets were frozen, with the 17 real-estate documents (manifest tag
`realestate`). Built by the same scripts with `--set realestate`, sampling only from those
documents (targets `sample_passages.TARGET_REALESTATE`, question ids `r0001`...): 185 passages, 107
pass the check, pooling over the 70-document indexes adds 54 confirmed `also` spans, 4
duplicates dropped; 82 to `realestate_gen_dev2`, 21 to `realestate_gen_dev`. The labor sets are
unchanged: `sample_passages --set labor` reproduces their passages byte for byte with the new
documents present, and their files and hashes did not change.

These two sets were made with prompts still written for labor law ("labor law", "a
worker, employer or HR person"), because real estate was added later. The generator
skipped 31 of 185 passages as not labor, so the sets lean to passages that read like
employment or are easy, and 3 of the 82 `realestate_gen_dev2` questions use employment
words (one rightly: RESPA referral fees paid to employees). They were kept as built,
since they were already used for tuning and reporting. The test set uses each field's
own wording.

### mixed_gen_test (the test set, 2026-11-28, rebuilt 2026-11-29)

The former test sets were kept out of the choices but read and analysed after each
measurement, so this one was made after the last retrieval change, by the same three
stages (`sample_passages.py --set fresh`, `generate_qa.py --set fresh`,
`finalize_qa.py --set fresh`; seed 20261128), with these differences:

- passages come from all 70 documents, and **none from an article, annex or section
  holding a gold or also span of any other set** (780 left out);
- each passage is asked, pooled and confirmed in **its own field's words** (real estate:
  "real-estate law", a tenant, landlord, buyer or broker asking; labor: the original text,
  unchanged), and act-to-rule pairs follow any ministry's rule (국토교통부령 too);
- an item whose pooled also-span lands on a tuning item's answer (labor_gen_dev,
  realestate_gen_dev, labor_real_dev) is dropped (none when the set was built); all the
  rest is test. The final pooling of 12/3 then added 133 spans on 73 items, 4 of them on a
  tuning item's answer (README, "Retrieval").

640 passages -> 406 passed generation and the check -> 396 after cleaning.

| | items |
|---|---|
| field | labor 275, real estate 121 (31%; 32% of the passages); all 17 real-estate documents |
| question -> answer language | ko->ko 140, en->ko 94, en->en 90, ko->en 72 |
| answer file type | PDF 194 (ko 61, en 133), scan 74 (ko 45, en 29), HWPX 58, DOCX 51, two formats 19 |
| kind | fact 340, table 37, multi 19 |
| style | question 218, situation 92, keywords 86 |
| documents | 67 of 70 |

Rebuilt on 2026-11-29, before anything was scored on it: the first build (11-28) used the
generation and pooling prompts written for labor only, and the generator skipped 38% of
the real-estate passages (54 of them as "not labor law") against 19% of labor's; now 23%
against 20%. English PDF is drawn deeper than the other cells (target 180): most English
passages left after the exclusion are boilerplate the generator skips. No scanned table is
in it: all 15 scanned tables are in annexes that a tuning item already answers from, hence
the supplement. Rules for scoring it: `docs/decisions.md`, "A fresh test set".

### mixed_gen_test_supplement (scanned tables and US pairs, 2026-11-29)

`mixed_gen_test` has no scanned-table item and only Korean two-passage items. This
supplement, by the same three stages (`--set supplement`, seed 20261129), all test, adds:

- **table**: every two-row window of a scanned table that overlaps no gold or also span of
  any set (`mixed_gen_test` included);
- **multi**: a US Code passage starting at the subsection a CFR passage cites, with that CFR
  passage (asked as "a US statute and the regulation that interprets or implements it");
  at most 3 per (CFR part, Code section); the item's cell is the regulation's.

Excluding whole articles, as for `mixed_gen_test`, left nothing, so only passages that
overlap another set's answer are left out. Tuning items did see other rows of the same
scanned tables and other parts of the same Code sections, so the supplement is reported
apart and never in the combined number.

34 passages (15 table windows, 19 pairs) -> 19 passed generation and the check -> 19 kept.

| | items |
|---|---|
| kind / file type | table 14 (Korean scan: equal-employment decree 9, commercial-lease decree 5), multi 5 (US PDF: 29 CFR 516, 541, 778 with 29 U.S.C. ch. 8) |
| question -> answer language | ko->ko 8, en->ko 6, en->en 3, ko->en 2 |
| field | labor 14, real estate 5 |

Too small to report on its own beyond the two slices it fills; `answers.py --set fresh`
includes it as its own column.

## The real questions

Question titles (no answers) from public FAQ pages, kept verbatim. Every real question is
in its source's language (easylaw Korean, US agencies English), so the real sets have no
cross-lingual items; cross-lingual retrieval is measured on the generated sets. Questions
nothing in the corpus answers (court cases, guidance, laws not in the corpus) go to the
`_unanswerable` file. Sources and licenses: `data/SOURCES.md`.

### labor_real_dev2

- 법제처 찾기쉬운 생활법령정보, 백문백답 (easylaw.go.kr): 9 topics, 92 questions. Free
  use including commercial; source credited here and in `data/SOURCES.md`.
- U.S. Department of Labor, Wage and Hour Division, FMLA and FLSA FAQs (dol.gov): 72
  questions (FMLA questions longer than 125 characters were left out). Public domain.

The pages were read with a fetching tool that returns page text through a summarizing
model; spot checks against the pages matched character for character (including a
typo of the source, "알르바이트"), but not every title was checked against its page.

Gold spans (`eval/finalize_qa.py`): the 8-system pool (top 10 each) is judged with the
source's jurisdiction stated (easylaw: Korean law, dol.gov: US federal law; the other
country's law never counts). The best answering passage is `gold`, others `also`. 137
answered, 27 unanswerable; 4 items have gold annotated outside the judge
(`labor_real_manual_gold.json`).

### realestate_real_dev2

Built after the real-estate statutes, the same way, by `eval/realestate_real.py` (the labor
files are not touched; their hashes are unchanged):

- 법제처 찾기쉬운 생활법령정보, 백문백답, 부동산/임대차 (easylaw.go.kr): the topics the
  corpus covers, 주택임대차, 상가임대차, 공인중개사 1·2, 부동산 매매: 68 questions.
- CFPB RESPA FAQs (14) and Mortgage Servicing FAQs (2021; escrow and bankruptcy
  statements, read from the PDF) and the HUD / DOJ joint statement on reasonable
  modifications under the Fair Housing Act (2008, read from the PDF): 45 questions, those
  over 125 characters left out as for dol.gov. HUD's own FAQ pages refused automated
  access, hence the joint statement (also a federal work).
- The easylaw titles came through the same summarizing fetch tool; the English ones were
  extracted from the source PDFs directly.

Gold: the same pool and judge, the prompts saying "real-estate law" for "labor law".
83 answered (43 Korean, 40 English), 30 unanswerable (25 Korean, 5 English): many
easylaw questions are about the Civil Act (repairs, subletting, prescription,
co-ownership), registration, taxes or the Housing Act, none in the corpus. Three the
judge missed were annotated outside the judge, by Claude Code searching the statutes
(`realestate_real_manual_gold.json`): RESPA section 8(a) and 8(b) are 12 U.S.C. 2607(a)
and (b), and moving out before the deposit is returned is answered by the 임차권등기명령
article.

### labor_real_dev (real questions for tuning)

31 answerable questions (and 2 the corpus does not answer, `labor_real_dev_unanswerable.json`)
from six easylaw 백문백답 topics no other set uses (근로시간 단축제도, 시간선택제 근로자,
여성근로자, 유연근무제, 고객응대근로자, 건설일용근로자), collected 2026-11-14. Gold spans
were chosen by Claude Code reading the candidate articles (BM25 candidates and the
statutes named in law), each quote checked to occur verbatim in the article; no LLM
judge. The set exists because the generated tuning sets react to retrieval changes unlike
real questions (a heavier dense weight helped `labor_gen_dev` and hurt both real sets), so
tuning decisions need a real-question tuning set.

### mixed_real_dev2 (the 11-14 real questions)

33 answerable questions and 64 the corpus does not answer (`mixed_real_dev2_unanswerable.json`),
collected 2026-11-14 after that day's retrieval changes: easylaw topics no other set uses
(부동산 경매, 이사, 전세사기 피해자 지원, 배달앱종사자, 가사근로자, 고령자 고용, 요양보호사,
and labor and lease questions of business and welfare topics; qids `elh-`) and the HUD/DOJ
Joint Statement on reasonable accommodations, 2004 (`enh-`, public domain). Gold chosen by
Claude Code reading the statutes, quotes checked verbatim; pooled once
(`repool.py --sets mixed_real_dev2`, 9 spans). Before the test sets it was the
closest to held-out, but it is not clean. It was used twice (the second time for
doc2query), and 11 of its 33 items share a gold passage with another set: 1 with the
tuning set `labor_real_dev`, 10 with former test sets (docs/decisions.md; corrected
2026-11-29 from "9 of 33, all tuning items"). `eval/latency_bench.py` takes its fixed latency questions from it.

### mixed_real_test (the test set's real questions, 2026-11-29)

Question titles copied verbatim from public FAQ pages that no other set had used
(`eval/fresh_real.py`; sources and URLs per row in `mixed_real_test_candidates.csv`;
`data/scripts/fetch.py --sources` writes them into `data/SOURCES.md`): easylaw.go.kr 생활법령
Q&A topics not used before (근로청소년, 성희롱 피해자, 장애인 고용, 민간임대주택사업자, 귀농인
and others; the site was redesigned, so the URLs are the new topic pages), the US Department
of Labor (WHD minimum wage, nursing breaks, furloughs, complaints, FMLA revisions, OSHA),
Ask CFPB mortgage-servicing questions, and two HUD/DOJ joint statements (accessible design
and construction 2013, land use and group homes 2016). 102 collected; none repeats an
existing question. Gold by the same pooling and judge as `labor_real_dev2` and
`realestate_real_dev2`, each question judged in its field's words; no gold added by hand; 2
dropped because their answer is a tuning item's.

| | answerable | unanswerable |
|---|---|---|
| labor | 42 (Korean 11, English 31) | 11 |
| real estate | 37 (Korean 3, English 34) | 10 |
| total | 79 (Korean 14, English 65) | 21 |

Korean is the small part: few easylaw topics touching the corpus were left unused. Some
agency answers may since have been revised (a HUD statement was partly rescinded); the
questions stand as real users' questions, and the gold is the statute text.

## Uploaded documents

### unseen.jsonl (documents the system never saw)

35 questions over 8 public documents unrelated to the corpus, uploaded through the upload
path as the user `unseen-eval` (`eval/unseen.py`). The documents are not committed;
`unseen_docs.json` lists each one's source URL and license (korea.kr press releases:
KOGL type 1, attribution to 대한민국 정책브리핑 www.korea.kr; NIST CSF 2.0 and IRS
Publication 15: US government works). `kr-marine-park-scan` is the korea.kr PDF rendered
to images with a slight skew and noise (a simulated scan, no text layer). Gold spans are
offsets in the uploaded documents' parsed text (doc ids `u-<id>`).

### similar.jsonl (many look-alike uploads)

60 questions over 33 of the 35 latest press releases of 고용노동부 on korea.kr (KOGL type 1,
attribution to 대한민국 정책브리핑 www.korea.kr), uploaded as the user `similar-eval`
(`eval/unseen.py --suite similar`); `similar_docs.json` lists each release's URL. Same
generator, check and gold format as unseen.jsonl, up to 2 questions per document (27 with
2, 6 with 1).

## Gold spans by pooling (two rounds)

An answer passage other than the written gold counts only if it is in `also`, and `also`
is filled by pooling, as in TREC: the top results of several systems are judged
(DeepSeek V3.2: does this candidate give the same answer?) and each yes is confirmed by a
third family (gpt-oss-120b). The same prompts and models are used in both rounds.

1. **When a set is built** (`eval/finalize_qa.py` `POOL_RETRIEVERS`, also
   `realestate_real.py`, `fresh_real.py`): 8 first-stage systems (bm25, dense, hybrid,
   per_language x two chunkings), top 5 for generated items, top 10 for real ones (25
   when nothing in the top 10 answers).
2. **After the systems are run** (`eval/repool.py`): systems built later (rerank,
   translation union, the wide pool, the agent) return passages none of the 8 ranked.
   - Development sets, 2026-11-14: the top 5 of the four reported systems (served now and
     before, hybrid, agent) on the six sets labor_gen_dev, realestate_gen_dev,
     labor_gen_dev2, labor_real_dev2, realestate_gen_dev2 and realestate_real_dev2: 210
     confirmed spans added to 163 items; `mixed_real_dev2` separately, 9 spans
     (`results/repool.json`, under the old set names).
   - Test sets, 12/3: `repool.py --final` pools `mixed_gen_test`, `mixed_real_test` and the
     supplement with every system in `FINAL_SYSTEMS` (bm25 / dense / hybrid x per-article /
     fixed chunks, hybrid+rerank, bilingual_union+rerank x both chunkings, the served
     `wide+rerank+jur`, the served agent mode `agent+pool+rerank+jur`), top 5 each; it
     refuses until every system has a result file, and keys candidates by (index, chunk
     id), since chunk ids are numbered per index. It added 133 / 14 / 8 spans (on 73 / 12 / 3
     items), 4 / 0 / 1 of them on a tuning item's answer (`results/repool.json`).

Each span added by `repool.py` is listed in the item's `meta.also_repooled`; the sets before
pooling are in git history. An answer no pooled system retrieved stays unknown, so absolute
recall is an upper bound; a new system that finds unpooled answers is underrated.

## Reference answers, faulty items and the answer judge

"Manual" checks in this folder (extra gold spans, item flags, the reference grading of
the judge) were done by Claude Code (the AI coding assistant this project was built with;
Claude is used nowhere in the pipeline), reading the statutes directly; they are a second,
better-informed model's reading, not a human one. So was the re-read of judge v4's 127
non-correct test-set grades against the statutes (not blind; 83 raised, none lowered,
`results/answers/v22-test-final/regrade-v4.md`). The human check of the test-set answers
(25 items, `eval/human_check.py`) was done by the author on 12/4, after scoring and blind to
the judge: the same grade on 23 of 25 (`results/answers/v22-test-final/human-agreement.md`).

Answer grading compares an answer with the item's reference answer. Generated items: the
checking model's (DeepSeek, `meta.check_answer`, written from the question and the gold
passage alone); the question model's own answer is only a fallback, and no item needs it.
Real questions keep their FAQ titles only, so `real_references.json` holds one per answerable
real question (363), written by the same checking model the same way
(`eval/real_references.py`). The reference a grading run uses is chosen in one place,
`evalset.reference`: a correction in `reference_fixes.json` (71), else the checker's answer,
else the question model's, else the real question's.

Every dev item used for answer grading by 11-13 (198) was checked (`eval/check_items.py`, gpt-oss; its
flags then checked against the statutes by Claude Code; the real questions' 363 references,
the test set's included, were checked too, `--set real`, `results/item-check-real.jsonl`): the
8 found faulty (6 references, 2
questions), with reasons, are in `item_flags.json`, together with 7 items whose answer depends
on the date (`eval/version_flags.py`). A random sample graded the same way found 2 of them, so
about 5-10% of references may be faulty; retrieval scores are unaffected (the gold spans are
right).

Each generated item carries two answers written independently from the same passage:
the question model's (`meta.answer`) and the checking model's (`meta.check_answer`, the
reference). Where they differ the question may read two ways. `eval/answer_agreement.py`
has a third family (gpt-oss) compare them for every generated item; the verdicts are in
`answer_agreement.json` (same: labor_gen_dev 73 of 85, labor_gen_dev2 309 of 338,
realestate_gen_dev 20 of 21, realestate_gen_dev2 78 of 82, mixed_gen_test 347 of 396, the
supplement 18 of 19). No item is removed: retrieval and answer results are reported in full
and without the items whose answers disagree (the `answers=agree` / `answers=disagree` cells
of the retrieval summaries, and a correctness row in the answer summaries). The correctness
judge's prompts and its agreement with the reference grading: `eval/judges.py`,
`results/answers/judge-agreement.md`.

## Hashes

`SHA256SUMS` holds the hash of every set file (all 16 `.jsonl` sets and the two `.json`
unanswerable lists) and of `answer_agreement.json`, `real_references.json` and
`reference_fixes.json`. The hashes were committed when each set was built, before anything
was tuned or scored on it; a script that changes a set rewrites
its line (the build scripts, and `repool.py` when pooling adds spans), so every change shows
in git. `eval/rehearse_final.sh` keeps its own copy and puts it back with `--clean`.

## The final measurement (12/3, locally; 12/4 on the deployment)

On the final code, once (`eval/README.md`, "The final measurement"; rehearsed on stand-in
sets from the development sets by `eval/rehearse_final.sh`):

1. every system in `repool.FINAL_SYSTEMS` on `mixed_gen_test`, `mixed_real_test` and
   `mixed_gen_test_supplement`, each on its own (`eval/run_retrieval.py`);
2. the second pooling round, `eval/repool.py --final` (dry run first);
3. the summaries rebuilt after pooling, and one combined summary of `mixed_gen_test` +
   `mixed_real_test` (the supplement apart);
4. answers on all three parts and `mixed_real_test_unanswerable` (`eval/answers.py --set
   fresh`), their slices, the yes/no openers, and the human check of 25 answers (12/4);
5. README tables from the summaries (`eval/report_tables.py`).

The CI gate keeps reading the two `_gen_dev` sets only; it never reads a test set.

## Known limits

- **Pooling**: absolute recall is an upper bound (above); comparisons between the pooled
  systems are fair.
- **Model-written and model-judged**: generation, check and pooling are models (two
  families); the real sets are the check on it: if systems rank the same on both, the
  generated sets reflect real questions.
- **English tables**: the only English table is in one Federal Register notice; CFR
  tables have no ruling lines and are parsed as text.
- **English scan**: one labor document (a short notice), so few labor items; the
  real-estate documents add 24 CFR 100 as a scan.
- **Scanned tables in the test set**: only in the supplement (19 items; tuning items saw other parts of the same tables and US Code sections).

The composition of the generated dev sets and the former test sets follows; it is written by `eval/describe_sets.py`,
which replaces everything from the "Composition" heading to the end of this file, so that
section stays last (the test sets' composition is in their own sections above).

## Composition

| | labor_gen_dev2 | labor_gen_dev | labor_real_dev2 | labor_real_dev2_unanswerable | realestate_gen_dev2 | realestate_gen_dev | realestate_real_dev2 | realestate_real_dev2_unanswerable |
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
