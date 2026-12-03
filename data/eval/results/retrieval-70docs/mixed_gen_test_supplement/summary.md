
### all=all

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 19 | 0.947 | 1.000 | 1.000 | 0.895 | 0.965 | 0.829 | 1.000 | 9630 | 18854 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 19 | 0.737 | 0.842 | 0.842 | 0.763 | 0.789 | 0.698 | 0.947 | 3109 | 3943 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 19 | 0.842 | 0.842 | 0.842 | 0.737 | 0.842 | 0.692 | 1.000 | 2814 | 3497 |
| bm25@chunks-fixed | 19 | 0.263 | 0.421 | 0.474 | 0.342 | 0.311 | 0.252 | 0.579 | 5 | 9 |
| bm25@chunks-structure | 19 | 0.210 | 0.421 | 0.474 | 0.368 | 0.285 | 0.254 | 0.579 | 3 | 8 |
| dense@chunks-fixed | 19 | 0.368 | 0.526 | 0.684 | 0.553 | 0.465 | 0.429 | 0.737 | 337 | 378 |
| dense@chunks-structure | 19 | 0.316 | 0.579 | 0.684 | 0.553 | 0.414 | 0.386 | 0.842 | 339 | 638 |
| hybrid+rerank@chunks-structure~glm-4.7 | 19 | 0.684 | 0.684 | 0.684 | 0.605 | 0.684 | 0.577 | 0.789 | 1706 | 2003 |
| hybrid@chunks-fixed | 19 | 0.210 | 0.632 | 0.737 | 0.658 | 0.373 | 0.412 | 0.789 | 342 | 395 |
| hybrid@chunks-structure | 19 | 0.263 | 0.474 | 0.632 | 0.526 | 0.359 | 0.342 | 0.789 | 344 | 369 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 19 | 0.947 | 1.000 | 1.000 | 0.921 | 0.965 | 0.837 | 1.000 | 5462 | 11392 |

### answers=agree

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 18 | 0.944 | 1.000 | 1.000 | 0.917 | 0.963 | 0.863 | 1.000 | 9392 | 18854 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 18 | 0.722 | 0.833 | 0.833 | 0.778 | 0.778 | 0.725 | 0.944 | 3103 | 3573 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 18 | 0.833 | 0.833 | 0.833 | 0.750 | 0.833 | 0.715 | 1.000 | 2800 | 3497 |
| bm25@chunks-fixed | 18 | 0.278 | 0.389 | 0.444 | 0.361 | 0.317 | 0.266 | 0.556 | 5 | 9 |
| bm25@chunks-structure | 18 | 0.222 | 0.389 | 0.444 | 0.389 | 0.290 | 0.268 | 0.556 | 3 | 8 |
| dense@chunks-fixed | 18 | 0.389 | 0.500 | 0.667 | 0.556 | 0.463 | 0.443 | 0.722 | 338 | 378 |
| dense@chunks-structure | 18 | 0.333 | 0.556 | 0.667 | 0.583 | 0.423 | 0.408 | 0.833 | 339 | 638 |
| hybrid+rerank@chunks-structure~glm-4.7 | 18 | 0.667 | 0.667 | 0.667 | 0.611 | 0.667 | 0.594 | 0.778 | 1684 | 1950 |
| hybrid@chunks-fixed | 18 | 0.222 | 0.667 | 0.722 | 0.667 | 0.387 | 0.424 | 0.778 | 339 | 380 |
| hybrid@chunks-structure | 18 | 0.278 | 0.500 | 0.611 | 0.556 | 0.370 | 0.361 | 0.778 | 345 | 369 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 18 | 0.944 | 1.000 | 1.000 | 0.944 | 0.963 | 0.870 | 1.000 | 5471 | 11392 |

