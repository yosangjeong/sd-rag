# Evaluation scripts

Run from `backend/` (`cd backend && uv run python ../eval/<script>.py`), with `AWS_PROFILE`
set when the script calls Bedrock or AWS. Results go to `data/eval/results/` (layout in its
README); the sets are described in `data/eval/README.md`; the decisions they support are in
`docs/decisions.md`. Model replies are cached under `data/raw/cache/` (not committed), so a
re-run of a cached step costs nothing.

## Building the evaluation sets (then hashed: `data/eval/SHA256SUMS`)

| Script | Does | Command |
|---|---|---|
| `sample_passages.py` | stage 1: chooses the passages questions are written from, per (answer language, file type) cell, from the canonical text, not the index | `sample_passages.py [--set labor\|realestate\|fresh\|supplement]` |
| `generate_qa.py` | stage 2: a question per passage (Qwen3-Next), checked by another family (DeepSeek V3.2) | `generate_qa.py [--set ...] [--limit N]` |
| `finalize_qa.py` | stage 3: pools 8 first-stage systems for more gold spans (judge DeepSeek, confirm gpt-oss-120b), annotates the real questions, splits | `finalize_qa.py [--set ...]` |
| `realestate_real.py` | the real-estate real questions (`realestate_real_dev2`): gold by the same pooling as the labor ones | `realestate_real.py` |
| `fresh_real.py` | the test set's real questions (`mixed_real_test` + `_unanswerable`): FAQ pages no other set used, same pooling, no gold added by hand | `fresh_real.py` |
| `real_references.py` | a reference answer per answerable real question (DeepSeek, from the question and gold passage) -> `data/eval/real_references.json` | `real_references.py` |
| `answer_agreement.py` | do the two answers each generated item carries agree (gpt-oss-120b) -> `data/eval/answer_agreement.json`; items are kept, results reported with and without the disagreeing ones | `answer_agreement.py [--estimate]` |
| `check_items.py` | checks every graded item's reference answer and question (third family, gpt-oss-120b); confirmed faults go to `data/eval/item_flags.json` | `check_items.py [--set answers\|real]` |
| `version_flags.py` | flags items whose gold is an amended article not yet in force on a date (part "date" of `item_flags.json`) | `version_flags.py [--on 2026-11-13]` |
| `describe_sets.py` | rewrites the "Composition" table of `data/eval/README.md` from the set files | `describe_sets.py` |
| `evalset.py` | shared: items, corpus texts, gold spans and `anchor`, scoring (hit@k, recall, MRR over the top `MRR_DEPTH` = 20 for every system, nDCG, doc hit; an item with no gold raises), `reference` (which reference answer a grading uses) | (library) |
| `rehearsal_sets.py` | small stand-ins for the test sets drawn from development sets (`rehearsal_gen` 10, `rehearsal_real` 4, `rehearsal_supp` 2, `rehearsal_unanswerable` 3) | `rehearsal_sets.py [--remove]` |

## Measuring retrieval

