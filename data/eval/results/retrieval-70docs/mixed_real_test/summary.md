
### all=all

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 79 | 0.848 | 0.962 | 1.000 | 1.000 | 0.895 | 0.921 | 1.000 | 11451 | 25318 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 79 | 0.797 | 0.911 | 0.949 | 0.949 | 0.851 | 0.875 | 0.987 | 3236 | 3693 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 79 | 0.759 | 0.873 | 0.899 | 0.899 | 0.805 | 0.828 | 1.000 | 2975 | 3525 |
| bm25@chunks-fixed | 79 | 0.240 | 0.506 | 0.683 | 0.683 | 0.366 | 0.435 | 0.899 | 2 | 5 |
| bm25@chunks-structure | 79 | 0.304 | 0.519 | 0.646 | 0.646 | 0.407 | 0.459 | 0.924 | 2 | 7 |
| dense@chunks-fixed | 79 | 0.279 | 0.582 | 0.709 | 0.709 | 0.420 | 0.483 | 0.962 | 319 | 595 |
| dense@chunks-structure | 79 | 0.304 | 0.696 | 0.747 | 0.747 | 0.459 | 0.524 | 0.949 | 326 | 362 |
| hybrid+rerank@chunks-structure~glm-4.7 | 79 | 0.759 | 0.873 | 0.886 | 0.886 | 0.810 | 0.828 | 1.000 | 1671 | 2298 |
| hybrid@chunks-fixed | 79 | 0.342 | 0.646 | 0.848 | 0.848 | 0.489 | 0.569 | 0.987 | 338 | 437 |
| hybrid@chunks-structure | 79 | 0.380 | 0.633 | 0.747 | 0.747 | 0.486 | 0.540 | 0.987 | 333 | 374 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 79 | 0.873 | 0.975 | 0.987 | 0.987 | 0.912 | 0.931 | 1.000 | 5227 | 9406 |

### field=labor

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 42 | 0.857 | 0.952 | 1.000 | 1.000 | 0.900 | 0.924 | 1.000 | 12480 | 23282 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 42 | 0.833 | 0.929 | 0.929 | 0.929 | 0.869 | 0.884 | 0.976 | 3129 | 3631 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 42 | 0.786 | 0.881 | 0.881 | 0.881 | 0.820 | 0.835 | 1.000 | 2919 | 3516 |
| bm25@chunks-fixed | 42 | 0.143 | 0.381 | 0.571 | 0.571 | 0.262 | 0.328 | 0.809 | 3 | 5 |
| bm25@chunks-structure | 42 | 0.262 | 0.429 | 0.595 | 0.595 | 0.349 | 0.403 | 0.857 | 2 | 8 |
| dense@chunks-fixed | 42 | 0.333 | 0.595 | 0.667 | 0.667 | 0.457 | 0.501 | 0.929 | 319 | 361 |
| dense@chunks-structure | 42 | 0.262 | 0.714 | 0.738 | 0.738 | 0.430 | 0.500 | 0.905 | 330 | 362 |
| hybrid+rerank@chunks-structure~glm-4.7 | 42 | 0.786 | 0.881 | 0.881 | 0.881 | 0.820 | 0.835 | 1.000 | 1611 | 1835 |
| hybrid@chunks-fixed | 42 | 0.309 | 0.595 | 0.833 | 0.833 | 0.458 | 0.541 | 0.976 | 346 | 437 |
| hybrid@chunks-structure | 42 | 0.357 | 0.619 | 0.738 | 0.738 | 0.464 | 0.522 | 0.976 | 332 | 360 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 42 | 0.881 | 0.976 | 0.976 | 0.976 | 0.910 | 0.926 | 1.000 | 4960 | 5617 |

