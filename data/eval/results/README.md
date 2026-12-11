# Evaluation results

Set names follow their role (2026-11-29, `data/eval/README.md`): `_dev` tuning, `_dev2`
development record (the former test sets: their results were read), `_test` the test sets,
scored once on the final code (12/3). Files written before the rename keep old names inside
(e.g. the keys of `repool.json`).

## Retrieval

| Folder | What | Written by |
|---|---|---|
| `retrieval-53docs/{labor_gen_dev,labor_gen_dev2,labor_real_dev2}/` | the retrieval systems compared on the first corpus (53 labor documents); every choice was made on `labor_gen_dev` | `eval/run_retrieval.py` |
| `retrieval-70docs/{labor_gen_dev,realestate_gen_dev}/` | the tuning sets after the 17 real-estate documents were added (70 documents), including the served system with the jurisdiction filter (`+jur`); the CI gate's sets | `eval/run_retrieval.py` (default output) |
| `retrieval-70docs/{labor_gen_dev2,labor_real_dev2,realestate_gen_dev2,realestate_real_dev2}/` | the former test sets on 70 documents: development record | `eval/run_retrieval.py` |
| `retrieval-70docs/labor_real_dev/` | real questions for tuning decisions (31) | `eval/run_retrieval.py` |
| `retrieval-70docs/mixed_real_dev2/` | the real questions collected on 11-14 (33 answerable; used twice, not clean: see the main README) | `eval/run_retrieval.py` |
| `retrieval-70docs/{mixed_gen_test,mixed_real_test,mixed_gen_test_supplement}/`, `retrieval-70docs/mixed_gen_test+mixed_real_test/` | the test sets and their combined summary (generated + real, supplement apart), written on 12/3; `pool_misses.md` there lists the items whose gold never entered the reranker's pool (computed from the stored rows) | `eval/run_retrieval.py`, then `eval/repool.py --final` |
| `unseen/`, `similar/` | documents unrelated to the corpus uploaded as a user (35 questions), and 35 look-alike press releases of one ministry (60 questions) | `eval/unseen.py` (`--suite similar`) |
| `repool.json` | candidates judged and spans added per set by the pooling of 2026-11-14 (keys are the old set names: `dev` = labor_gen_dev, `dev_re` = realestate_gen_dev, `test` = labor_gen_dev2, `real` = labor_real_dev2, `test_re` = realestate_gen_dev2, `real_re` = realestate_real_dev2, `real_heldout` = mixed_real_dev2); `repool.py --final` adds the test sets | `eval/repool.py` |
| `ann-recall.md` | the HNSW index's top 10 against exact search | `eval/ann_recall.py` |

In each retrieval folder, `<system>.jsonl` holds one line per question (top 20 chunks,
scores, latency, tokens, cost) and `summary.md` / `summary.json` the scores of every
system run on that set, broken down by question -> answer language, file type, question
kind, field (labor / real estate) and whether the item's two answers agree.
System names: `<mode>[+rerank][+jur]@<index>[~<llm>]` (`eval/run_retrieval.py`).
README's tables are printed from the summaries by `eval/report_tables.py`.

## Answers

| Path | What | Written by |
|---|---|---|
| `answers/<version>/` | answer quality per prompt or pipeline version: the rows (`labor_gen_dev2_sample.jsonl`, `labor_real_dev2_unanswerable.jsonl`, and `realestate_*`, `mixed_real_dev2*` for the versions run on those) and `summary-<set>.md`; `slices.md` where sliced | `eval/answers.py --version ...`, `eval/answer_slices.py` |
| `answers/<version>/` of the test run (12/3) | `mixed_test.jsonl`, `mixed_test_unanswerable.jsonl`, `summary-fresh.md` (generated + real / generated / real / supplement), `slices.md`, `regrade-v4.md` and `regrade_v4.json` (judge v4's non-correct grades re-read by Claude Code, 12/3), and after the human check `human-sheet.csv`, `human-key.json`, `human-agreement.md` | `eval/answers.py --set fresh`, `eval/answer_slices.py`, `eval/human_check.py` |
| `answers/yesno-check.json` | every stored yes/no answer re-asked after the yes/no rule, old and new side by side | `eval/yesno.py` |
| `answers/yesno-<version>.csv` | a run's yes/no openers with a "flip" column filled by reading (the test run's, 12/3) | `eval/yesno.py --count` |
| `answers/rejudge.md`, `answers/judge-agreement.md` | every version re-graded with judge v2; the judge against a reference grading (Claude Code) | `eval/rejudge.py`, Claude Code |
| `item-check.jsonl`, `item-check-real.jsonl` | the item check's verdict on every graded generated item, and on the real questions | `eval/check_items.py` (`--set real`) |
| `injection.md`, `injection.jsonl` | uploaded documents with planted instructions, asked in basic and agent mode | `eval/injection.py` |

Answer versions (`docs/decisions.md`, Answers): v1, v2-labor-prompts, v3-neutral,
v4-prompt-rule, v5-labels-rejected (tried, not kept), v6-country-filter,
v7-statute-versions (and a rerun of the same system), v8-figure-check, v9 / v10-wide-pool,
v11-final (the README's answer numbers until the test run), v12-scope (on mixed_real_dev2)
and its dev check, v13-glm5-dev and v13-gptoss-dev (answer models, not adopted),
v14-dates-digits-dev, v15-yesno-dev, v16-review-dev and v17-two-rules-dev (not kept),
v18-six-sources-dev (kept), v19-table-figures-dev, v20-table-rule-dev (kept),
v21-v18-prompt-rerun-dev (a rerun), v22-test-final (the test run, 12/3).
Versions ending in `-dev` are quick checks of one change on the same 50 + 27 items: 50 of
the `labor_gen_dev2` sample and the 27 `labor_real_dev2_unanswerable` questions (v20 and v21
on the 27 only). The others ran on the `labor_gen_dev2` sample (100), v6-v11 also on
`realestate_gen_dev2` (82) and its 30 unanswerable; v12-scope only on the 64
`mixed_real_dev2` unanswerable; all now development record.

## Service, OCR and parsing

| Path | What | Written by |
|---|---|---|
| `upload/` | upload throughput, local and on AWS (`upload.md`); re-measured on the final deployment, 12/4 | `eval/upload_bench.py` |
| `latency-aws.json`, `latency-aws-agent.json` | answer latency per stage on the deployed service, basic mode (10 questions) and agent mode (3), measured on 12/4; the agent file was written on 12/5 from that run's console output | `eval/latency_bench.py` (`--mode agent`) |
| `ocr-corpus.md` | OCR accuracy on every scanned corpus page, labor and real estate | `eval/ocr_corpus.py` |
| `ocr-real-scan.md`, `ocr-real-scan.json` | OCR on 9 printed pages scanned with a phone (CER 2.8%, before the `<br>` clean-up of 11-27; 1.1% after it: `ocr-textract.md`) | `eval/real_scan.py` |
| `ocr-textract.md` | Amazon Textract against Qwen3-VL on the same pages (evaluation only, 11-27) | `eval/textract_bench.py` |
| `robustness.md` | the 11-12 unseen-document rehearsal (8 uploaded files asked about) and the parsing of damaged, encrypted, rotated and unusual files | `eval/robustness.py`, `eval/robustness_files.py` |
