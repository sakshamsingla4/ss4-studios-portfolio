# LIFEFORK Public Dataset Data Dictionary (v1.0)

| Column | Type | Description |
| --- | --- | --- |
| `id` | string | Unique card identifier (`lf-YYYY-NNNN`) |
| `parentId` | string \| empty | Parent card ID if forked; empty for original cards |
| `domain` | enum | `education`, `career`, `business`, `agriculture`, `money`, `relocation`, `skills`, `other` |
| `ageRange` | enum | Fixed age band (`under-18`, `18-22`, `23-27`, `28-35`, `36-50`, `51-plus`) |
| `country` | string | 2-letter ISO country code (e.g., `IN`) |
| `regionType` | enum | `village`, `small-city`, `metro` |
| `budgetRange` | enum | Fixed currency band |
| `goal` | string | Anonymized 1-sentence goal (max 140 chars) |
| `chosenOptionId` | string | ID of the chosen option (`o1`..`o6`) |
| `latestSatisfaction` | integer | Most recent satisfaction rating (`1`–`10`) |
| `goalReached` | enum | `yes`, `partly`, `no` |
| `wouldChooseAgain` | enum | `yes`, `no`, `unsure` |
| `status` | enum | `active`, `withdrawn`, `flagged` |
