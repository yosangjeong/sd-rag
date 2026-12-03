
### all=all

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 475 | 0.882 | 0.966 | 0.985 | 0.981 | 0.918 | 0.930 | 0.998 | 11259 | 22705 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 475 | 0.827 | 0.914 | 0.926 | 0.920 | 0.865 | 0.874 | 0.987 | 3020 | 3654 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 475 | 0.851 | 0.930 | 0.941 | 0.935 | 0.886 | 0.894 | 0.994 | 3115 | 4020 |
| bm25@chunks-fixed | 475 | 0.305 | 0.476 | 0.535 | 0.528 | 0.382 | 0.412 | 0.629 | 3 | 6 |
| bm25@chunks-structure | 475 | 0.316 | 0.482 | 0.530 | 0.523 | 0.393 | 0.418 | 0.638 | 2 | 5 |
| dense@chunks-fixed | 475 | 0.394 | 0.669 | 0.764 | 0.756 | 0.518 | 0.568 | 0.924 | 329 | 446 |
| dense@chunks-structure | 475 | 0.446 | 0.728 | 0.808 | 0.798 | 0.570 | 0.617 | 0.930 | 340 | 528 |
| hybrid+rerank@chunks-structure~glm-4.7 | 475 | 0.787 | 0.861 | 0.870 | 0.858 | 0.821 | 0.825 | 0.952 | 1941 | 3754 |
| hybrid@chunks-fixed | 475 | 0.343 | 0.617 | 0.750 | 0.740 | 0.471 | 0.525 | 0.893 | 347 | 559 |
| hybrid@chunks-structure | 475 | 0.377 | 0.648 | 0.760 | 0.746 | 0.498 | 0.547 | 0.880 | 343 | 514 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 475 | 0.884 | 0.960 | 0.975 | 0.971 | 0.918 | 0.928 | 0.998 | 5183 | 9484 |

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
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 317 | 0.874 | 0.953 | 0.978 | 0.973 | 0.908 | 0.920 | 0.997 | 11518 | 22180 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 317 | 0.814 | 0.905 | 0.912 | 0.905 | 0.852 | 0.860 | 0.981 | 3006 | 3654 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 317 | 0.845 | 0.921 | 0.931 | 0.923 | 0.879 | 0.884 | 0.991 | 3107 | 4191 |
| bm25@chunks-fixed | 317 | 0.312 | 0.464 | 0.520 | 0.513 | 0.382 | 0.408 | 0.596 | 4 | 7 |
| bm25@chunks-structure | 317 | 0.331 | 0.479 | 0.520 | 0.514 | 0.399 | 0.420 | 0.609 | 2 | 6 |
| dense@chunks-fixed | 317 | 0.379 | 0.659 | 0.754 | 0.744 | 0.508 | 0.555 | 0.905 | 328 | 425 |
| dense@chunks-structure | 317 | 0.448 | 0.716 | 0.795 | 0.782 | 0.565 | 0.608 | 0.912 | 343 | 541 |
| hybrid+rerank@chunks-structure~glm-4.7 | 317 | 0.782 | 0.852 | 0.861 | 0.849 | 0.814 | 0.816 | 0.940 | 1910 | 3940 |
| hybrid@chunks-fixed | 317 | 0.334 | 0.596 | 0.732 | 0.721 | 0.463 | 0.511 | 0.880 | 348 | 579 |
| hybrid@chunks-structure | 317 | 0.388 | 0.637 | 0.754 | 0.738 | 0.502 | 0.548 | 0.864 | 342 | 520 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 317 | 0.874 | 0.950 | 0.969 | 0.964 | 0.908 | 0.917 | 0.997 | 5274 | 9370 |

