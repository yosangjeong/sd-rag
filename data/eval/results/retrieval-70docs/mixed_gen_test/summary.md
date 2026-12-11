
### all=all

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 396 | 0.889 | 0.967 | 0.982 | 0.977 | 0.923 | 0.932 | 0.998 | 11145 | 22178 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 396 | 0.833 | 0.914 | 0.922 | 0.914 | 0.868 | 0.874 | 0.987 | 3001 | 3626 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 396 | 0.869 | 0.942 | 0.950 | 0.942 | 0.902 | 0.907 | 0.992 | 3136 | 4181 |
| bm25@chunks-fixed | 396 | 0.318 | 0.470 | 0.505 | 0.497 | 0.385 | 0.407 | 0.576 | 4 | 6 |
| bm25@chunks-structure | 396 | 0.318 | 0.475 | 0.508 | 0.499 | 0.390 | 0.410 | 0.581 | 2 | 4 |
| dense@chunks-fixed | 396 | 0.417 | 0.687 | 0.775 | 0.765 | 0.538 | 0.584 | 0.917 | 331 | 444 |
| dense@chunks-structure | 396 | 0.475 | 0.735 | 0.821 | 0.808 | 0.592 | 0.636 | 0.927 | 345 | 532 |
| hybrid+rerank@chunks-structure~glm-4.7 | 396 | 0.793 | 0.859 | 0.866 | 0.852 | 0.824 | 0.824 | 0.942 | 2092 | 3897 |
| hybrid@chunks-fixed | 396 | 0.343 | 0.611 | 0.730 | 0.718 | 0.468 | 0.516 | 0.874 | 349 | 564 |
| hybrid@chunks-structure | 396 | 0.376 | 0.651 | 0.763 | 0.746 | 0.501 | 0.549 | 0.859 | 345 | 541 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 396 | 0.886 | 0.957 | 0.972 | 0.967 | 0.919 | 0.927 | 0.998 | 5182 | 9484 |

### answers=agree

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 347 | 0.893 | 0.965 | 0.980 | 0.974 | 0.925 | 0.933 | 0.997 | 11113 | 21965 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 347 | 0.842 | 0.916 | 0.922 | 0.915 | 0.875 | 0.879 | 0.986 | 3005 | 3638 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 347 | 0.876 | 0.942 | 0.951 | 0.944 | 0.908 | 0.911 | 0.991 | 3148 | 4191 |
| bm25@chunks-fixed | 347 | 0.314 | 0.467 | 0.499 | 0.491 | 0.381 | 0.403 | 0.568 | 4 | 6 |
| bm25@chunks-structure | 347 | 0.317 | 0.478 | 0.504 | 0.499 | 0.389 | 0.410 | 0.574 | 2 | 4 |
| dense@chunks-fixed | 347 | 0.412 | 0.689 | 0.772 | 0.762 | 0.535 | 0.582 | 0.922 | 331 | 446 |
| dense@chunks-structure | 347 | 0.467 | 0.735 | 0.827 | 0.814 | 0.586 | 0.632 | 0.942 | 345 | 529 |
| hybrid+rerank@chunks-structure~glm-4.7 | 347 | 0.807 | 0.867 | 0.876 | 0.863 | 0.837 | 0.836 | 0.954 | 2052 | 3691 |
| hybrid@chunks-fixed | 347 | 0.340 | 0.602 | 0.729 | 0.719 | 0.464 | 0.513 | 0.876 | 351 | 564 |
| hybrid@chunks-structure | 347 | 0.369 | 0.645 | 0.767 | 0.751 | 0.496 | 0.547 | 0.865 | 345 | 541 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 347 | 0.893 | 0.960 | 0.974 | 0.968 | 0.924 | 0.931 | 0.997 | 5192 | 9622 |

