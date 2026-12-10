# D278 — A regular expression matches characters, never bytes

- **Date:** 2026-12-10
- **Status:** Delegated under D237 (mission-settled). Eric approved the
  direction the same day: "yes" to UTF mode always on for a `str` subject,
  then "yes" to retiring `u` with a rewrite and to an engine error no
  longer reading as "no match". He vetoes by revert.
- **Amends:** §15.8. **Follows from:** D274 and D276 (a `str` is UTF-8).

## Decision

Every pattern, a literal or one given to `Regex.compile`, is compiled to
match Unicode scalar values and to follow Unicode for `\w`, `\d`, `\s`,
`\b` and case-insensitive matching (PCRE2's `UTF` and `UCP`). The `u` flag
is retired: a literal that writes it is refused, `Regex.compile_flags`
returns an error for it, and `with fix-ceremony --apply` deletes it. A match
the engine abandons (a match or depth limit) panics. `(?a)` in a pattern is the ASCII
spelling. The step past an empty match is one character. A start offset
inside a character panics.

## What was wrong

Without `u` the engine matched bytes. On v0.16.1:

- `"naïve" =~ /na.ve/` did not match: `ï` is two bytes.
- `"naïve" =~ /\p{L}+/` panicked, "string slice inside a UTF-8
  character": the match ended inside `ï`, and `$0` could not be built from
  it under D274.
- `find_all`, `captures_all` and a `/g` walk stepped one byte past an empty
  match. In byte mode that visited the middle of a character; in character
  mode the engine refuses such an offset, and the refusal read as "no
  match", ending the walk early with no message.

A panic in safe code on ordinary text, and a wrong answer beside it.

## What the others do

Rust's `regex`, Python 3 on `str`, and Perl on character strings all match
characters and use Unicode classes by default. Go and JavaScript (without
`u`) match Unicode code points with ASCII `\d` and `\w`. None matches
bytes against a text string by default.

## Mission fit

**Law 1.** *Test: does this make the programmer state something the
compiler can establish, or something with no consequence?* It did: `u`
stated that the subject is UTF-8, which the type `str` already
establishes. With one meaning forced for where a character ends, the
compiler supplies it.

**Law 7.** *Test: did I make the success condition true by doing the
work, or by redefining it?* By doing the work: the byte-mode match was a
plausible wrong thing (a span that is not text), and an engine refusal
reported as "no match" was a silent one. Both are gone; the offset inside
a character now fails loudly.

**Law 9.** *Test: is this route still the unique way to say something, or
a habit?* `u` became a habit: a second spelling of the only meaning. It is
retired, and the rewrite carries existing code across.

## One judgment inside the delegation

Character boundaries are forced by D274. Unicode classes are not forced in
the same way: `\d` matching `٣` is a meaning, and ASCII-only is a
defensible one. Unicode was taken because the subject is Unicode text, the
direction approved said `u` becomes redundant (and `u` set both), and the
other choice leaves `\w+` stopping at the `ï` of `naïve`. The ASCII
meaning keeps a spelling, `(?a)`.

## What a panic costs

`Regex.replace` already panicked on an engine error; matching now agrees
with it. A program that must survive a pattern it did not write has no
`Result` to catch today. That is a library addition for when one is
wanted, not a reason to answer wrongly meanwhile.

## Prediction

Eric keeps it as landed.