### field=realestate

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 158 | 0.899 | 0.994 | 1.000 | 0.997 | 0.938 | 0.951 | 1.000 | 10655 | 23638 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 158 | 0.854 | 0.930 | 0.956 | 0.949 | 0.892 | 0.902 | 1.000 | 3051 | 3649 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 158 | 0.861 | 0.949 | 0.962 | 0.959 | 0.901 | 0.912 | 1.000 | 3117 | 3808 |
| bm25@chunks-fixed | 158 | 0.291 | 0.500 | 0.563 | 0.560 | 0.382 | 0.421 | 0.696 | 3 | 6 |
| bm25@chunks-structure | 158 | 0.285 | 0.487 | 0.551 | 0.541 | 0.380 | 0.415 | 0.696 | 2 | 3 |
| dense@chunks-fixed | 158 | 0.424 | 0.690 | 0.785 | 0.778 | 0.539 | 0.592 | 0.962 | 330 | 553 |
| dense@chunks-structure | 158 | 0.443 | 0.753 | 0.835 | 0.829 | 0.580 | 0.635 | 0.968 | 337 | 431 |
| hybrid+rerank@chunks-structure~glm-4.7 | 158 | 0.797 | 0.880 | 0.886 | 0.877 | 0.836 | 0.843 | 0.975 | 2036 | 3402 |
| hybrid@chunks-fixed | 158 | 0.361 | 0.658 | 0.785 | 0.778 | 0.489 | 0.552 | 0.918 | 346 | 520 |
| hybrid@chunks-structure | 158 | 0.354 | 0.671 | 0.772 | 0.763 | 0.491 | 0.547 | 0.911 | 344 | 448 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 158 | 0.905 | 0.981 | 0.987 | 0.984 | 0.938 | 0.948 | 1.000 | 5078 | 9622 |

### file_type=docx

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 55 | 0.855 | 0.927 | 0.927 | 0.927 | 0.890 | 0.898 | 0.982 | 12782 | 26418 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 55 | 0.818 | 0.891 | 0.909 | 0.909 | 0.849 | 0.864 | 1.000 | 2995 | 4032 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 55 | 0.836 | 0.909 | 0.909 | 0.909 | 0.868 | 0.878 | 0.982 | 3140 | 3631 |
| bm25@chunks-fixed | 55 | 0.291 | 0.473 | 0.527 | 0.527 | 0.366 | 0.400 | 0.636 | 4 | 6 |
| bm25@chunks-structure | 55 | 0.291 | 0.491 | 0.545 | 0.545 | 0.377 | 0.414 | 0.636 | 2 | 5 |
| dense@chunks-fixed | 55 | 0.273 | 0.527 | 0.673 | 0.662 | 0.391 | 0.450 | 0.855 | 330 | 444 |
| dense@chunks-structure | 55 | 0.345 | 0.636 | 0.746 | 0.746 | 0.495 | 0.551 | 0.909 | 346 | 532 |
| hybrid+rerank@chunks-structure~glm-4.7 | 55 | 0.764 | 0.836 | 0.855 | 0.855 | 0.803 | 0.816 | 0.964 | 1705 | 3339 |
| hybrid@chunks-fixed | 55 | 0.182 | 0.509 | 0.673 | 0.673 | 0.334 | 0.411 | 0.891 | 343 | 516 |
| hybrid@chunks-structure | 55 | 0.291 | 0.654 | 0.727 | 0.727 | 0.443 | 0.504 | 0.855 | 344 | 605 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 55 | 0.855 | 0.927 | 0.946 | 0.946 | 0.889 | 0.902 | 0.982 | 5361 | 9888 |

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
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 61 | 0.885 | 0.967 | 0.984 | 0.984 | 0.924 | 0.938 | 1.000 | 12878 | 24726 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 61 | 0.803 | 0.918 | 0.918 | 0.918 | 0.848 | 0.866 | 0.984 | 3002 | 3619 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 61 | 0.885 | 0.967 | 0.967 | 0.967 | 0.922 | 0.934 | 1.000 | 3077 | 4290 |
| bm25@chunks-fixed | 61 | 0.344 | 0.508 | 0.541 | 0.541 | 0.414 | 0.444 | 0.607 | 3 | 7 |
| bm25@chunks-structure | 61 | 0.344 | 0.525 | 0.525 | 0.525 | 0.429 | 0.452 | 0.607 | 2 | 4 |
| dense@chunks-fixed | 61 | 0.361 | 0.639 | 0.721 | 0.721 | 0.481 | 0.536 | 0.902 | 330 | 419 |
| dense@chunks-structure | 61 | 0.492 | 0.754 | 0.803 | 0.803 | 0.597 | 0.645 | 0.902 | 340 | 518 |
| hybrid+rerank@chunks-structure~glm-4.7 | 61 | 0.803 | 0.853 | 0.853 | 0.853 | 0.824 | 0.831 | 0.918 | 2093 | 4488 |
| hybrid@chunks-fixed | 61 | 0.393 | 0.639 | 0.721 | 0.721 | 0.511 | 0.558 | 0.869 | 356 | 559 |
| hybrid@chunks-structure | 61 | 0.525 | 0.689 | 0.770 | 0.770 | 0.603 | 0.638 | 0.820 | 339 | 420 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 61 | 0.885 | 0.967 | 0.984 | 0.984 | 0.923 | 0.938 | 1.000 | 5402 | 10197 |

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
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 253 | 0.877 | 0.961 | 0.992 | 0.992 | 0.914 | 0.932 | 1.000 | 11109 | 21476 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 253 | 0.822 | 0.913 | 0.925 | 0.925 | 0.863 | 0.878 | 0.988 | 3010 | 3638 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 253 | 0.842 | 0.925 | 0.941 | 0.941 | 0.878 | 0.894 | 0.996 | 3101 | 3937 |
| bm25@chunks-fixed | 253 | 0.304 | 0.463 | 0.541 | 0.541 | 0.377 | 0.414 | 0.644 | 3 | 6 |
| bm25@chunks-structure | 253 | 0.304 | 0.470 | 0.530 | 0.530 | 0.382 | 0.416 | 0.660 | 2 | 5 |
| dense@chunks-fixed | 253 | 0.399 | 0.684 | 0.767 | 0.767 | 0.528 | 0.582 | 0.949 | 328 | 462 |
| dense@chunks-structure | 253 | 0.463 | 0.731 | 0.814 | 0.814 | 0.577 | 0.631 | 0.949 | 340 | 541 |
| hybrid+rerank@chunks-structure~glm-4.7 | 253 | 0.787 | 0.870 | 0.881 | 0.881 | 0.825 | 0.839 | 0.972 | 1941 | 3691 |
| hybrid@chunks-fixed | 253 | 0.352 | 0.632 | 0.771 | 0.771 | 0.483 | 0.546 | 0.921 | 346 | 535 |
| hybrid@chunks-structure | 253 | 0.356 | 0.640 | 0.767 | 0.767 | 0.484 | 0.545 | 0.921 | 343 | 449 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 253 | 0.885 | 0.957 | 0.976 | 0.976 | 0.917 | 0.932 | 1.000 | 5046 | 9023 |