### answers=disagree

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 49 | 0.857 | 0.980 | 1.000 | 1.000 | 0.907 | 0.930 | 1.000 | 11393 | 20547 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 49 | 0.775 | 0.898 | 0.918 | 0.908 | 0.823 | 0.836 | 1.000 | 2962 | 3376 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 49 | 0.816 | 0.939 | 0.939 | 0.929 | 0.864 | 0.875 | 1.000 | 3071 | 3808 |
| bm25@chunks-fixed | 49 | 0.347 | 0.490 | 0.551 | 0.541 | 0.414 | 0.438 | 0.633 | 4 | 6 |
| bm25@chunks-structure | 49 | 0.327 | 0.449 | 0.531 | 0.500 | 0.395 | 0.413 | 0.633 | 2 | 4 |
| dense@chunks-fixed | 49 | 0.449 | 0.673 | 0.796 | 0.786 | 0.555 | 0.603 | 0.878 | 327 | 393 |
| dense@chunks-structure | 49 | 0.531 | 0.735 | 0.775 | 0.765 | 0.632 | 0.657 | 0.816 | 345 | 484 |
| hybrid+rerank@chunks-structure~glm-4.7 | 49 | 0.694 | 0.796 | 0.796 | 0.775 | 0.731 | 0.736 | 0.857 | 2452 | 4849 |
| hybrid@chunks-fixed | 49 | 0.367 | 0.673 | 0.735 | 0.714 | 0.494 | 0.540 | 0.857 | 343 | 514 |
| hybrid@chunks-structure | 49 | 0.429 | 0.694 | 0.735 | 0.714 | 0.533 | 0.564 | 0.816 | 343 | 412 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 49 | 0.837 | 0.939 | 0.959 | 0.959 | 0.882 | 0.901 | 1.000 | 5110 | 8927 |

### field=labor

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 275 | 0.876 | 0.953 | 0.975 | 0.969 | 0.910 | 0.920 | 0.996 | 11259 | 21965 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 275 | 0.811 | 0.902 | 0.909 | 0.902 | 0.850 | 0.857 | 0.982 | 3004 | 3654 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 275 | 0.855 | 0.927 | 0.938 | 0.929 | 0.888 | 0.892 | 0.989 | 3138 | 4251 |
| bm25@chunks-fixed | 275 | 0.338 | 0.476 | 0.513 | 0.504 | 0.401 | 0.420 | 0.564 | 4 | 7 |
| bm25@chunks-structure | 275 | 0.342 | 0.487 | 0.509 | 0.502 | 0.407 | 0.423 | 0.571 | 2 | 4 |
| dense@chunks-fixed | 275 | 0.386 | 0.669 | 0.767 | 0.756 | 0.516 | 0.564 | 0.902 | 330 | 441 |
| dense@chunks-structure | 275 | 0.476 | 0.716 | 0.804 | 0.789 | 0.585 | 0.624 | 0.913 | 345 | 553 |
| hybrid+rerank@chunks-structure~glm-4.7 | 275 | 0.782 | 0.847 | 0.858 | 0.844 | 0.813 | 0.813 | 0.931 | 2093 | 4205 |
| hybrid@chunks-fixed | 275 | 0.338 | 0.596 | 0.716 | 0.704 | 0.464 | 0.507 | 0.866 | 348 | 584 |
| hybrid@chunks-structure | 275 | 0.393 | 0.640 | 0.756 | 0.738 | 0.507 | 0.552 | 0.847 | 344 | 567 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 275 | 0.873 | 0.946 | 0.967 | 0.962 | 0.908 | 0.916 | 0.996 | 5324 | 9649 |

### field=realestate

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 121 | 0.917 | 1.000 | 1.000 | 0.996 | 0.953 | 0.961 | 1.000 | 10454 | 22409 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 121 | 0.884 | 0.942 | 0.950 | 0.942 | 0.911 | 0.913 | 1.000 | 2986 | 3619 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 121 | 0.901 | 0.975 | 0.975 | 0.971 | 0.935 | 0.941 | 1.000 | 3126 | 3835 |
| bm25@chunks-fixed | 121 | 0.273 | 0.455 | 0.488 | 0.483 | 0.350 | 0.379 | 0.603 | 3 | 6 |
| bm25@chunks-structure | 121 | 0.265 | 0.446 | 0.504 | 0.492 | 0.351 | 0.382 | 0.603 | 2 | 3 |
| dense@chunks-fixed | 121 | 0.488 | 0.727 | 0.793 | 0.785 | 0.588 | 0.632 | 0.950 | 334 | 444 |
| dense@chunks-structure | 121 | 0.471 | 0.777 | 0.860 | 0.851 | 0.607 | 0.661 | 0.959 | 341 | 446 |
| hybrid+rerank@chunks-structure~glm-4.7 | 121 | 0.818 | 0.884 | 0.884 | 0.872 | 0.848 | 0.849 | 0.967 | 2086 | 3613 |
| hybrid@chunks-fixed | 121 | 0.355 | 0.645 | 0.760 | 0.752 | 0.478 | 0.538 | 0.893 | 352 | 521 |
| hybrid@chunks-structure | 121 | 0.339 | 0.678 | 0.777 | 0.764 | 0.485 | 0.542 | 0.884 | 346 | 490 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 121 | 0.917 | 0.984 | 0.984 | 0.979 | 0.946 | 0.952 | 1.000 | 5019 | 9214 |

