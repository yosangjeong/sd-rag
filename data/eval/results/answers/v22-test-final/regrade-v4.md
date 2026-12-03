# Judge v4 grades re-read (2026-12-03)

Every answer judge v4 graded not correct (127 of 494) was re-read by Claude Code against the statute text, not blind: the judge's passage, the reference and the gold, and the corpus text where the passage was cut. A grade was changed only with the statute text that decides it (`regrade_v4.json`, one reason per item). Where the re-reader was unsure and had raised the grade to correct, the stricter partial is kept (8 items). 8 raised items drawn at random were checked again by hand: all 8 stand.

| Part | n | judge v4 (automatic, a floor) | after the re-read |
|---|---|---|---|
| generated + real | 475 | correct 75%, partial 17%, wrong 7%, no answer 1%, unparsed 0% | correct 88%, partial 7%, wrong 3%, no answer 1% |
| generated | 396 | correct 76%, partial 16%, wrong 7%, no answer 1%, unparsed 0% | correct 89%, partial 7%, wrong 3%, no answer 1% |
| real | 79 | correct 70%, partial 20%, wrong 8%, no answer 3% | correct 84%, partial 9%, wrong 5%, no answer 3% |
| supplement (apart) | 19 | correct 58%, partial 26%, wrong 16%, no answer 0% | correct 84%, partial 11%, wrong 5%, no answer 0% |

Changed: 83 of 127, none lowered: partial -> correct 60, wrong -> partial 9, wrong -> correct 7, wrong -> no_answer 4, unparsed -> correct 1, no_answer -> partial 1, no_answer -> correct 1.

Why the judge was wrong, most often: a true detail from a provision outside its passage marked as unsupported; a question asking for one case answered with another case from the same list; a reference narrower than, or not matching, the statute (references to fix: f0142, f0203, f0258, f0332, f0343, f0345, f0375, f0517, dolf-010).

Only the not-correct grades were re-read, as the checklist says; the 367 the judge called
correct were not, so a wrong "correct" there would stay. Read the two columns as a floor
(the judge alone) and a re-read that can only raise grades. The human check of 25 answers
drawn before scoring (`human-sheet.csv`) is the independent check.