| Script | Measures | Command |
|---|---|---|
| `run_retrieval.py` | retrieval systems `<mode>[+rerank][+jur]@<index>` on a set: top 20 per question, latency, tokens, cost; summary by language, file type, kind and field (labor / real estate, from the gold documents) | `run_retrieval.py --set <set>.jsonl --systems <system> ...` |
| `run_retrieval.py` (no systems) | rebuilds a set's summary from its stored rows; with several sets, one combined summary weighted by question, latency percentiles over all rows, only systems run on every set (`retrieval-70docs/<a>+<b>/`) | `run_retrieval.py --set <a>.jsonl [<b>.jsonl]` |
| `run_retrieval.py --rerank-llm <model> --cache-aux` | rerankers compared on the same pools (translation, jurisdiction and statute-term replies cached) | |
| `repool.py` | TREC-style pooling: judges the top 5 (`--depth`) of each system and adds confirmed passages to `also`, then re-scores the stored rows (not `summary.*`: rebuild them with `run_retrieval.py --set`). Default: the 6 development sets with the 4 systems in `REPORTED`. `--final`: the 3 test sets with every system in `FINAL_SYSTEMS`; refuses until each has a result file; candidates keyed by (index, chunk id) | `repool.py [--dry-run] [--sets ...]`, `repool.py --final [--dry-run]` |
| `report_tables.py` | README's retrieval tables printed from the stored summaries (a missing system stops it); `--dev` prints the development-record tables (every row README shows but one, the real-estate real-question row's agent figure, added by hand; it also prints field and answer-agreement slice rows README leaves out) | `report_tables.py [--dev]` |
| `gate.py` | CI: fails when retrieval on a tuning set falls below its committed baseline | `python eval/gate.py <summary.json> data/eval/baseline-labor_gen_dev.json` (and `baseline-realestate_gen_dev.json`) |
| `unseen.py` | retrieval on public documents unrelated to the corpus, uploaded as a user (35 questions); `--suite similar`: 35 look-alike press releases of one ministry (60 questions) | `unseen.py prepare\|ingest\|generate\|measure [--suite similar]` |
| `ann_recall.py` | the HNSW index's top 10 against exact k-NN search | `ann_recall.py` |
| `doc2query.py` | everyday-word questions per chunk appended to BM25 text in an index copy (tried, not adopted: docs/decisions.md) | `doc2query.py generate\|build` |
| `search_smoke.py` | a few questions through every retrieval mode (the local index works) | `search_smoke.py [--index chunks-structure]` |

## Measuring answers