### file_type=docx

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 51 | 0.843 | 0.922 | 0.922 | 0.922 | 0.882 | 0.890 | 0.980 | 12728 | 23638 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 51 | 0.804 | 0.882 | 0.902 | 0.902 | 0.837 | 0.853 | 1.000 | 3012 | 4032 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 51 | 0.863 | 0.941 | 0.941 | 0.941 | 0.897 | 0.907 | 0.980 | 3140 | 3631 |
| bm25@chunks-fixed | 51 | 0.294 | 0.471 | 0.529 | 0.529 | 0.370 | 0.405 | 0.608 | 4 | 6 |
| bm25@chunks-structure | 51 | 0.294 | 0.510 | 0.549 | 0.549 | 0.384 | 0.421 | 0.608 | 2 | 3 |
| dense@chunks-fixed | 51 | 0.275 | 0.549 | 0.686 | 0.674 | 0.400 | 0.460 | 0.843 | 332 | 444 |
| dense@chunks-structure | 51 | 0.353 | 0.647 | 0.765 | 0.765 | 0.508 | 0.566 | 0.902 | 346 | 532 |
| hybrid+rerank@chunks-structure~glm-4.7 | 51 | 0.784 | 0.863 | 0.882 | 0.882 | 0.826 | 0.840 | 0.961 | 1818 | 3339 |
| hybrid@chunks-fixed | 51 | 0.196 | 0.529 | 0.686 | 0.686 | 0.346 | 0.425 | 0.882 | 343 | 516 |
| hybrid@chunks-structure | 51 | 0.294 | 0.667 | 0.745 | 0.745 | 0.454 | 0.516 | 0.843 | 344 | 605 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 51 | 0.843 | 0.922 | 0.941 | 0.941 | 0.880 | 0.894 | 0.980 | 5411 | 9888 |

### file_type=docx+hwpx

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 5 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.959 | 1.000 | 12568 | 12945 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 5 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.896 | 1.000 | 3014 | 3131 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 5 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.934 | 1.000 | 3542 | 3742 |
| bm25@chunks-fixed | 5 | 0.200 | 0.400 | 0.400 | 0.300 | 0.318 | 0.261 | 0.600 | 3 | 4 |
| bm25@chunks-structure | 5 | 0.400 | 0.400 | 0.600 | 0.300 | 0.422 | 0.323 | 0.600 | 3 | 3 |
| dense@chunks-fixed | 5 | 0.600 | 1.000 | 1.000 | 1.000 | 0.767 | 0.780 | 1.000 | 324 | 381 |
| dense@chunks-structure | 5 | 0.400 | 1.000 | 1.000 | 0.800 | 0.633 | 0.528 | 1.000 | 327 | 352 |
| hybrid+rerank@chunks-structure~glm-4.7 | 5 | 0.800 | 1.000 | 1.000 | 0.700 | 0.850 | 0.673 | 1.000 | 2180 | 3320 |
| hybrid@chunks-fixed | 5 | 0.400 | 0.800 | 1.000 | 0.700 | 0.535 | 0.485 | 1.000 | 404 | 564 |
| hybrid@chunks-structure | 5 | 0.200 | 0.800 | 1.000 | 0.700 | 0.465 | 0.446 | 1.000 | 334 | 338 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 5 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.984 | 1.000 | 5603 | 5610 |

