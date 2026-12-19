# ZWNJ cleanup of the Kurdish Textbooks Corpus

This folder documents one change to the corpus: every **zero-width non-joiner (ZWNJ, U+200C)** in the 417 `.txt` files was removed or replaced by a space.
- **Base:** commit `eae59c7` (2024-02-09).
- **Rules:** decided together with a native Sorani speaker, who also reviewed the unclear cases by hand.
- **What else changed:** nothing. No other character was added, removed or changed, with one exception: in 24 hand-reviewed cases, a space was added after a conjunction و (see R3r below).

| | |
|---|---|
| ZWNJs before | 10,322, in 292 of 417 files |
| ZWNJs after | **0** |
| Removed | 2,963 |
| Replaced by a space | 7,359 |
| Extra spaces inserted after و (hand-reviewed) | 24 |
| Files changed | 292 `.txt` files; no other file is touched |
| Byte-order marks and CRLF line endings | unchanged in every file |

## Why

ZWNJ is invisible. Its only job is to stop a letter from joining the next one. The paper describing KTC (Abdulrahman, Hassani and Ahmadi 2019) says that ZWNJs were replaced during normalization. Even so, over 10,000 remain. They are spread very unevenly:

| Subject | ZWNJs |
|---|---|
| kurdish | 5,065 |
| theology | 3,446 |
| social-study | 650 |
| human-rights | 409 |
| geography | 273 |
| philosophy | 218 |
| history | 156 |
| others | under 50 each |

A single file, `kurdish/09s-ch18-2017.txt`, has 988. This unevenness points to particular source files or conversion runs, not to a spelling rule.

Where the ZWNJs were, before cleaning:

| Position | Count | Visible effect |
|---|---|---|
| Before و, after a letter that joins (`بانك<ZWNJ>و`) | 6,295 | yes: shows و apart, like a half-space |
| Word-final, before a space or line end (`هەندێ<ZWNJ> `) | 1,438 | none |
| After a letter that never joins (`باوەڕ<ZWNJ>و`) | 983 | none |
| Right after a space (` <ZWNJ>و`) | 980 | none |
| Next to punctuation or digits (`دەناسرێ<ZWNJ>،`, `أ<ZWNJ>-`) | 471 | none |
| Runs of 2 to 4 ZWNJs | 103 | none |
| Start of line, or next to a tatweel | 44 | none |
| Inside a word between two joining letters (`دەست<ZWNJ>سڕ`) | 8 | yes: splits the word |
| After ه (the standard heh + ZWNJ) | **0** | — |

None of these ZWNJs is required by standard Sorani spelling. Leaving them in has three costs:
- Exact-match search misses text that looks identical on screen.
- Tokenizers and n-gram counts depend on an invisible character.
- In about 6,300 places, the conjunction و is neither joined to the word before nor separated from it by a space.

## Rules

Each ZWNJ is judged by the characters right next to it on its own line. "Space" means a space or a tab. The rules are tried in this order:

| Rule | When | Action | Count |
|---|---|---|---|
| R1 | a space right before or after it, or at the start or end of a line | remove | 2,460 |
| R2 | next to و, where that و stands alone as the conjunction (followed by a space, punctuation or line end) | **replace by a space**: `بانك<ZWNJ>و دارایی` → `بانك و دارایی`; `باوەڕ<ZWNJ>و` → `باوەڕ و` | 7,221 |
| R3 | next to a و that is part of a longer word | remove, so the word joins: `هە<ZWNJ>وڵە` → `هەوڵە`, `و<ZWNJ>ەرگرتن` → `وەرگرتن` | 52 |
| R3r | R3 cases reviewed by hand, where the و is really the conjunction (`رستن<ZWNJ>وچنین`, `مەم<ZWNJ>وزین`) | space, as written by the reviewer: either `X وY` (9) or `X و Y`, with a space also added after و (24) | 33 |
| R4 | a single letter, used as a list label, followed by a dash: `ب<ZWNJ>-` | replace by a space: `ب -` | 71 |
| R5 | end of a word, right before `،` (125) or `.` (50) | remove: `دەناسرێ<ZWNJ>،` → `دەناسرێ،` | 175 |
| R6 | everything left: next to `)` `:` `؟` `(` or Latin letters, after non-joining letters, inside words, next to a tatweel | remove: `دەست<ZWNJ>سڕ` → `دەستسڕ`, `نیشتەجێ<ZWNJ>بوونی` → `نیشتەجێبوونی` | 207 |
| Runs | 48 runs of 2 to 4 ZWNJs are each treated as one ZWNJ and given the rules above. The other ZWNJs in each run are removed (55). | 34 runs next to a stand-alone و → space (`ڕێ<ZWNJ><ZWNJ>و` → `ڕێ و`); 11 runs next to a space or line edge → removed; 3 runs before `،` or `.` → removed | 103 |

Notes:
- **R3 was checked by hand because the rule is ambiguous.** In some cases و starts a word (`هەوڵە`). In others it is the conjunction attached to the next word (`سپى<ZWNJ>ونەوتى` → `سپى و نەوتى`). All 85 R3 cases were checked. The decisions are listed in [`r3_reviewed_decisions.csv`](r3_reviewed_decisions.csv).
- **The reviewer also suggested edits that do not involve ZWNJ.** Examples are `ناودڵ` → `ناو دڵ` and `شەهیدكراوەو` → `شەهیدكراوە و`. These were deliberately **not** applied, so this change stays a ZWNJ-only change.
- **R5 also matches 11 single-letter labels before `،` or `.`.** For example, `أ<ZWNJ>.` → `أ.`. These were removed, not spaced.

## Files

| File | What it is |
|---|---|
| [`apply_zwnj_cleanup.py`](apply_zwnj_cleanup.py) | The script. Run it from the repository root of an unmodified checkout at `eae59c7` to reproduce this change exactly. It needs no packages. With `--check`, it only counts. |
| [`zwnj_changes.csv`](zwnj_changes.csv) | One row per ZWNJ (10,322 rows): file, line, column (counted from 1, without the BOM), rule, detail, and about 25 characters of context before and after the change. Other ZWNJs in the same context are shown as `<ZWNJ>`. |
| [`r3_reviewed_decisions.csv`](r3_reviewed_decisions.csv) | The 57 R3 cases where the hand-review changed or confirmed the action, with the reviewer's text. |

## How it was checked

- **Reproducibility:** the script, run on a fresh copy of `eae59c7`, produces these 292 files and this log byte for byte.
- **Nothing else changed:** in every changed line, the text is identical before and after once ZWNJs and spaces are ignored.
- **ZWNJs and spaces add up:**
  - All 10,322 ZWNJs are gone.
  - Net new spaces = 7,383. That is 7,359 ZWNJs replaced by a space, plus the 24 spaces inserted after و.
- **File format unchanged:** byte-order marks and line-break counts are the same in all 292 files.

## Licence

The corpus is © 2019 Roshna Omer Abdulrahman and Hossein Hassani and is licensed under CC BY-NC-SA 4.0 (see `LICENSE`). This change and its documentation are contributed under the same licence.