### answers=disagree

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 1 | 1.000 | 1.000 | 1.000 | 0.500 | 1.000 | 0.218 | 1.000 | 11406 | 11406 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 1 | 1.000 | 1.000 | 1.000 | 0.500 | 1.000 | 0.218 | 1.000 | 3943 | 3943 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 1 | 1.000 | 1.000 | 1.000 | 0.500 | 1.000 | 0.264 | 1.000 | 3282 | 3282 |
| bm25@chunks-fixed | 1 | 0.000 | 1.000 | 1.000 | 0.000 | 0.200 | 0.000 | 1.000 | 3 | 3 |
| bm25@chunks-structure | 1 | 0.000 | 1.000 | 1.000 | 0.000 | 0.200 | 0.000 | 1.000 | 3 | 3 |
| dense@chunks-fixed | 1 | 0.000 | 1.000 | 1.000 | 0.500 | 0.500 | 0.177 | 1.000 | 329 | 329 |
| dense@chunks-structure | 1 | 0.000 | 1.000 | 1.000 | 0.000 | 0.250 | 0.000 | 1.000 | 376 | 376 |
| hybrid+rerank@chunks-structure~glm-4.7 | 1 | 1.000 | 1.000 | 1.000 | 0.500 | 1.000 | 0.264 | 1.000 | 2003 | 2003 |
| hybrid@chunks-fixed | 1 | 0.000 | 0.000 | 1.000 | 0.500 | 0.125 | 0.193 | 1.000 | 568 | 568 |
| hybrid@chunks-structure | 1 | 0.000 | 0.000 | 1.000 | 0.000 | 0.167 | 0.000 | 1.000 | 325 | 325 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 1 | 1.000 | 1.000 | 1.000 | 0.500 | 1.000 | 0.237 | 1.000 | 4248 | 4248 |

### field=labor

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 14 | 0.929 | 1.000 | 1.000 | 0.857 | 0.952 | 0.768 | 1.000 | 10616 | 18854 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 14 | 0.643 | 0.786 | 0.786 | 0.679 | 0.714 | 0.590 | 0.929 | 3347 | 3943 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 14 | 0.786 | 0.786 | 0.786 | 0.643 | 0.786 | 0.582 | 1.000 | 2834 | 3497 |
| bm25@chunks-fixed | 14 | 0.286 | 0.429 | 0.500 | 0.321 | 0.333 | 0.240 | 0.643 | 5 | 9 |
| bm25@chunks-structure | 14 | 0.214 | 0.429 | 0.500 | 0.357 | 0.280 | 0.228 | 0.643 | 3 | 8 |
| dense@chunks-fixed | 14 | 0.143 | 0.357 | 0.571 | 0.393 | 0.274 | 0.225 | 0.643 | 336 | 378 |
| dense@chunks-structure | 14 | 0.286 | 0.500 | 0.571 | 0.393 | 0.370 | 0.293 | 0.786 | 339 | 638 |
| hybrid+rerank@chunks-structure~glm-4.7 | 14 | 0.643 | 0.643 | 0.643 | 0.536 | 0.643 | 0.497 | 0.714 | 1742 | 2003 |
| hybrid@chunks-fixed | 14 | 0.071 | 0.500 | 0.643 | 0.536 | 0.220 | 0.254 | 0.714 | 339 | 380 |
| hybrid@chunks-structure | 14 | 0.214 | 0.429 | 0.571 | 0.429 | 0.320 | 0.269 | 0.714 | 348 | 364 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 14 | 0.929 | 1.000 | 1.000 | 0.893 | 0.952 | 0.778 | 1.000 | 5602 | 11392 |

### field=realestate

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 5 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 8021 | 8994 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 5 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 2977 | 3109 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 5 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 2659 | 2954 |
| bm25@chunks-fixed | 5 | 0.200 | 0.400 | 0.400 | 0.400 | 0.250 | 0.286 | 0.400 | 3 | 6 |
| bm25@chunks-structure | 5 | 0.200 | 0.400 | 0.400 | 0.400 | 0.300 | 0.326 | 0.400 | 2 | 3 |
| dense@chunks-fixed | 5 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 339 | 342 |
| dense@chunks-structure | 5 | 0.400 | 0.800 | 1.000 | 1.000 | 0.539 | 0.646 | 1.000 | 367 | 370 |
| hybrid+rerank@chunks-structure~glm-4.7 | 5 | 0.800 | 0.800 | 0.800 | 0.800 | 0.800 | 0.800 | 1.000 | 1238 | 1634 |
| hybrid@chunks-fixed | 5 | 0.600 | 1.000 | 1.000 | 1.000 | 0.800 | 0.852 | 1.000 | 351 | 361 |
| hybrid@chunks-structure | 5 | 0.400 | 0.600 | 0.800 | 0.800 | 0.469 | 0.544 | 1.000 | 331 | 342 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 5 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 4966 | 5084 |