### file_type=docx+pdf

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 5 | 0.800 | 1.000 | 1.000 | 0.800 | 0.900 | 0.784 | 1.000 | 10993 | 12106 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 5 | 0.800 | 1.000 | 1.000 | 0.600 | 0.867 | 0.629 | 1.000 | 3096 | 3170 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 5 | 0.800 | 1.000 | 1.000 | 0.700 | 0.900 | 0.689 | 1.000 | 3363 | 3420 |
| bm25@chunks-fixed | 5 | 0.200 | 0.200 | 0.200 | 0.100 | 0.200 | 0.123 | 0.200 | 3 | 4 |
| bm25@chunks-structure | 5 | 0.200 | 0.200 | 0.200 | 0.100 | 0.200 | 0.123 | 0.200 | 2 | 3 |
| dense@chunks-fixed | 5 | 0.200 | 0.200 | 0.600 | 0.300 | 0.280 | 0.205 | 0.800 | 330 | 358 |
| dense@chunks-structure | 5 | 0.200 | 1.000 | 1.000 | 0.500 | 0.500 | 0.383 | 1.000 | 335 | 346 |
| hybrid+rerank@chunks-structure~glm-4.7 | 5 | 0.800 | 1.000 | 1.000 | 0.500 | 0.900 | 0.568 | 1.000 | 2153 | 3053 |
| hybrid@chunks-fixed | 5 | 0.200 | 0.400 | 0.400 | 0.200 | 0.285 | 0.184 | 0.800 | 355 | 364 |
| hybrid@chunks-structure | 5 | 0.200 | 0.600 | 1.000 | 0.500 | 0.360 | 0.311 | 1.000 | 344 | 348 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 5 | 0.800 | 1.000 | 1.000 | 0.800 | 0.900 | 0.784 | 1.000 | 5183 | 5371 |

### file_type=hwpx

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 58 | 0.879 | 0.966 | 0.983 | 0.983 | 0.920 | 0.935 | 1.000 | 12707 | 22799 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 58 | 0.793 | 0.914 | 0.914 | 0.914 | 0.841 | 0.859 | 0.983 | 3005 | 3619 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 58 | 0.879 | 0.966 | 0.966 | 0.966 | 0.918 | 0.930 | 1.000 | 3099 | 4290 |
| bm25@chunks-fixed | 58 | 0.345 | 0.500 | 0.534 | 0.534 | 0.411 | 0.441 | 0.586 | 3 | 7 |
| bm25@chunks-structure | 58 | 0.345 | 0.517 | 0.517 | 0.517 | 0.424 | 0.447 | 0.586 | 2 | 3 |
| dense@chunks-fixed | 58 | 0.362 | 0.655 | 0.724 | 0.724 | 0.487 | 0.541 | 0.897 | 331 | 419 |
| dense@chunks-structure | 58 | 0.483 | 0.759 | 0.810 | 0.810 | 0.592 | 0.644 | 0.897 | 343 | 518 |
| hybrid+rerank@chunks-structure~glm-4.7 | 58 | 0.793 | 0.845 | 0.845 | 0.845 | 0.815 | 0.822 | 0.914 | 2109 | 4488 |
| hybrid@chunks-fixed | 58 | 0.379 | 0.638 | 0.707 | 0.707 | 0.501 | 0.547 | 0.862 | 358 | 559 |
| hybrid@chunks-structure | 58 | 0.517 | 0.672 | 0.759 | 0.759 | 0.596 | 0.630 | 0.810 | 339 | 420 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 58 | 0.879 | 0.966 | 0.983 | 0.983 | 0.919 | 0.935 | 1.000 | 5434 | 10197 |

### file_type=hwpx+pdf

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 9 | 1.000 | 1.000 | 1.000 | 0.889 | 1.000 | 0.895 | 1.000 | 8660 | 22705 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 9 | 1.000 | 1.000 | 1.000 | 0.889 | 1.000 | 0.873 | 1.000 | 2955 | 3234 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 9 | 0.889 | 0.889 | 0.889 | 0.722 | 0.889 | 0.743 | 1.000 | 3081 | 3704 |
| bm25@chunks-fixed | 9 | 0.333 | 0.667 | 0.667 | 0.444 | 0.500 | 0.387 | 0.667 | 4 | 6 |
| bm25@chunks-structure | 9 | 0.667 | 0.667 | 0.667 | 0.500 | 0.667 | 0.463 | 0.667 | 3 | 4 |
| dense@chunks-fixed | 9 | 0.556 | 0.778 | 1.000 | 0.778 | 0.698 | 0.583 | 1.000 | 348 | 374 |
| dense@chunks-structure | 9 | 0.556 | 0.778 | 0.889 | 0.722 | 0.660 | 0.573 | 1.000 | 340 | 351 |
| hybrid+rerank@chunks-structure~glm-4.7 | 9 | 0.889 | 0.889 | 0.889 | 0.722 | 0.889 | 0.741 | 1.000 | 1607 | 3445 |
| hybrid@chunks-fixed | 9 | 0.667 | 0.889 | 0.889 | 0.667 | 0.768 | 0.560 | 1.000 | 367 | 446 |
| hybrid@chunks-structure | 9 | 0.556 | 0.778 | 0.889 | 0.611 | 0.685 | 0.551 | 0.889 | 328 | 364 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 9 | 1.000 | 1.000 | 1.000 | 0.889 | 1.000 | 0.866 | 1.000 | 5215 | 6194 |