### file_type=scan

| system | n | span_hit@1 | span_hit@5 | span_hit@10 | span_recall@10 | span_mrr | span_ndcg10 | doc_hit@10 | p50 ms | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 87 | 0.897 | 1.000 | 1.000 | 1.000 | 0.933 | 0.950 | 1.000 | 10766 | 17907 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 87 | 0.839 | 0.908 | 0.931 | 0.931 | 0.874 | 0.888 | 0.977 | 3093 | 3626 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 87 | 0.851 | 0.931 | 0.943 | 0.943 | 0.887 | 0.901 | 0.989 | 3126 | 3876 |
| bm25@chunks-fixed | 87 | 0.299 | 0.494 | 0.529 | 0.529 | 0.387 | 0.421 | 0.621 | 3 | 6 |
| bm25@chunks-structure | 87 | 0.310 | 0.483 | 0.529 | 0.529 | 0.389 | 0.422 | 0.621 | 2 | 3 |
| dense@chunks-fixed | 87 | 0.460 | 0.736 | 0.816 | 0.816 | 0.576 | 0.630 | 0.908 | 332 | 418 |
| dense@chunks-structure | 87 | 0.437 | 0.724 | 0.805 | 0.805 | 0.567 | 0.621 | 0.897 | 340 | 413 |
| hybrid+rerank@chunks-structure~glm-4.7 | 87 | 0.782 | 0.839 | 0.839 | 0.839 | 0.808 | 0.816 | 0.897 | 2071 | 3184 |
| hybrid@chunks-fixed | 87 | 0.356 | 0.598 | 0.747 | 0.747 | 0.472 | 0.530 | 0.816 | 345 | 492 |
| hybrid@chunks-structure | 87 | 0.391 | 0.621 | 0.713 | 0.713 | 0.493 | 0.538 | 0.805 | 345 | 490 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 87 | 0.885 | 0.977 | 0.977 | 0.977 | 0.922 | 0.936 | 1.000 | 5231 | 9649 |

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
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 155 | 0.858 | 0.981 | 0.994 | 0.994 | 0.905 | 0.927 | 1.000 | 10728 | 17166 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 155 | 0.845 | 0.935 | 0.955 | 0.955 | 0.888 | 0.905 | 1.000 | 3191 | 3666 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 155 | 0.826 | 0.929 | 0.942 | 0.942 | 0.868 | 0.886 | 1.000 | 3107 | 4022 |
| bm25@chunks-fixed | 155 | 0.458 | 0.677 | 0.781 | 0.781 | 0.558 | 0.608 | 0.948 | 3 | 6 |
| bm25@chunks-structure | 155 | 0.458 | 0.664 | 0.761 | 0.761 | 0.557 | 0.604 | 0.968 | 2 | 4 |
| dense@chunks-fixed | 155 | 0.477 | 0.748 | 0.826 | 0.826 | 0.602 | 0.653 | 0.981 | 326 | 562 |
| dense@chunks-structure | 155 | 0.523 | 0.826 | 0.871 | 0.871 | 0.645 | 0.697 | 0.974 | 334 | 491 |
| hybrid+rerank@chunks-structure~glm-4.7 | 155 | 0.826 | 0.929 | 0.935 | 0.935 | 0.870 | 0.886 | 1.000 | 1907 | 3754 |
| hybrid@chunks-fixed | 155 | 0.510 | 0.768 | 0.903 | 0.903 | 0.630 | 0.693 | 1.000 | 344 | 516 |
| hybrid@chunks-structure | 155 | 0.529 | 0.755 | 0.852 | 0.852 | 0.633 | 0.680 | 0.994 | 341 | 410 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 155 | 0.884 | 0.974 | 0.981 | 0.981 | 0.921 | 0.936 | 1.000 | 5102 | 9150 |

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
| agent+pool+rerank+jur@chunks-structure~glm-4.7 | 154 | 0.890 | 0.981 | 0.994 | 0.987 | 0.929 | 0.939 | 1.000 | 12585 | 26418 |
| bilingual_union+rerank@chunks-fixed~glm-4.7 | 154 | 0.883 | 0.948 | 0.961 | 0.955 | 0.912 | 0.915 | 0.987 | 2962 | 3607 |
| bilingual_union+rerank@chunks-structure~glm-4.7 | 154 | 0.877 | 0.961 | 0.968 | 0.955 | 0.918 | 0.919 | 1.000 | 3066 | 3742 |
| bm25@chunks-fixed | 154 | 0.468 | 0.773 | 0.844 | 0.825 | 0.603 | 0.644 | 0.968 | 4 | 7 |
| bm25@chunks-structure | 154 | 0.500 | 0.799 | 0.851 | 0.828 | 0.635 | 0.665 | 0.974 | 3 | 7 |
| dense@chunks-fixed | 154 | 0.403 | 0.708 | 0.792 | 0.779 | 0.534 | 0.586 | 0.942 | 328 | 423 |
| dense@chunks-structure | 154 | 0.480 | 0.734 | 0.831 | 0.818 | 0.600 | 0.640 | 0.948 | 343 | 518 |
| hybrid+rerank@chunks-structure~glm-4.7 | 154 | 0.870 | 0.961 | 0.968 | 0.951 | 0.913 | 0.915 | 1.000 | 2134 | 3851 |
| hybrid@chunks-fixed | 154 | 0.480 | 0.792 | 0.883 | 0.870 | 0.619 | 0.666 | 0.981 | 347 | 584 |
| hybrid@chunks-structure | 154 | 0.578 | 0.844 | 0.896 | 0.880 | 0.698 | 0.729 | 0.987 | 340 | 590 |
| wide+rerank+jur@chunks-structure~glm-4.7 | 154 | 0.883 | 0.981 | 0.987 | 0.981 | 0.925 | 0.934 | 1.000 | 5393 | 9746 |
