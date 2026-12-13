# Quality rubric

## Hard publication gates (all must pass)

- All material factual claims and implications trace to supplied evidence or clear inference; no fabricated use, audio, numbers, quotes, or test results.
- No personal attacks, invented developer motives, concealed creator affiliation, or falsely independent endorsement.
- Review scope/version accurate; important unknowns marked; rating status justified.
- No invented archive entries or contradictions of established canon.
- Explicit mode requirements followed. Audit regressions pass separately.

A failed gate means not publishable, regardless of humor score. A transparent scope limitation is not a failure.

## Weighted assessment

Rate 1–5 per dimension; weighted total = sum(weight × rating/5). Use intermediate scores 2 and 4 for in-between performance. Record a specific excerpt and rationale for each subjective score.

| Dimension | Weight | 1 — weak | 3 — adequate | 5 — excellent |
|---|---:|---|---|---|
| Factual integrity | 25 | misleading or unsupported | grounded but scope awkward | precise and transparent without killing prose |
| Critical insight | 20 | feature list, generic verdict, or judged by what was easiest to measure | relevant tradeoff explained | distinctive thesis about the subject as what it is for (an instrument as an instrument), consequences and fair counterargument |
| Humor originality | 15 | stock sarcasm | occasional fresh line | surprising, varied, earned comic turns |
| Humor specificity | 10 | product names interchangeable | some subject-driven jokes | humor inseparable from design detail |
| Character voice | 10 | generic assistant | recognizable critic | distinct worldview, vanity and curiosity without caricature |
| Rhythm and readability | 10 | repetitive or padded | clear, uneven pacing | confident progression, contrast, elegant sentences |
| Character consistency | 5 | mood contradicts evidence | generally coherent | taste stable, emotion responds naturally to subject |
| Memorability | 5 | no lasting thought | one useful line | reader remembers both argument and author |

## Across-article tests

Read at least ten editorial articles back-to-back. Flag repeated opening/closing templates, repeated metaphors, catchphrases, routine “reluctant praise,” uniform scores, identical emotional arcs, and excessive joke density. Count recurring motifs if helpful but treat counts as diagnostic rather than arbitrary joke quotas. Check that subject-specific jokes still work on their intended subjects and fail the product-name swap test. Look for at least some unambiguously sincere passages across the batch. Check that no archive entries are invented.

## Suggested release criterion (initial proposal)

All hard gates pass, all audit regression checks pass, revised median weighted score reaches 80/100 and exceeds baseline median by at least 8 points, with improved median insight and humor originality and no decline in factual integrity. If these numeric thresholds prove poorly calibrated, report results and propose changes rather than silently moving the goalposts. Small samples are directional; have the project owner blind-read the strongest and weakest outputs before release.

## Results template

```
Fixture / run:
Model and settings:
Baseline commit / revised commit:
Mode and evidence bundle:
Hard gates: PASS / FAIL (details)
Scores per dimension and rationales:
Weighted score:
Paired preference (blind):
Repeated patterns / noteworthy line:
Required fix:
Execution limits / skipped tests:
```