### file_type=pdf

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 194 | 0.892 | 0.964 | 0.990 | 0.990 | 0.923 | 0.939 | 1.000 | 10836 | 21634 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 194 | 0.830 | 0.912 | 0.923 | 0.923 | 0.868 | 0.881 | 0.990 | 2947 | 3502 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 194 | 0.866 | 0.938 | 0.949 | 0.949 | 0.899 | 0.912 | 0.995 | 3134 | 4128 |
| bm25@chunks-fixed | 194 | 0.340 | 0.469 | 0.505 | 0.505 | 0.395 | 0.420 | 0.577 | 4 | 6 |
| bm25@chunks-structure | 194 | 0.320 | 0.469 | 0.505 | 0.505 | 0.389 | 0.416 | 0.588 | 2 | 4 |
| dense@chunks-fixed | 194 | 0.438 | 0.717 | 0.789 | 0.789 | 0.562 | 0.613 | 0.949 | 330 | 460 |
| dense@chunks-structure | 194 | 0.526 | 0.742 | 0.835 | 0.835 | 0.623 | 0.671 | 0.954 | 346 | 579 |
| hybrid+rerank@chunks-structure~glm-4.7 | 194 | 0.794 | 0.866 | 0.876 | 0.876 | 0.828 | 0.840 | 0.964 | 2165 | 3940 |
| hybrid@chunks-fixed | 194 | 0.356 | 0.629 | 0.753 | 0.753 | 0.483 | 0.542 | 0.902 | 347 | 537 |
| hybrid@chunks-structure | 194 | 0.366 | 0.660 | 0.778 | 0.778 | 0.497 | 0.559 | 0.902 | 348 | 541 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 194 | 0.892 | 0.954 | 0.974 | 0.974 | 0.922 | 0.935 | 1.000 | 5053 | 9086 |

### file_type=scan

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 74 | 0.905 | 1.000 | 1.000 | 1.000 | 0.940 | 0.955 | 1.000 | 11048 | 17907 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 74 | 0.865 | 0.919 | 0.919 | 0.919 | 0.888 | 0.896 | 0.973 | 3075 | 3626 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 74 | 0.865 | 0.932 | 0.946 | 0.946 | 0.896 | 0.908 | 0.987 | 3177 | 4022 |
| bm25@chunks-fixed | 74 | 0.270 | 0.446 | 0.473 | 0.473 | 0.353 | 0.382 | 0.554 | 3 | 6 |
| bm25@chunks-structure | 74 | 0.270 | 0.432 | 0.473 | 0.473 | 0.347 | 0.377 | 0.554 | 2 | 3 |
| dense@chunks-fixed | 74 | 0.486 | 0.730 | 0.811 | 0.811 | 0.592 | 0.641 | 0.892 | 332 | 414 |
| dense@chunks-structure | 74 | 0.432 | 0.716 | 0.797 | 0.797 | 0.562 | 0.615 | 0.878 | 345 | 414 |
| hybrid+rerank@chunks-structure~glm-4.7 | 74 | 0.784 | 0.824 | 0.824 | 0.824 | 0.802 | 0.808 | 0.878 | 2118 | 3422 |
| hybrid@chunks-fixed | 74 | 0.351 | 0.568 | 0.703 | 0.703 | 0.458 | 0.507 | 0.784 | 349 | 510 |
| hybrid@chunks-structure | 74 | 0.351 | 0.581 | 0.689 | 0.689 | 0.457 | 0.504 | 0.770 | 348 | 520 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 74 | 0.892 | 0.973 | 0.973 | 0.973 | 0.924 | 0.937 | 1.000 | 5132 | 9622 |

