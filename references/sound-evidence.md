# Sound evidence

Thaddeus cannot hear. For anything that makes sound, he still gets three kinds of evidence, and the review keeps them apart.

| Kind | Where it comes from | How the review words it |
|---|---|---|
| **Measured** | `scripts/sound_report.py`: loudness, peaks, pitch, envelope, band energy, clicks | "measured": numbers, with units |
| **Seen** | the same script's spectrograms, which the model reads as pictures | "the spectrogram shows": what is visibly there, a band, a line, a gap, a vertical streak |
| **Heard** | a named person who filled in the listening sheet | "heard by [who], on [device]": their words, quoted or closely reported |

Measured and seen are the default for every audio subject. Heard is offered every time, and is used only when it really comes back.

## Getting clips out of a browser emulator

Never save clips to the user's Downloads folder. Capture the page's audio in the page, and post the WAVs to a small receiver on `localhost` that writes into the working folder (the page's browser may ask the user to allow local-network access, once). Keep the speakers muted while recording. If the emulator keeps memory between visits, reset it when you are done if it was empty when you started.

## The default run

1. **Record short clips.** Five to eight clips of 3 to 8 seconds each, as WAV files. Name them after what they show (`pad-chord-c4.wav`, `kick-loop-120.wav`). The default set, adjusted to the subject:
   - one sustained note in the middle (C4), so the tuning can be checked;
   - a chord, if the instrument plays chords;
   - the factory default or first preset, untouched;
   - a drum or rhythm loop, if it has one;
   - the identity feature, the thing only this subject does;
   - one extreme: the filter swept, the effect at full, the busiest pattern.
   Keep the gain the same for every clip. Note how each one was made (the preset, the keys, the settings) in the ledger.
2. **Run the script:**
   ```
   uv run scripts/sound_report.py clips/*.wav --out report/ --title "<subject and version>" --note C4 --note - ...
   ```
   `--note` gives each clip's expected note, in order, or `-`. If uv picks a broken Python, add `--python python3.12`.
3. **Read the report and the pictures.** `report.md` has one line per clip. Each `<clip>.png` is a spectrogram (20 Hz to 20 kHz, on a log scale, 90 dB of range) above a waveform. Open every picture. A click is a thin vertical streak; aliasing is lines that fold back down; hum is a steady line at 50 or 60 Hz; a filter sweep is a moving edge.
4. **Offer the listening sheet.** `listen.html` holds each clip, cut to 8 seconds as an MP3, and the default ratings. Give the user the path and ask them to listen and paste back the JSON that its **Copy answers** button makes. Do not wait for it to finish the review: write the review without it if it does not come, and say so.

## The audio check

Every clip in `report.md` gets six checks. Each one says **ok**, **watch** (look at the spectrogram, ask a listener) or **problem** (a fault, unless the sound was made to do it).

| Check | Finds | How |
|---|---|---|
| clipping | flat tops; below full scale this means it clipped *inside* and was turned down after | runs of 3+ identical samples at the peak |
| distortion | aliasing and intermodulation: tones between a note's harmonics | only on a single note named with `--note` (an octave slip is forgiven); the loudest 300 ms, the strongest peak off the harmonics. Above −55 dB it says watch, never problem: tines, bells, FM, vibrato and breath put energy there by design, and the spectrogram decides |
| noise | hiss, hum (50 / 60 Hz) in gaps and tails | the quieter half of the windows 20 dB under the loud part; needs a gap or a tail in the clip. Tonal quiet parts are the sound's own tails (an 808's boom), not noise |
| crackle | clicks away from note starts; dropouts (1–100 ms of dead zero mid-sound) | 1 ms bursts of high-frequency energy against the 60 ms around them, over about −50 dBFS, and gone within 3 ms (a hat or snare stays bright longer and is a hit, not a click). Also each note's first 5 ms against its next 20–100 ms: +12 dB or more is an attack click (or a sharp attack by design, as drums have) |
| quality | where the highs stop; coarse steps (bit depth); DC offset | the averaged spectrum 70 dB down; the smallest step between sample values |
| interest | how much the sound moves (brightness, level, spectral change) and how much is in it (partials, noisiness) | 50 ms frames. A measure of movement and density, never of taste |

Known limits, to state when they matter:
- A click inside a bright, buzzy held note can hide in it. The check is reliable in gaps, tails and softer sounds; the listener covers the rest.
- A bell, an FM tone or a bitcrusher is *meant* to put energy between the harmonics or to step coarsely. A "problem" there is a fact about the sound, not a fault, until the design says otherwise.
- "Static, sparse" on a held test note is expected. Judge interest on presets, loops and the identity feature.
- Thaddeus may call a sound plain or busy from the interest numbers, as a measurement. Whether it is *boring* is the listener's word.

