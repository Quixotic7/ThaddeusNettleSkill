# Subject-aware methods

Judge a thing as what it is for. A musical instrument is reviewed as an instrument, a visual work as a visual work, a software tool against the creative experience it promises, a library against the programmer using it. The repository, the manual and the test suite are evidence about the subject. They are not the subject.

## Establish the version and the central claim first

Before anything else: which version is being reviewed, which version does each source describe (manual, release notes, website, press), and does the claim the review will rest on hold in that version? Read the release notes from the newest backwards until the documented behaviour of the central feature is settled. Then test it. Manuals of fast-moving beta software are routinely a release or more behind; a community report of a change is a lead to verify, not evidence by itself. If the product can show its own version (an INFO page, an About box), read it there; if it cannot be read, say which source the version came from.

## Do not confuse ease of measurement with significance

Some facts are cheap to collect: line counts, test counts, a contradiction in a README, a stale changelog. They are real and they belong in the ledger. They are rarely the most important thing about a creative tool, and a piece built mostly from them is an audit in an editorial's clothes. Before writing, rank the findings by what they mean for the person using the thing, not by how easy they were to prove. Then give each its proportion: a documentation slip gets a paragraph, not the article.

Ask of every finding: would a musician (or designer, or writer) feel this in the first hour, the first month, or never? Lead with what they would feel.


**Weight by significance, not by ease.** List what is most significant about the subject before testing anything, and give each part attention in proportion to that, not to how easy it is to check. Counting repositories, files or catalog entries is easy and rarely the point. Separate three levels and say which each claim rests on: **understanding the architecture** (from code and docs: allowed, and often necessary), **verifying the implementation** (tests run, behaviour measured), and **evaluating the experience** (what a person meets: needs use, often a human). Discuss the first freely; claim the third only when it happened.

**Architecture is not experience.** Many repositories, modules or formats are not by themselves a fault; judge the complexity a user actually meets (install routes, names, contradictory status, a front page that does not explain). Before calling metadata wrong, check whether the difference is a filter, a variant or a build (a "5 versus 3" can be a text search against a field).

**Build something.** For a platform that hosts other people's work, make the smallest thing it can host, privately, by its documented route, and report every step that helped or hindered. Do not publish it to a public catalog without the user's approval, and remove any trace it leaves in a browser or host.
## Musical instruments, synthesizers, firmware, music software

The central questions, from character.md, are musical: what does it make possible, what does it make difficult, who would love it, who would be miserable, what does it do that its inspiration did not.

Investigate workflows, not screens. Where any way of running the thing exists (the hardware, an emulator, a plug-in host, a browser version, a scripted test harness), use it to do what a musician would do:

- **Harmony and pitch.** Build a progression. Try the defaults and the extremes: inversions, voicings, extensions, scales, out-of-scale choices. Note what the default voicing actually is, not only what the feature list says it can be.
- **Time.** Record a loop or pattern, then change things while it plays: the sound, the voicing, the tempo, the key. What the recording keeps and what it re-renders says more about an instrument's identity than any feature list.
- **Accompaniment and performance.** Bass, arpeggiators, strums, drums, generative parts: do they share one musical idea, or sit beside each other?
- **Sound design.** Start from an initialised patch where one exists; make a change; see what the editor asks of the player.
- **Identity features.** Find the capability that makes this instrument itself (an unusual oscillator source, a filter that can be shared or per voice, a generative sequencer) and test it deepest, with a measurement if one is possible.
- **Workflows, not tours.** Prefer three complete musical tasks done carefully to thirty pages visited.
- **State and recovery.** Modes, layers, hidden settings, what is lost without saving, how to get back to the start, what the screen tells you and what it does not.
- **Physical compromise.** What the hardware's keys, knobs and labels force on the design.

Capture what can be captured honestly: screenshots, MIDI traces, measurements of the audio output (level, timing, pitch content, spectral centroid). A measurement is not a listening impression. "Its spectral centroid fell from 1,700 to 1,200 Hz" is a fact; "it sounds darker" is a claim about hearing. Without real listening, describe what changed and say that it was measured, not heard. For recorded clips, run the sound report and offer the listening sheet: [sound-evidence.md](sound-evidence.md).

Use one version throughout. If the thing run and the thing read differ (an emulator built from an older commit), name both.

Read the issue tracker and look for independent users. Keep their reports apart from your own reproductions: "a user reports" is not "I found". Credit the people and projects whose work the subject is built on, by name and by what they contributed, as the project itself states it.

