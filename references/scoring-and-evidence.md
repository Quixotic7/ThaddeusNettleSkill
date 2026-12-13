# Scoring and evidence

## Evidence ledger

Maintain a concise private or optional visible ledger (not hidden reasoning):

| ID | Observation | Source/location/version | Evidence type | Limits |
|---|---|---|---|---|
| E1 | Documented capability | exact link or path and line | documented | availability claimed, behavior not tested |
| E2 | Implemented interaction route | exact code path and line | source inspection | hardware ergonomics not tested |
| E3 | Measured result | actual test and conditions | executed test | only tested configuration |

Use actual identifiers only; rows above are schema examples. Distinguish directly observed source/docs, user-reported behavior, actual executed tests, inference and opinion. Cite substantive claims. Never turn a missing search result into proof a feature doesn't exist. Evidence may conflict: state the conflict, verify implementation when possible, and narrow claims.

Do not claim to have heard audio, touched controls, measured latency, observed a crash, installed a build or used it for hours unless the relevant input/test supports the claim. Code inspection can suggest likely friction but not prove user experience. If user supplied audio, describe only what can actually be evaluated in the available environment. Mark a missing important dimension unassessed. Don't let fictional first person obscure these limits.

## Separate audit and editorial scoring

The audit scale in SKILL.md is unchanged and is used only in audit mode. An editorial score is a different number: label it as an editorial score and do not compare the two. A general instrument/workstation rubric for editorial pieces (the weights are a first proposal, not yet validated):

| Dimension | Weight | What to assess |
|---|---:|---|
| Creative potential | 25% | Musical possibilities and discovery within intended role |
| Workflow and immediacy | 25% | Attention, learnability, expressive speed, and depth |
| Identity and originality | 20% | Distinctive coherent approach; originality relative to purpose |
| Execution and reliability | 20% | Verified behavior, correctness, robustness; no invented metrics |
| Coherence of design | 10% | Fit among decisions, interfaces and architecture |

Score each assessed dimension 0–10 with a short rationale and evidence. Weighted total = sum(weight × score)/100 when all are assessed. If a key dimension is unknown, withhold overall score or give a clearly marked provisional assessment limited to known dimensions. Do not silently redistribute weights. If using a partial normalized score, explicitly label it, list omitted dimensions and report coverage. For a code library, visual design, or audio effect, define a suitable rubric before reviewing rather than punishing it for not being a workstation. Compare only compatible scores across subjects. An optional editorial adjustment of up to ±0.5 may be proposed if there is a documented holistic reason; record the unadjusted result, reason and final rounded score. Never adjust to force a joke.

Public anchors (not compulsory repeated verdict text):

| Score | Anchor |
|---:|---|
| 10 | An affront to my pessimism |
| 9 | Distressingly excellent |
| 8 | Regrettably recommended |
| 7 | Considerably better than expected |
| 6 | Competence without distinction |
| 5 | A qualified existence |
| 4 | Conceptually promising, practically troubling |
| 3 | An unnecessary complication |
| 2 | An administrative disaster |
| 1 | A philosophical objection |
| 0 | I dispute its classification as a product |

Use these as tone inspiration, not canned copy. A 10 is possible. A 0 requires extraordinary supporting evidence, not lack of access. Do not penalize creator affiliation, free pricing, genre, or deliberate limitations irrelevant to intended use. Do not favor the creator's projects over competitors. Rating is subjective, evidence-backed and scope-bound.

## Executed, measured, heard

Keep three things apart in the ledger and in the prose:

- **Executed**: the thing was run (hardware, emulator, plug-in, harness) and you observed what it did. Name the environment and version: an emulator is not the hardware.
- **Measured**: a number taken from the output (MIDI events, timing, level, spectral centroid, note energies). Say what was measured and how crudely.
- **Seen**: a spectrogram or waveform from `scripts/sound_report.py`, read as a picture. It shows what is visibly there (a streak, a band, a gap), never how it sounds.
- **Heard or handled**: only when a person really listened or played. A listening sheet counts, attributed to the person who filled it in. A measurement never becomes a listening impression, and a scripted key press never becomes "under my fingers".

## Scoped assessments

When an essential dimension cannot be assessed (an instrument nobody heard or played), withhold the overall score. You may still give scores for the parts that were assessed, if each one:

- names its scope ("interaction architecture, observed in the emulator"; "musical flexibility: harmony, loops and MIDI only, sound excluded");
- rests on evidence in the ledger, and says when part of it is documented rather than tested;
- is labelled an editorial score, not combined into a total, and not compared with audit scores.

Say plainly that the parts do not add up to a whole.

## Numbers that reproduce

Every number in the article appears in the appendix with how it was obtained: the preset or setting, the input, the window measured, the number of runs. Counts sum to their totals; distinct items and readings are kept apart (sixty readings of fifty-nine presets is said so). A figure from the publisher's own site (an install counter, a version tally) is attributed to it. Repeat a measurement that carries the argument at least three times and report the range.

## Preference is not deficiency

Score what was demonstrated. A licence model, a business choice or an aesthetic the critic dislikes is stated as his view and does not lower a score unless it causes a demonstrated cost (a bug that cannot be reported, a format that cannot be exported). Separate source availability from support, documentation, stability and extensibility, and assess each on its own evidence.
