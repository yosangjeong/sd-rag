# Answer quality (served pipeline: wide pool + rerank + GLM-4.7 answers)

Labor test sample: 50 items spread over language and file type; unanswerable: 27 real questions the corpus does not answer. Judge: deepseek.v3.2 (prompts in eval/answers.py).

| Measure | Result |
|---|---|
| correctness (vs reference) | correct 86%, partial 8%, wrong 4%, no_answer 2% |
| correctness, judge v4 (whole articles) | correct 74%, partial 18%, wrong 8% |
| groundedness (vs cited sources) | supported 88%, unsupported 8%, partly 4% |
| correctness, without items whose two answers disagree | correct 89%, partial 4%, wrong 4%, no_answer 2% (46 of 50) |
| a citation overlaps the gold | 92% |
| unanswerable: declined | declined 63%, answered 37% |
| latency p50 | 7.5 s |
| items | 50 + 27 unanswerable |