### file_type=pdf

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 5 | 1.000 | 1.000 | 1.000 | 0.600 | 1.000 | 0.451 | 1.000 | 9155 | 11406 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 5 | 0.800 | 1.000 | 1.000 | 0.700 | 0.900 | 0.498 | 1.000 | 2929 | 3943 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 5 | 1.000 | 1.000 | 1.000 | 0.600 | 1.000 | 0.428 | 1.000 | 2865 | 3282 |
| bm25@chunks-fixed | 5 | 0.400 | 0.600 | 0.600 | 0.100 | 0.440 | 0.123 | 0.600 | 3 | 5 |
| bm25@chunks-structure | 5 | 0.400 | 0.600 | 0.600 | 0.200 | 0.440 | 0.175 | 0.600 | 2 | 3 |
| dense@chunks-fixed | 5 | 0.400 | 0.800 | 0.800 | 0.400 | 0.567 | 0.334 | 0.800 | 334 | 359 |
| dense@chunks-structure | 5 | 0.400 | 0.800 | 0.800 | 0.300 | 0.550 | 0.277 | 0.800 | 323 | 370 |
| hybrid+rerank@chunks-structure~glm-4.7 | 5 | 0.800 | 0.800 | 0.800 | 0.500 | 0.800 | 0.392 | 0.800 | 1706 | 1908 |
| hybrid@chunks-fixed | 5 | 0.200 | 0.600 | 0.800 | 0.500 | 0.392 | 0.299 | 0.800 | 361 | 370 |
| hybrid@chunks-structure | 5 | 0.400 | 0.600 | 0.800 | 0.400 | 0.500 | 0.275 | 0.800 | 338 | 344 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 5 | 1.000 | 1.000 | 1.000 | 0.700 | 1.000 | 0.480 | 1.000 | 6196 | 8658 |

### file_type=scan

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 14 | 0.929 | 1.000 | 1.000 | 1.000 | 0.952 | 0.964 | 1.000 | 9926 | 18854 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 14 | 0.714 | 0.786 | 0.786 | 0.786 | 0.750 | 0.770 | 0.929 | 3207 | 3492 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 14 | 0.786 | 0.786 | 0.786 | 0.786 | 0.786 | 0.786 | 1.000 | 2800 | 3262 |
| bm25@chunks-fixed | 14 | 0.214 | 0.357 | 0.429 | 0.429 | 0.265 | 0.298 | 0.571 | 6 | 9 |
| bm25@chunks-structure | 14 | 0.143 | 0.357 | 0.429 | 0.429 | 0.230 | 0.282 | 0.571 | 4 | 8 |
| dense@chunks-fixed | 14 | 0.357 | 0.429 | 0.643 | 0.607 | 0.429 | 0.463 | 0.714 | 338 | 377 |
| dense@chunks-structure | 14 | 0.286 | 0.500 | 0.643 | 0.643 | 0.366 | 0.425 | 0.857 | 347 | 638 |
| hybrid+rerank@chunks-structure~glm-4.7 | 14 | 0.643 | 0.643 | 0.643 | 0.643 | 0.643 | 0.643 | 0.786 | 1697 | 1950 |
| hybrid@chunks-fixed | 14 | 0.214 | 0.643 | 0.714 | 0.714 | 0.366 | 0.452 | 0.786 | 339 | 380 |
| hybrid@chunks-structure | 14 | 0.214 | 0.429 | 0.571 | 0.571 | 0.309 | 0.365 | 0.786 | 348 | 369 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 14 | 0.929 | 1.000 | 1.000 | 1.000 | 0.952 | 0.964 | 1.000 | 5455 | 6045 |

### kind=multi

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 5 | 1.000 | 1.000 | 1.000 | 0.600 | 1.000 | 0.451 | 1.000 | 9155 | 11406 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 5 | 0.800 | 1.000 | 1.000 | 0.700 | 0.900 | 0.498 | 1.000 | 2929 | 3943 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 5 | 1.000 | 1.000 | 1.000 | 0.600 | 1.000 | 0.428 | 1.000 | 2865 | 3282 |
| bm25@chunks-fixed | 5 | 0.400 | 0.600 | 0.600 | 0.100 | 0.440 | 0.123 | 0.600 | 3 | 5 |
| bm25@chunks-structure | 5 | 0.400 | 0.600 | 0.600 | 0.200 | 0.440 | 0.175 | 0.600 | 2 | 3 |
| dense@chunks-fixed | 5 | 0.400 | 0.800 | 0.800 | 0.400 | 0.567 | 0.334 | 0.800 | 334 | 359 |
| dense@chunks-structure | 5 | 0.400 | 0.800 | 0.800 | 0.300 | 0.550 | 0.277 | 0.800 | 323 | 370 |
| hybrid+rerank@chunks-structure~glm-4.7 | 5 | 0.800 | 0.800 | 0.800 | 0.500 | 0.800 | 0.392 | 0.800 | 1706 | 1908 |
| hybrid@chunks-fixed | 5 | 0.200 | 0.600 | 0.800 | 0.500 | 0.392 | 0.299 | 0.800 | 361 | 370 |
| hybrid@chunks-structure | 5 | 0.400 | 0.600 | 0.800 | 0.400 | 0.500 | 0.275 | 0.800 | 338 | 344 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 5 | 1.000 | 1.000 | 1.000 | 0.700 | 1.000 | 0.480 | 1.000 | 6196 | 8658 |