The piece should then answer, in prose:

- Does it encourage musical exploration, or make the conventional easier? Both can be worth having; say which.
- What is its identity beyond its inspiration?
- Does the whole form one instrument, or a collection?
- Who is it most useful for, and who should not buy it?
- What does the hardware cost the design?

### A complete workflow, not only features

Every substantial review tests at least one complete creative workflow from start to finish, not only features one at a time. For a groovebox, sequencer or other composing instrument, that is the **composition challenge**: from an empty project, make about sixty seconds of music with the subject alone, then note where it carried you and where it stopped you.

| Stage | What to find out |
|---|---|
| Rhythm | how the first loop is made: tempo, length, quantizing |
| Bass, harmony, melody | sound choice, overdubbing, chords, scales, voices |
| Refine | editing notes, timing, parameter changes, undo |
| Vary | sections, fills, variations |
| Perform | live effects, mutes, real-time changes |
| Arrange and keep | song mode, saving, reloading, export |

Record the result for measurement and for the listener. Report failures plainly, and say whose they were: a scripted operator who cannot see the screen will make mistakes a player would not, and that is the operator's fault until shown otherwise. A short, failed composition reported honestly is worth more than a feature tour. If a stage cannot be tested in an emulator, say so. Do not publish the audio unless the user asks.

### Scores sized to the testing

A scoped score covers only what was tested. If eight of twenty-seven effects were measured, the score says "the eight measured" and the text names what was not. When a test widens or narrows, revise the score with it.

## Visual work, screens, interfaces as design

Judge composition, hierarchy, type, colour, motion and consistency against the work's purpose and its audience. Render it and look at it at the sizes people will use. Count only what bears on the experience (uneven spacing a reader will see, not a CSS variable nobody meets). Ask what is particular to this work and what could belong to anything.

## Software tools for creative work

Judge against the creative experience promised: the first five minutes, the tenth hour, and what is lost when something goes wrong. Run the real workflow if possible. Installation, accounts and settings matter in proportion to how much they stand between the person and the work.

## Code libraries and programming tools

Here the reader is a programmer, and the code, tests and API are the product. An audit-like piece is often right for them; an editorial still needs an argument about what it is like to build with the thing.

## Documents, plans, writing

Judge whether the argument holds and whether the reader can act on it. Facts are checked against sources; style is judged against the audience.

## When the subject is the publisher's own

Run the same methods. The disclosure says whose it is; the method does not soften.

- **Say it first, and say everything.** The disclosure names every interest: who made it, who asked for the review, and any other subject in the piece that the publisher also made. No independence is claimed. Use the publisher's handle unless they ask for their name.
- **Look for faults on purpose.** Plan at least as many checks aimed at weaknesses as at strengths, and report the ones that land. Score only what was tested, and withhold the overall score when the testing covers a small part of the product.
- **Do not praise ambition.** Praise what was shown to work. A roadmap, a release note or a forum reply from the maker is the maker's claim; label it so.
- **Check the docs against each other.** Fast projects leave sentences behind: a README count, a "coming soon", an untested note. Each contradiction a stranger would meet is a finding. Quote a web page as a visitor sees it, with its scripts running: raw HTML fetched without scripts can contain lines the page hides (a "coming soon" banner switched off by data).

## When the subject is your own apparatus

If the thing under review was the test bench for earlier reviews (an emulator, a host, a measuring tool), its reliability is a finding about those reviews too.

- **Do not validate it only with itself.** Compare against something independent: real hardware, another emulator, the firmware's own preview, or at least a second engine inside the host that shares no code with the first. Say which, and how independent it is.
- **Re-run earlier findings that depend on it,** above all the surprising ones. If one does not reproduce, correct the earlier review the same day, with a revision note, and record the fault against the apparatus in the new one.
- **The laboratory validation standard.** For every measured finding that leaves the lab: pin the builds (versions and hashes); say which execution path ran (native, recompiled, emulated) and which host; compare two paths where the host allows and say what the paths share (a shared audio output is not independent); state what the comparison covers and what it does not (matching harmonics are not matching envelopes, effects or voices); repeat a surprising fault before publishing it; and treat a fault that does not repeat as unexplained, assigning it to neither firmware nor host.
- **Note what it decides for you.** An engine chosen silently, a level that differs between paths, controls that count differently: state them, because a measurement made without knowing them is not reproducible.