### field=realestate

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 37 | 0.838 | 0.973 | 1.000 | 1.000 | 0.890 | 0.917 | 1.000 | 10708 | 24726 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 37 | 0.757 | 0.892 | 0.973 | 0.973 | 0.830 | 0.864 | 1.000 | 3385 | 3693 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 37 | 0.730 | 0.865 | 0.919 | 0.919 | 0.788 | 0.819 | 1.000 | 3014 | 3518 |
| bm25@chunks-fixed | 37 | 0.351 | 0.649 | 0.811 | 0.811 | 0.485 | 0.558 | 1.000 | 2 | 4 |
| bm25@chunks-structure | 37 | 0.351 | 0.622 | 0.703 | 0.703 | 0.473 | 0.524 | 1.000 | 2 | 3 |
| dense@chunks-fixed | 37 | 0.216 | 0.568 | 0.757 | 0.757 | 0.378 | 0.464 | 1.000 | 319 | 604 |
| dense@chunks-structure | 37 | 0.351 | 0.676 | 0.757 | 0.757 | 0.490 | 0.551 | 1.000 | 324 | 356 |
| hybrid+rerank@chunks-structure~glm-4.7 | 37 | 0.730 | 0.865 | 0.892 | 0.892 | 0.799 | 0.821 | 1.000 | 1984 | 2367 |
| hybrid@chunks-fixed | 37 | 0.378 | 0.703 | 0.865 | 0.865 | 0.524 | 0.601 | 1.000 | 333 | 389 |
| hybrid@chunks-structure | 37 | 0.405 | 0.649 | 0.757 | 0.757 | 0.511 | 0.561 | 1.000 | 335 | 374 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 37 | 0.865 | 0.973 | 1.000 | 1.000 | 0.914 | 0.936 | 1.000 | 5816 | 10426 |

### file_type=docx

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 4 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 22704 | 25318 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 4 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 2926 | 2949 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 4 | 0.500 | 0.500 | 0.500 | 0.500 | 0.500 | 0.500 | 1.000 | 3251 | 3508 |
| bm25@chunks-fixed | 4 | 0.250 | 0.500 | 0.500 | 0.500 | 0.321 | 0.347 | 1.000 | 4 | 5 |
| bm25@chunks-structure | 4 | 0.250 | 0.250 | 0.500 | 0.500 | 0.293 | 0.325 | 1.000 | 6 | 8 |
| dense@chunks-fixed | 4 | 0.250 | 0.250 | 0.500 | 0.500 | 0.275 | 0.322 | 1.000 | 324 | 326 |
| dense@chunks-structure | 4 | 0.250 | 0.500 | 0.500 | 0.500 | 0.332 | 0.358 | 1.000 | 321 | 324 |
| hybrid+rerank@chunks-structure~glm-4.7 | 4 | 0.500 | 0.500 | 0.500 | 0.500 | 0.500 | 0.500 | 1.000 | 1611 | 1612 |
| hybrid@chunks-fixed | 4 | 0.000 | 0.250 | 0.500 | 0.500 | 0.185 | 0.237 | 1.000 | 353 | 368 |
| hybrid@chunks-structure | 4 | 0.250 | 0.500 | 0.500 | 0.500 | 0.300 | 0.347 | 1.000 | 333 | 335 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 4 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 5183 | 5298 |

### file_type=hwpx

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 3 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 24726 | 24726 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 3 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 2731 | 2731 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 3 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 2606 | 2606 |
| bm25@chunks-fixed | 3 | 0.333 | 0.667 | 0.667 | 0.667 | 0.465 | 0.500 | 1.000 | 4 | 4 |
| bm25@chunks-structure | 3 | 0.333 | 0.667 | 0.667 | 0.667 | 0.517 | 0.544 | 1.000 | 3 | 3 |
| dense@chunks-fixed | 3 | 0.333 | 0.333 | 0.667 | 0.667 | 0.375 | 0.439 | 1.000 | 328 | 328 |
| dense@chunks-structure | 3 | 0.667 | 0.667 | 0.667 | 0.667 | 0.692 | 0.667 | 1.000 | 329 | 329 |
| hybrid+rerank@chunks-structure~glm-4.7 | 3 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1534 | 1534 |
| hybrid@chunks-fixed | 3 | 0.667 | 0.667 | 1.000 | 1.000 | 0.708 | 0.772 | 1.000 | 347 | 347 |
| hybrid@chunks-structure | 3 | 0.667 | 1.000 | 1.000 | 1.000 | 0.733 | 0.796 | 1.000 | 327 | 327 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 3 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 5349 | 5349 |

