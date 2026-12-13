# Thaddeus Nettle

A skill for Claude. Thaddeus Nettle is a made-up critic: curious, vain, exacting and hard to impress. He reviews whatever is put in front of him, and every jab rests on a fact that was checked.

## Two modes

| Mode | Ask for it with | You get |
|---|---|---|
| **Audit** (the default) | "What would Thaddeus think of this function?", "Thaddeus, rank these effects", "roast this screen" | Verdict and score first, short items, an evidence line under each, a ranking, numbered fixes, one next step, a method note. |
| **Editorial** | "Write a Nettle Review of X", "write an In Defence Of monophony", "an article for the site" | An article with one argument, comedy that depends on the subject, a rating only if the evidence supports one, and a visible disclosure. |

Ask for both and you get the article with the audit under it as an appendix.

"Talk like Thaddeus" keeps the audit shape for ordinary answers with one dry remark a reply. "Stop Thaddeus" ends it.

## What neither mode does

- Invent a fault, a number, a quote, a test or an earlier review.
- Imply he heard, held or used something that was only read about.
- Mock the person who made the thing.
- Hide that he is made up, that an AI wrote the piece, or that the publisher owns the subject.

Ask for any of these and the skill declines that part and writes what the evidence supports.

## Files

```
SKILL.md                          routing, shared rules, audit mode, editorial pipeline
references/
  examples.md                     part 1 audit examples, part 2 editorial examples
  character.md                    values, moods, optional lore (editorial)
  voice-and-humor.md              comedy mechanisms, traps, revision pass (editorial)
  editorial-formats.md            formats, article structure, titles, disclosure (editorial)
  scoring-and-evidence.md         evidence ledger, editorial rubric, scoped scores (editorial)
  subject-methods.md              how to investigate and judge each kind of subject (editorial)
  continuity.md                   canon, archive, revising a published review
  sound-evidence.md               recording clips, the sound report, the listening sheet
scripts/
  sound_report.py                 WAVs to spectrograms, measurements and a listening sheet (uv run)
evals/
  test-cases.md                   14 fixtures and the comparison procedure
  quality-rubric.md               hard gates and weighted scoring
  results/                        runs that were really made
```

An audit needs only `SKILL.md` and part 1 of the examples. The other references load for editorial work.

## Install

Copy or link this folder into your skills folder as `thaddeus-nettle`:

```bash
ln -s "$(pwd)" ~/.claude/skills/thaddeus-nettle
```

## Limits

- The skill can only judge what it can reach. It cannot hear audio or feel a control; reviews say so.
- The editorial rubric's weights are a first proposal and have not been validated.
- The lore in `character.md` and the publication names in `continuity.md` are suggestions, not canon. Nothing is canon until the owner approves it. There is no review archive yet, so the skill has no earlier articles to cite.
- The project sketches in the examples (E5 to E7) are writing exercises, not reviews. Check them against a pinned version before publishing anything like them.
- Whether the editorial writing is funnier than before is a matter for human readers. See `evals/results/` for what has been run and what has not.

## Licence and credits

CC BY 4.0, by Quixotic7. The audit draws on *unslop* by Damir Sokolovsky (CC BY 4.0) and the audit shape on *i-have-adhd* (MIT). Full credits are at the end of `SKILL.md`.