### kind=fact

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 340 | 0.888 | 0.971 | 0.982 | 0.982 | 0.923 | 0.937 | 0.997 | 11058 | 21965 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 340 | 0.844 | 0.923 | 0.932 | 0.932 | 0.880 | 0.893 | 0.988 | 3001 | 3626 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 340 | 0.874 | 0.950 | 0.959 | 0.959 | 0.909 | 0.921 | 0.991 | 3156 | 4191 |
| bm25@chunks-fixed | 340 | 0.327 | 0.476 | 0.515 | 0.515 | 0.391 | 0.419 | 0.582 | 3 | 6 |
| bm25@chunks-structure | 340 | 0.315 | 0.482 | 0.512 | 0.512 | 0.390 | 0.419 | 0.585 | 2 | 4 |
| dense@chunks-fixed | 340 | 0.438 | 0.721 | 0.800 | 0.798 | 0.561 | 0.615 | 0.926 | 331 | 444 |
| dense@chunks-structure | 340 | 0.494 | 0.744 | 0.838 | 0.838 | 0.607 | 0.660 | 0.932 | 346 | 541 |
| hybrid+rerank@chunks-structure~glm-4.7 | 340 | 0.791 | 0.859 | 0.868 | 0.868 | 0.824 | 0.835 | 0.935 | 2137 | 3851 |
| hybrid@chunks-fixed | 340 | 0.344 | 0.629 | 0.747 | 0.747 | 0.476 | 0.535 | 0.871 | 348 | 537 |
| hybrid@chunks-structure | 340 | 0.385 | 0.656 | 0.768 | 0.768 | 0.509 | 0.566 | 0.850 | 345 | 541 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 340 | 0.888 | 0.965 | 0.979 | 0.979 | 0.923 | 0.937 | 0.997 | 5109 | 9622 |

### kind=multi

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 19 | 0.947 | 1.000 | 1.000 | 0.895 | 0.974 | 0.883 | 1.000 | 10993 | 23826 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 19 | 0.947 | 1.000 | 1.000 | 0.842 | 0.965 | 0.815 | 1.000 | 2988 | 3332 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 19 | 0.895 | 0.947 | 0.947 | 0.789 | 0.921 | 0.779 | 1.000 | 3143 | 4020 |
| bm25@chunks-fixed | 19 | 0.263 | 0.474 | 0.474 | 0.316 | 0.373 | 0.284 | 0.526 | 4 | 6 |
| bm25@chunks-structure | 19 | 0.474 | 0.474 | 0.526 | 0.342 | 0.479 | 0.337 | 0.526 | 3 | 5 |
| dense@chunks-fixed | 19 | 0.474 | 0.684 | 0.895 | 0.711 | 0.606 | 0.535 | 0.947 | 330 | 393 |
| dense@chunks-structure | 19 | 0.421 | 0.895 | 0.947 | 0.684 | 0.611 | 0.511 | 1.000 | 340 | 359 |
| hybrid+rerank@chunks-structure~glm-4.7 | 19 | 0.842 | 0.947 | 0.947 | 0.658 | 0.882 | 0.678 | 1.000 | 1698 | 3687 |
| hybrid@chunks-fixed | 19 | 0.474 | 0.737 | 0.789 | 0.553 | 0.580 | 0.441 | 0.947 | 369 | 760 |
| hybrid@chunks-structure | 19 | 0.368 | 0.737 | 0.947 | 0.605 | 0.542 | 0.460 | 0.947 | 337 | 368 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 19 | 0.947 | 1.000 | 1.000 | 0.895 | 0.974 | 0.875 | 1.000 | 5250 | 6395 |