### file_type=pdf

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 59 | 0.831 | 0.949 | 1.000 | 1.000 | 0.882 | 0.911 | 1.000 | 11451 | 19480 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 59 | 0.797 | 0.915 | 0.932 | 0.932 | 0.846 | 0.867 | 0.983 | 3236 | 3975 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 59 | 0.763 | 0.881 | 0.915 | 0.915 | 0.810 | 0.835 | 1.000 | 3014 | 3624 |
| bm25@chunks-fixed | 59 | 0.186 | 0.441 | 0.661 | 0.661 | 0.317 | 0.392 | 0.864 | 2 | 4 |
| bm25@chunks-structure | 59 | 0.254 | 0.475 | 0.610 | 0.610 | 0.360 | 0.415 | 0.898 | 2 | 6 |
| dense@chunks-fixed | 59 | 0.271 | 0.576 | 0.695 | 0.695 | 0.418 | 0.478 | 0.949 | 317 | 562 |
| dense@chunks-structure | 59 | 0.254 | 0.695 | 0.746 | 0.746 | 0.425 | 0.500 | 0.932 | 327 | 376 |
| hybrid+rerank@chunks-structure~glm-4.7 | 59 | 0.763 | 0.881 | 0.898 | 0.898 | 0.814 | 0.834 | 1.000 | 1657 | 2250 |
| hybrid@chunks-fixed | 59 | 0.339 | 0.644 | 0.831 | 0.831 | 0.483 | 0.560 | 0.983 | 338 | 464 |
| hybrid@chunks-structure | 59 | 0.322 | 0.576 | 0.729 | 0.729 | 0.439 | 0.498 | 0.983 | 334 | 374 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 59 | 0.864 | 0.966 | 0.983 | 0.983 | 0.902 | 0.922 | 1.000 | 5040 | 8818 |

### file_type=scan

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 13 | 0.846 | 1.000 | 1.000 | 1.000 | 0.897 | 0.923 | 1.000 | 10485 | 11737 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 13 | 0.692 | 0.846 | 1.000 | 1.000 | 0.793 | 0.842 | 1.000 | 3388 | 3594 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 13 | 0.769 | 0.923 | 0.923 | 0.923 | 0.833 | 0.856 | 1.000 | 2961 | 3268 |
| bm25@chunks-fixed | 13 | 0.462 | 0.769 | 0.846 | 0.846 | 0.580 | 0.644 | 1.000 | 2 | 2 |
| bm25@chunks-structure | 13 | 0.538 | 0.769 | 0.846 | 0.846 | 0.631 | 0.683 | 1.000 | 2 | 3 |
| dense@chunks-fixed | 13 | 0.308 | 0.769 | 0.846 | 0.846 | 0.484 | 0.567 | 1.000 | 328 | 604 |
| dense@chunks-structure | 13 | 0.462 | 0.769 | 0.846 | 0.846 | 0.594 | 0.651 | 1.000 | 319 | 356 |
| hybrid+rerank@chunks-structure~glm-4.7 | 13 | 0.769 | 0.923 | 0.923 | 0.923 | 0.846 | 0.866 | 1.000 | 1907 | 2298 |
| hybrid@chunks-fixed | 13 | 0.385 | 0.769 | 1.000 | 1.000 | 0.557 | 0.662 | 1.000 | 330 | 350 |
| hybrid@chunks-structure | 13 | 0.615 | 0.846 | 0.846 | 0.846 | 0.701 | 0.732 | 1.000 | 332 | 362 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 13 | 0.846 | 1.000 | 1.000 | 1.000 | 0.910 | 0.933 | 1.000 | 7649 | 10420 |

### kind=real

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 79 | 0.848 | 0.962 | 1.000 | 1.000 | 0.895 | 0.921 | 1.000 | 11451 | 25318 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 79 | 0.797 | 0.911 | 0.949 | 0.949 | 0.851 | 0.875 | 0.987 | 3236 | 3693 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 79 | 0.759 | 0.873 | 0.899 | 0.899 | 0.805 | 0.828 | 1.000 | 2975 | 3525 |
| bm25@chunks-fixed | 79 | 0.240 | 0.506 | 0.683 | 0.683 | 0.366 | 0.435 | 0.899 | 2 | 5 |
| bm25@chunks-structure | 79 | 0.304 | 0.519 | 0.646 | 0.646 | 0.407 | 0.459 | 0.924 | 2 | 7 |
| dense@chunks-fixed | 79 | 0.279 | 0.582 | 0.709 | 0.709 | 0.420 | 0.483 | 0.962 | 319 | 595 |
| dense@chunks-structure | 79 | 0.304 | 0.696 | 0.747 | 0.747 | 0.459 | 0.524 | 0.949 | 326 | 362 |
| hybrid+rerank@chunks-structure~glm-4.7 | 79 | 0.759 | 0.873 | 0.886 | 0.886 | 0.810 | 0.828 | 1.000 | 1671 | 2298 |
| hybrid@chunks-fixed | 79 | 0.342 | 0.646 | 0.848 | 0.848 | 0.489 | 0.569 | 0.987 | 338 | 437 |
| hybrid@chunks-structure | 79 | 0.380 | 0.633 | 0.747 | 0.747 | 0.486 | 0.540 | 0.987 | 333 | 374 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 79 | 0.873 | 0.975 | 0.987 | 0.987 | 0.912 | 0.931 | 1.000 | 5227 | 9406 |