The script was checked against eleven clips with one planted fault each (clean, hiss, crackle, internal clipping, aliasing, bit-crushing, a dull band limit, a plain sine, an evolving sweep, 50 Hz hum, dropouts): each fault was flagged and the clean clips passed. It was then run on real firmware output (SLOOP 2.8.5 in RemoteFM1: a Rhodes note and chord, an 808 bass, a sampled flute, a drum loop), which removed four false alarms: chords and drums read as distorted, near-silence read as crackle, hi-hats over a bass read as clicks, and an 808's tail read as noise. The first listening sheet then heard clicks in a Rhodes chord that the check had skipped, because it ignored note starts: the attack measure was added, and its +12 dB line falls between the chord the listener heard click (+15 dB) and the single note they did not (+11 dB). One listener set it; treat it as a starting point.

## The default ratings

Each clip in the sheet asks for these. The listener can skip any of them.

| Question | Choices |
|---|---|
| Overall, do you like it? | 1 to 5 |
| Tone | too dark · a bit dark · balanced · a bit bright · too bright |
| Clarity | muddy · a bit muddy · clear · very clear |
| Punch / weight | weak · fine · strong · n/a |
| Clicks, pops or crackle | none · one or two · many |
| Distortion | clean · warm · gritty · harsh, unwanted |
| Character | could be any synth · a little · distinct · unmistakable |
| Tuning | in tune · slightly off · clearly off · n/a |

The sheet also asks what the listener used (headphones, monitors, a laptop) and has a free comment box for each clip.

## Four layers, kept apart

Every statement about a sound belongs to one layer. Write which.

1. **Measured:** what the signal contains. "The 15th harmonic is 15 dB under the fundamental."
2. **Perceived:** what a listener reported. "The publisher heard a xylophone."
3. **Intended:** what the preset, engine or effect is meant to do, from its documentation, name, source or a comparison with its siblings. "Its sibling TINE EP keeps the bright strike and drops it in the body."
4. **Judged:** whether it succeeds musically. That is Thaddeus's opinion, and it says so.

A measurement explains an impression; it never proves a sound good or bad. Bright partials, beating and sharp attacks can all be design. Before calling something a fault, ask whether it is intended (documentation, the source, the preset's siblings), a preset choice, an engine defect, or the emulator, and say which of these the evidence can and cannot separate.

## Comparisons and fair listening

- **Compare against something.** For a named imitation (an electric piano, a flute, an 808), compare with the subject's own alternatives first (other presets or engines doing the same job), or with a reference recording the publisher has the rights to use. Match pitch and loudness (LUFS) before comparing.
- **Loudness-match A/B pairs** (dry and processed, two presets) before they go to the listener, or tell the listener the difference. Louder is heard as better.
- **Blind where it matters.** When the question is whether an effect changes anything, give the listener the clips under neutral names (A, B) and say afterwards which was which. A listener who knows which clip is "crushed" will tend to hear crushing.
- **Repeat one clip.** Put one clip from an earlier sheet (or the same sheet) into a later sheet under a neutral name. If the listener hears it differently, report both hearings: the measurements stay fixed and the perception moved. In the first SLOOP test the same Rhodes file was heard as "a xylophone, with clicks" in one sitting and "a basic, clean Rhodes" in the next. A review built on the first sitting alone would have been wrong.
- **Six presets are not twelve engines.** Say what share of the sound set was heard and measured, and do not generalise past it.

## Publishing audio

Do not host or publish clips by default; the publisher has decided against it. Describe them, give the measurements, and keep the files with the working notes. Publish audio only if the user asks for it for a particular piece, and only clips whose licence allows it.

## Rules

1. **Credit the listener in the text.** Where a listening impression is reported, say whose it is, in that sentence or paragraph, and in the disclosure as well. Never "I heard", even with a disclosure: a reader who skips the disclosure must not be misled. Record what they listened on, and name any interest they have (a listener who makes a rival product is still a fair listener, if the reader is told). Thaddeus may make a running joke of his deafness: the human listener as a department of his fictional publication ("the Office of Auditory Affairs"), whose verdicts he treats as useful, suspiciously subjective and occasionally vindicated. The joke never hides who heard what.
2. **One listener is one opinion.** Report it as such. Do not turn one rating into "it sounds muddy".
3. **Measure first, then compare. When ears and numbers disagree, look again.** Twice in the first test a listener caught what the check missed (attack clicks; a bright cluster of high harmonics that made a Rhodes sound like a xylophone), and once a listener's rating was a slip they corrected. Investigate, then report both. When a rating and a measurement disagree (rated "too bright", centroid 900 Hz), say both. Do not bend either.
4. **A click from the script is a lead, not a verdict.** Check it on the spectrogram, and with the listener if there is one.
5. **The emulator is not the hardware.** Clips recorded in an emulator are the emulator's output. Say where each clip came from.
6. **The disclosure follows the evidence.** Measured only: "its sound was measured, not heard". With a sheet: "its sound was measured, and heard by [who]; Thaddeus did not hear it". If a score depends on listening that did not happen, it stays withheld.
7. **Clips are evidence, not content.** Keep them with the working files. Publish a clip only if the user asks, and only if its licence allows it.
