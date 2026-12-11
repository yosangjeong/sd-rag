# Answer quality (served pipeline: wide pool + rerank + GLM-4.7 answers)

Fresh test set: 494 items spread over language and file type; unanswerable: 21 real questions the corpus does not answer. Judge: deepseek.v3.2 (prompts in eval/answers.py).

| Measure | generated + real | generated | real | supplement (apart) |
|---|---|---|---|---|
| correctness (vs reference) | correct 87%, wrong 7%, partial 6%, no_answer 0% | correct 87%, wrong 7%, partial 6%, no_answer 1% | correct 85%, wrong 8%, partial 8% | correct 84%, wrong 16% |
| correctness, judge v4 (whole articles) | correct 75%, partial 17%, wrong 7%, no_answer 1%, unparsed 0% | correct 76%, partial 16%, wrong 7%, no_answer 1%, unparsed 0% | correct 70%, partial 20%, wrong 8%, no_answer 3% | correct 58%, partial 26%, wrong 16% |
| groundedness (vs cited sources) | supported 93%, unsupported 4%, partly 3% | supported 93%, unsupported 4%, partly 3% | supported 92%, unsupported 6%, partly 1% | supported 84%, unsupported 11%, partly 5% |
| correctness, without items whose two answers disagree | correct 88%, wrong 6%, partial 6%, no_answer 0% (426 of 475) | correct 88%, wrong 6%, partial 5%, no_answer 0% (347 of 396) | correct 85%, wrong 8%, partial 8% (79 of 79) | correct 83%, wrong 17% (18 of 19) |
| a citation overlaps the gold | 94% | 94% | 92% | 89% |
| unanswerable: declined | declined 62%, answered 38% | - | declined 62%, answered 38% | - |
| latency p50 | 8.3 s | 8.0 s | 10.0 s | 7.0 s |
| items | 475 + 21 unanswerable | 396 + 0 unanswerable | 79 + 21 unanswerable | 19 + 0 unanswerable |