### kind=table

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 14 | 0.929 | 1.000 | 1.000 | 1.000 | 0.952 | 0.964 | 1.000 | 9926 | 18854 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 14 | 0.714 | 0.786 | 0.786 | 0.786 | 0.750 | 0.770 | 0.929 | 3207 | 3492 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 14 | 0.786 | 0.786 | 0.786 | 0.786 | 0.786 | 0.786 | 1.000 | 2800 | 3262 |
| bm25@chunks-fixed | 14 | 0.214 | 0.357 | 0.429 | 0.429 | 0.265 | 0.298 | 0.571 | 6 | 9 |
| bm25@chunks-structure | 14 | 0.143 | 0.357 | 0.429 | 0.429 | 0.230 | 0.282 | 0.571 | 4 | 8 |
| dense@chunks-fixed | 14 | 0.357 | 0.429 | 0.643 | 0.607 | 0.429 | 0.463 | 0.714 | 338 | 377 |
| dense@chunks-structure | 14 | 0.286 | 0.500 | 0.643 | 0.643 | 0.366 | 0.425 | 0.857 | 347 | 638 |
| hybrid+rerank@chunks-structure~glm-4.7 | 14 | 0.643 | 0.643 | 0.643 | 0.643 | 0.643 | 0.643 | 0.786 | 1697 | 1950 |
| hybrid@chunks-fixed | 14 | 0.214 | 0.643 | 0.714 | 0.714 | 0.366 | 0.452 | 0.786 | 339 | 380 |
| hybrid@chunks-structure | 14 | 0.214 | 0.429 | 0.571 | 0.571 | 0.309 | 0.365 | 0.786 | 348 | 369 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 14 | 0.929 | 1.000 | 1.000 | 1.000 | 0.952 | 0.964 | 1.000 | 5455 | 6045 |

### lang=en->en

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 3 | 1.000 | 1.000 | 1.000 | 0.833 | 1.000 | 0.623 | 1.000 | 9155 | 9155 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 3 | 0.667 | 1.000 | 1.000 | 0.667 | 0.833 | 0.421 | 1.000 | 3943 | 3943 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 3 | 1.000 | 1.000 | 1.000 | 0.667 | 1.000 | 0.523 | 1.000 | 3282 | 3282 |
| bm25@chunks-fixed | 3 | 0.667 | 1.000 | 1.000 | 0.167 | 0.733 | 0.204 | 1.000 | 3 | 3 |
| bm25@chunks-structure | 3 | 0.667 | 1.000 | 1.000 | 0.333 | 0.733 | 0.292 | 1.000 | 3 | 3 |
| dense@chunks-fixed | 3 | 0.333 | 1.000 | 1.000 | 0.500 | 0.611 | 0.351 | 1.000 | 329 | 329 |
| dense@chunks-structure | 3 | 0.333 | 1.000 | 1.000 | 0.333 | 0.583 | 0.333 | 1.000 | 370 | 370 |
| hybrid+rerank@chunks-structure~glm-4.7 | 3 | 1.000 | 1.000 | 1.000 | 0.667 | 1.000 | 0.523 | 1.000 | 1908 | 1908 |
| hybrid@chunks-fixed | 3 | 0.333 | 0.667 | 1.000 | 0.667 | 0.542 | 0.396 | 1.000 | 361 | 361 |
| hybrid@chunks-structure | 3 | 0.667 | 0.667 | 1.000 | 0.500 | 0.722 | 0.379 | 1.000 | 330 | 330 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 3 | 1.000 | 1.000 | 1.000 | 0.667 | 1.000 | 0.515 | 1.000 | 4483 | 4483 |

