# Answer accuracy by slice (`v22-test-final`)

Share graded correct: judge v3 (reported) / judge v2 (stricter). "mixed": questions whose gold spans documents of more than one file type. On the test set every slice but "part" leaves the supplement out (reported apart).

## test set, by question language

| slice | n | correct (v3) | correct (v2) |
|---|---|---|---|
| en | 249 | 87% | 74% |
| ko | 226 | 86% | 72% |

## test set, by file type

| slice | n | correct (v3) | correct (v2) |
|---|---|---|---|
| docx | 55 | 78% | 69% |
| hwpx | 61 | 90% | 74% |
| mixed | 19 | 95% | 63% |
| pdf | 253 | 86% | 75% |
| scan | 87 | 91% | 72% |

## test set, by field

| slice | n | correct (v3) | correct (v2) |
|---|---|---|---|
| labor | 317 | 85% | 74% |
| realestate | 158 | 90% | 70% |

## test set, by part (generated / real / supplement)

| slice | n | correct (v3) | correct (v2) |
|---|---|---|---|
| generated | 396 | 87% | 73% |
| real | 79 | 85% | 73% |
| supplement | 19 | 84% | 68% |

## test set, by the two reference answers agree

| slice | n | correct (v3) | correct (v2) |
|---|---|---|---|
| agree | 347 | 88% | 76% |
| disagree | 49 | 78% | 51% |