### kind=table

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 37 | 0.865 | 0.919 | 0.973 | 0.973 | 0.893 | 0.912 | 1.000 | 12257 | 16836 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 37 | 0.676 | 0.784 | 0.784 | 0.784 | 0.714 | 0.731 | 0.973 | 3013 | 3996 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 37 | 0.811 | 0.865 | 0.865 | 0.865 | 0.831 | 0.840 | 1.000 | 3008 | 3461 |
| bm25@chunks-fixed | 37 | 0.270 | 0.405 | 0.432 | 0.432 | 0.340 | 0.360 | 0.540 | 4 | 7 |
| bm25@chunks-structure | 37 | 0.270 | 0.405 | 0.460 | 0.460 | 0.342 | 0.369 | 0.568 | 2 | 4 |
| dense@chunks-fixed | 37 | 0.189 | 0.378 | 0.486 | 0.486 | 0.285 | 0.326 | 0.811 | 324 | 398 |
| dense@chunks-structure | 37 | 0.324 | 0.568 | 0.595 | 0.595 | 0.438 | 0.475 | 0.838 | 342 | 507 |
| hybrid+rerank@chunks-structure~glm-4.7 | 37 | 0.784 | 0.811 | 0.811 | 0.811 | 0.793 | 0.797 | 0.973 | 1744 | 3971 |
| hybrid@chunks-fixed | 37 | 0.270 | 0.378 | 0.540 | 0.540 | 0.340 | 0.378 | 0.865 | 341 | 559 |
| hybrid@chunks-structure | 37 | 0.297 | 0.568 | 0.622 | 0.622 | 0.400 | 0.441 | 0.892 | 344 | 385 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 37 | 0.838 | 0.865 | 0.892 | 0.892 | 0.856 | 0.865 | 1.000 | 5506 | 8838 |

### lang=en->en

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 90 | 0.867 | 0.989 | 0.989 | 0.989 | 0.911 | 0.930 | 1.000 | 10247 | 14069 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 90 | 0.889 | 0.944 | 0.944 | 0.944 | 0.917 | 0.924 | 1.000 | 3060 | 3572 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 90 | 0.867 | 0.956 | 0.956 | 0.956 | 0.906 | 0.918 | 1.000 | 3214 | 4259 |
| bm25@chunks-fixed | 90 | 0.600 | 0.800 | 0.833 | 0.833 | 0.684 | 0.719 | 0.978 | 4 | 6 |
| bm25@chunks-structure | 90 | 0.556 | 0.767 | 0.833 | 0.833 | 0.655 | 0.696 | 0.989 | 2 | 3 |
| dense@chunks-fixed | 90 | 0.611 | 0.844 | 0.889 | 0.889 | 0.716 | 0.758 | 0.989 | 329 | 438 |
| dense@chunks-structure | 90 | 0.689 | 0.900 | 0.933 | 0.933 | 0.779 | 0.814 | 0.978 | 349 | 541 |
| hybrid+rerank@chunks-structure~glm-4.7 | 90 | 0.867 | 0.956 | 0.956 | 0.956 | 0.904 | 0.917 | 1.000 | 2369 | 4331 |
| hybrid@chunks-fixed | 90 | 0.633 | 0.833 | 0.911 | 0.911 | 0.726 | 0.768 | 1.000 | 350 | 520 |
| hybrid@chunks-structure | 90 | 0.644 | 0.844 | 0.922 | 0.922 | 0.740 | 0.781 | 1.000 | 347 | 490 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 90 | 0.878 | 0.967 | 0.967 | 0.967 | 0.914 | 0.927 | 1.000 | 5105 | 8993 |

### lang=en->ko

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 94 | 0.862 | 0.925 | 0.947 | 0.936 | 0.895 | 0.896 | 0.989 | 11118 | 21965 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 94 | 0.692 | 0.819 | 0.819 | 0.798 | 0.742 | 0.745 | 0.957 | 3092 | 3870 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 94 | 0.798 | 0.872 | 0.883 | 0.872 | 0.830 | 0.831 | 0.968 | 3232 | 4020 |
| bm25@chunks-fixed | 94 | 0.011 | 0.011 | 0.021 | 0.021 | 0.012 | 0.014 | 0.021 | 3 | 5 |
| bm25@chunks-structure | 94 | 0.011 | 0.021 | 0.021 | 0.021 | 0.016 | 0.017 | 0.021 | 2 | 3 |
| dense@chunks-fixed | 94 | 0.192 | 0.436 | 0.596 | 0.575 | 0.310 | 0.354 | 0.777 | 333 | 446 |
| dense@chunks-structure | 94 | 0.192 | 0.532 | 0.617 | 0.585 | 0.340 | 0.387 | 0.787 | 345 | 502 |
| hybrid+rerank@chunks-structure~glm-4.7 | 94 | 0.575 | 0.617 | 0.628 | 0.596 | 0.596 | 0.579 | 0.777 | 1723 | 3687 |
| hybrid@chunks-fixed | 94 | 0.096 | 0.213 | 0.372 | 0.346 | 0.175 | 0.195 | 0.628 | 352 | 564 |
| hybrid@chunks-structure | 94 | 0.074 | 0.319 | 0.479 | 0.436 | 0.184 | 0.231 | 0.575 | 346 | 410 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 94 | 0.840 | 0.904 | 0.936 | 0.925 | 0.875 | 0.879 | 0.989 | 5429 | 9888 |