### lang=en->ko

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 6 | 0.833 | 1.000 | 1.000 | 1.000 | 0.889 | 0.917 | 1.000 | 8825 | 11009 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 6 | 0.667 | 0.667 | 0.667 | 0.667 | 0.667 | 0.667 | 0.833 | 3359 | 3419 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 6 | 0.667 | 0.667 | 0.667 | 0.667 | 0.667 | 0.667 | 1.000 | 2722 | 2855 |
| bm25@chunks-fixed | 6 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 4 | 7 |
| bm25@chunks-structure | 6 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 2 | 7 |
| dense@chunks-fixed | 6 | 0.500 | 0.500 | 0.500 | 0.500 | 0.515 | 0.500 | 0.500 | 341 | 377 |
| dense@chunks-structure | 6 | 0.000 | 0.333 | 0.667 | 0.667 | 0.145 | 0.254 | 0.667 | 352 | 370 |
| hybrid+rerank@chunks-structure~glm-4.7 | 6 | 0.333 | 0.333 | 0.333 | 0.333 | 0.333 | 0.333 | 0.500 | 1236 | 1385 |
| hybrid@chunks-fixed | 6 | 0.333 | 0.500 | 0.500 | 0.500 | 0.417 | 0.439 | 0.500 | 334 | 351 |
| hybrid@chunks-structure | 6 | 0.000 | 0.167 | 0.333 | 0.333 | 0.057 | 0.120 | 0.500 | 342 | 364 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 6 | 0.833 | 1.000 | 1.000 | 1.000 | 0.889 | 0.917 | 1.000 | 5474 | 5874 |

### lang=ko->en

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 2 | 1.000 | 1.000 | 1.000 | 0.250 | 1.000 | 0.193 | 1.000 | 10438 | 8059 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 2 | 1.000 | 1.000 | 1.000 | 0.750 | 1.000 | 0.613 | 1.000 | 2746 | 2732 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 2 | 1.000 | 1.000 | 1.000 | 0.500 | 1.000 | 0.286 | 1.000 | 2665 | 2466 |
| bm25@chunks-fixed | 2 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 4 | 3 |
| bm25@chunks-structure | 2 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 2 | 1 |
| dense@chunks-fixed | 2 | 0.500 | 0.500 | 0.500 | 0.250 | 0.500 | 0.307 | 0.500 | 346 | 334 |
| dense@chunks-structure | 2 | 0.500 | 0.500 | 0.500 | 0.250 | 0.500 | 0.193 | 0.500 | 316 | 312 |
| hybrid+rerank@chunks-structure~glm-4.7 | 2 | 0.500 | 0.500 | 0.500 | 0.250 | 0.500 | 0.193 | 0.500 | 1402 | 1176 |
| hybrid@chunks-fixed | 2 | 0.000 | 0.500 | 0.500 | 0.250 | 0.167 | 0.153 | 0.500 | 350 | 331 |
| hybrid@chunks-structure | 2 | 0.000 | 0.500 | 0.500 | 0.250 | 0.167 | 0.119 | 0.500 | 346 | 338 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 2 | 1.000 | 1.000 | 1.000 | 0.750 | 1.000 | 0.428 | 1.000 | 10025 | 8658 |

### lang=ko->ko

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 8 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 12514 | 18854 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 8 | 0.750 | 0.875 | 0.875 | 0.875 | 0.812 | 0.847 | 1.000 | 3103 | 3454 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 8 | 0.875 | 0.875 | 0.875 | 0.875 | 0.875 | 0.875 | 1.000 | 2834 | 3262 |
| bm25@chunks-fixed | 8 | 0.375 | 0.625 | 0.750 | 0.750 | 0.464 | 0.522 | 1.000 | 7 | 9 |
| bm25@chunks-structure | 8 | 0.250 | 0.625 | 0.750 | 0.750 | 0.403 | 0.493 | 1.000 | 6 | 8 |
| dense@chunks-fixed | 8 | 0.250 | 0.375 | 0.750 | 0.688 | 0.364 | 0.435 | 0.875 | 336 | 356 |
| dense@chunks-structure | 8 | 0.500 | 0.625 | 0.625 | 0.625 | 0.531 | 0.554 | 1.000 | 347 | 379 |
| hybrid+rerank@chunks-structure~glm-4.7 | 8 | 0.875 | 0.875 | 0.875 | 0.875 | 0.875 | 0.875 | 1.000 | 1775 | 1950 |
| hybrid@chunks-fixed | 8 | 0.125 | 0.750 | 0.875 | 0.875 | 0.328 | 0.462 | 1.000 | 352 | 370 |
| hybrid@chunks-structure | 8 | 0.375 | 0.625 | 0.750 | 0.750 | 0.498 | 0.549 | 1.000 | 351 | 356 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 8 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 5398 | 5716 |
