# Answer quality (served pipeline: wide pool + rerank + GLM-4.7 answers)

Labor test sample: 0 items spread over language and file type; unanswerable: 27 real questions the corpus does not answer. Judge: deepseek.v3.2 (prompts in eval/answers.py).

| Measure | Result |
|---|---|
| correctness (vs reference) | - |
| correctness, judge v4 (whole articles) | - |
| groundedness (vs cited sources) | - |
| correctness, without items whose two answers disagree | - (0 of 0) |
| a citation overlaps the gold | - |
| unanswerable: declined | declined 70%, answered 30% |
| latency p50 | 6.7 s |
| items | 0 + 27 unanswerable |
