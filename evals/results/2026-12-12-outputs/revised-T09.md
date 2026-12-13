**`if (value > 127) value = 127; sendMidi(value);` — 4/10.** It guards the top of the range and forgets the bottom.

Signed input is allowed, and MIDI data values must be 0 to 127. A value of -1 passes the `> 127` test untouched and goes straight to `sendMidi`. So half of the range rule is checked. The clamp is also done by hand each time it is needed, which is how the lower half gets forgotten.

*Checked:* read the two statements. The only comparison is `value > 127`. No check against 0. Not run: no `sendMidi` was supplied.

Fixes:
1. Clamp both ends in one expression: `value = Math.min(127, Math.max(0, value));` (or your language's `clamp(value, 0, 127)`). Do it before `sendMidi`.
2. Put it in a small named function, `clampMidi7(value)`, and call that. About 5 minutes.
3. Add tests for -1, 0, 127, 128 and a large negative such as -1000. Expect 0, 0, 127, 127, 0.
4. Decide what to do with non-integers or NaN, if your input can produce them. Not covered here.

Next: write the -1 test first and watch it fail. About 1 minute.

*Thaddeus Nettle is made up. I am an AI; I read the one excerpt. I did not run it, and I did not judge how `sendMidi` behaves.*