### lang=en->en

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 65 | 0.846 | 0.969 | 1.000 | 1.000 | 0.897 | 0.922 | 1.000 | 11258 | 18546 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 65 | 0.785 | 0.923 | 0.969 | 0.969 | 0.849 | 0.878 | 1.000 | 3302 | 3693 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 65 | 0.769 | 0.892 | 0.923 | 0.923 | 0.817 | 0.842 | 1.000 | 3014 | 3525 |
| bm25@chunks-fixed | 65 | 0.262 | 0.508 | 0.708 | 0.708 | 0.384 | 0.455 | 0.908 | 2 | 4 |
| bm25@chunks-structure | 65 | 0.323 | 0.523 | 0.661 | 0.661 | 0.422 | 0.476 | 0.939 | 2 | 5 |
| dense@chunks-fixed | 65 | 0.292 | 0.615 | 0.739 | 0.739 | 0.443 | 0.507 | 0.969 | 319 | 595 |
| dense@chunks-structure | 65 | 0.292 | 0.723 | 0.785 | 0.785 | 0.461 | 0.536 | 0.969 | 326 | 358 |
| hybrid+rerank@chunks-structure~glm-4.7 | 65 | 0.769 | 0.892 | 0.908 | 0.908 | 0.823 | 0.843 | 1.000 | 1685 | 2298 |
| hybrid@chunks-fixed | 65 | 0.339 | 0.677 | 0.892 | 0.892 | 0.498 | 0.587 | 1.000 | 336 | 437 |
| hybrid@chunks-structure | 65 | 0.369 | 0.631 | 0.754 | 0.754 | 0.485 | 0.540 | 0.985 | 334 | 374 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 65 | 0.892 | 0.985 | 1.000 | 1.000 | 0.931 | 0.948 | 1.000 | 5041 | 9406 |

### lang=ko->ko

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 14 | 0.857 | 0.929 | 1.000 | 1.000 | 0.889 | 0.914 | 1.000 | 21686 | 27636 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 14 | 0.857 | 0.857 | 0.857 | 0.857 | 0.857 | 0.857 | 0.929 | 2896 | 3308 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 14 | 0.714 | 0.786 | 0.786 | 0.786 | 0.750 | 0.759 | 1.000 | 2887 | 3508 |
| bm25@chunks-fixed | 14 | 0.143 | 0.500 | 0.571 | 0.571 | 0.285 | 0.343 | 0.857 | 4 | 5 |
| bm25@chunks-structure | 14 | 0.214 | 0.500 | 0.571 | 0.571 | 0.339 | 0.384 | 0.857 | 5 | 8 |
| dense@chunks-fixed | 14 | 0.214 | 0.429 | 0.571 | 0.571 | 0.314 | 0.374 | 0.929 | 321 | 361 |
| dense@chunks-structure | 14 | 0.357 | 0.571 | 0.571 | 0.571 | 0.450 | 0.469 | 0.857 | 326 | 377 |
| hybrid+rerank@chunks-structure~glm-4.7 | 14 | 0.714 | 0.786 | 0.786 | 0.786 | 0.750 | 0.759 | 1.000 | 1611 | 2159 |
| hybrid@chunks-fixed | 14 | 0.357 | 0.500 | 0.643 | 0.643 | 0.446 | 0.483 | 0.929 | 338 | 378 |
| hybrid@chunks-structure | 14 | 0.429 | 0.643 | 0.714 | 0.714 | 0.492 | 0.540 | 1.000 | 332 | 346 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 14 | 0.786 | 0.929 | 0.929 | 0.929 | 0.824 | 0.849 | 1.000 | 5472 | 5816 |