| Script | Measures | Command |
|---|---|---|
| `answers.py` | answer quality of the served pipeline (basic mode): correct (judge v3, also v2 and v4), grounded in what it cites, citing the gold, declining. `--set labor` (100-item sample of `labor_gen_dev2` + `labor_real_dev2_unanswerable`), `realestate` (`realestate_gen_dev2` + its unanswerable), `mixed_real_dev2`, `fresh` (the test set: `mixed_gen_test`, `mixed_real_test`, supplement, `mixed_real_test_unanswerable`; summary columns generated + real / generated / real / supplement apart). Rows are appended as they finish; `--reuse` keeps them and runs only missing questions (without it a version starts over); `--fresh-sets G R S U` runs `fresh` on other files (rehearsal) | `answers.py --version <name> --set <set> [--reuse] [--n N]` |
| `judges.py` | the correctness judge's prompts (v1, v2, v3) and judge v4's passage (`wide_passage`: gold chunks widened to split tables and the next article) | (library) |
| `answer_slices.py` | a stored run's accuracy by question language, file type and field; on the test run also by part and by whether the item's two answers agree (no model calls) -> `<version>/slices.md` | `answer_slices.py <version> [<generated> <real> <supplement>]` |
| `yesno.py` | answers opening with yes/no: without options re-asks the stored v11 / v14 / one-file answers (paid); `--count <version>` only lists a run's yes/no openers in `yesno-<version>.csv` with an empty "flip" column to fill by reading | `yesno.py --count <version>` |
| `human_check.py` | a person grades 25 test-set answers (fixed sample) blind to the judge: `export` writes `human-sheet.csv` (refuses if it exists), `compare` writes `human-agreement.md` | `human_check.py export\|compare --version <version>` |
| `jurisdiction_check.py` | answers citing the other country's law, per answer run | `python3 eval/jurisdiction_check.py data/eval/results/answers/<version> ...` |
| `rejudge.py` | re-grades every stored answer version with judge v2 against the original references (not for v11-final or later) | `rejudge.py` |
| `rejudge_v3.py` | re-grades one stored run with judge v3 (cited sources and the run's date) | `rejudge_v3.py <version> <date>` |
| `injection.py` | uploaded documents with planted instructions, asked in basic and agent mode | `injection.py` |
| `answer_models.py` | answer models compared on the same sources (the 50 single-file questions, judge v2) | `answer_models.py [--budget N] [model ...]` |
| `single_file.py` | the brief's one-file comparison with Claude and ChatGPT (`data/eval/single_file/README.md`) | `single_file.py select\|select-re\|ours\|grade\|ours-now\|grade-full [--wide] [--skip-fix q]` |

## Measuring the deployed service

| Script | Measures | Command |
|---|---|---|
| `upload_bench.py` | upload throughput through the API: posts the corpus files, waits until none is queued, processing or retrying (raises on HTTP errors, stops at `--deadline-min`, default 45, listing `not_finished`); over 100 files it splits them over several `--token` accounts | `upload_bench.py --api <url> [--token T ...] [--limit N] [--out ...]` |
| `latency_bench.py` | answer latency per stage as a user sees it: streams fixed `mixed_real_dev2` questions through `/api/chat/stream` and times each event (searching, ranking, writing, first piece, result) next to the server's total | `latency_bench.py --api <url> --token T [--n 10] [--mode basic\|agent] [--out ...]` |
| `spend.py` | Bedrock spend since a time, from CloudWatch token metrics | `spend.py --since <ISO time>` |

## Component choices

| Script | Chose or checked | Command |
|---|---|---|
| `ocr_bench.py` | the OCR model (Qwen3-VL), on synthetic scans of our own pages | `ocr_bench.py [--engines a,b] [--score-only]` |
| `ocr_corpus.py` | OCR accuracy on every scanned corpus page (cached results, no calls) | `ocr_corpus.py [--cache ...]` |
| `real_scan.py` | OCR on 9 printed pages scanned with a phone | `real_scan.py <scan.pdf>` |
| `textract_bench.py` | Amazon Textract on the same pages, and as a check on Qwen3-VL (`--corpus`, `--agree`) | `textract_bench.py` |
| `embed_bench.py` | the embedding model (Titan v2), within and across languages | `embed_bench.py` |
| `pdf_tables.py`, `pdf_spacing.py` | PDF table and Korean line-wrap parsing, against the HWPX (Korean) or govinfo XML (CFR) edition | `pdf_tables.py`, `pdf_spacing.py` |
| `pdf_page_breaks.py` | Korean words cut by a page break: how many in the corpus, and two joining rules against the HWPX edition (not applied; docs/design.md, limitations) | `pdf_page_breaks.py` |
| `robustness_files.py`, `robustness.py` | awkward inputs (damaged, encrypted, rotated ...) and how parsing copes | `robustness_files.py`, `robustness.py <files>` |

## The final measurement

The test sets were scored once, on the final code, locally (12/3), and the deployed service
was re-measured after the final deploy (12/4). The steps, in the order `rehearse_final.sh`
also follows:

1. `run_retrieval.py` with every system in `repool.FINAL_SYSTEMS` on each of
   `mixed_gen_test`, `mixed_real_test`, `mixed_gen_test_supplement`.
2. `repool.py --final --dry-run`, then `repool.py --final`.
3. `run_retrieval.py --set <set>.jsonl` for each set (summaries after pooling), then
   `run_retrieval.py --set mixed_gen_test.jsonl mixed_real_test.jsonl` (combined; the
   supplement is reported apart).
4. `answers.py --set fresh --version <v>`, `answer_slices.py <v>`, `yesno.py --count <v>`,
   `human_check.py export` / `compare`.
5. `report_tables.py` for the README tables.
6. Deployed (12/4): `upload_bench.py`, `latency_bench.py`.

`rehearse_final.sh` runs steps 1-5 (no human check, no deployed step) on the `rehearsal_sets.py` stand-ins
(no test item read, about $1-2): `cd backend && AWS_PROFILE=<profile> ../eval/rehearse_final.sh`,
then `../eval/rehearse_final.sh --clean` removes the stand-ins and their results and puts back
its own copy of `SHA256SUMS` and `results/repool.json` (which pooling rewrites).