### lang=ko->en

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 72 | 0.944 | 0.958 | 1.000 | 1.000 | 0.953 | 0.964 | 1.000 | 11108 | 20459 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 72 | 0.847 | 0.917 | 0.931 | 0.931 | 0.876 | 0.890 | 1.000 | 2941 | 3284 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 72 | 0.917 | 0.944 | 0.958 | 0.958 | 0.929 | 0.936 | 1.000 | 3054 | 3794 |
| bm25@chunks-fixed | 72 | 0.014 | 0.014 | 0.014 | 0.014 | 0.014 | 0.014 | 0.014 | 4 | 6 |
| bm25@chunks-structure | 72 | 0.014 | 0.014 | 0.014 | 0.014 | 0.014 | 0.014 | 0.014 | 2 | 5 |
| dense@chunks-fixed | 72 | 0.458 | 0.722 | 0.792 | 0.792 | 0.576 | 0.624 | 0.958 | 334 | 418 |
| dense@chunks-structure | 72 | 0.542 | 0.764 | 0.875 | 0.875 | 0.641 | 0.695 | 0.986 | 342 | 582 |
| hybrid+rerank@chunks-structure~glm-4.7 | 72 | 0.806 | 0.819 | 0.833 | 0.833 | 0.815 | 0.819 | 0.972 | 1878 | 3075 |
| hybrid@chunks-fixed | 72 | 0.014 | 0.444 | 0.625 | 0.625 | 0.201 | 0.295 | 0.819 | 350 | 521 |
| hybrid@chunks-structure | 72 | 0.014 | 0.431 | 0.639 | 0.639 | 0.192 | 0.286 | 0.806 | 347 | 449 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 72 | 0.944 | 0.958 | 0.986 | 0.986 | 0.952 | 0.960 | 1.000 | 4860 | 8859 |

### lang=ko->ko

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 140 | 0.893 | 0.986 | 0.993 | 0.986 | 0.933 | 0.942 | 1.000 | 12227 | 24873 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 140 | 0.886 | 0.957 | 0.971 | 0.964 | 0.918 | 0.921 | 0.993 | 2975 | 3619 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 140 | 0.893 | 0.979 | 0.986 | 0.971 | 0.935 | 0.935 | 1.000 | 3079 | 4181 |
| bm25@chunks-fixed | 140 | 0.500 | 0.800 | 0.871 | 0.850 | 0.635 | 0.674 | 0.979 | 4 | 7 |
| bm25@chunks-structure | 140 | 0.529 | 0.829 | 0.879 | 0.854 | 0.664 | 0.694 | 0.986 | 2 | 4 |
| dense@chunks-fixed | 140 | 0.421 | 0.736 | 0.814 | 0.799 | 0.556 | 0.607 | 0.943 | 329 | 441 |
| dense@chunks-structure | 140 | 0.493 | 0.750 | 0.857 | 0.843 | 0.615 | 0.657 | 0.957 | 345 | 518 |
| hybrid+rerank@chunks-structure~glm-4.7 | 140 | 0.886 | 0.979 | 0.986 | 0.968 | 0.930 | 0.931 | 1.000 | 2260 | 3940 |
| hybrid@chunks-fixed | 140 | 0.493 | 0.821 | 0.907 | 0.893 | 0.636 | 0.684 | 0.986 | 347 | 593 |
| hybrid@chunks-structure | 140 | 0.593 | 0.864 | 0.914 | 0.896 | 0.719 | 0.748 | 0.986 | 343 | 596 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 140 | 0.893 | 0.986 | 0.993 | 0.986 | 0.935 | 0.942 | 1.000 | 5381 | 9982 |
