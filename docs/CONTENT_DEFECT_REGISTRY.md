# Content Defect Registry

Single consolidated registry of every content/code defect class ever found
in this project, across content authoring (`docs/content/**`), the
compiler (`scripts/compile_content.py`), the grading path
(`backend/app/api/router.py`, `backend/app/review/grading.py`), and the
Endless Practice engine (`backend/app/practice/service.py`). Built
2026-07-11 for the tiered review policy adopted the same day
(the project notes, commit `48cea58`) — a coordinator making a per-lane
full/sample/validator-only review-tier call should consult this file
first, not vibes.

**Sources mined**: the project notes (Footguns + phase entries), the full
`docs/BUILD_LOG.md` (10,426 lines, 2026-07-02 through 2026-07-10),
`docs/content/AUTHORING_GUIDE.md` (20 numbered rules, each traceable to
an incident), `review:`/`notes:` blocks across
`docs/content/{realizations,overlays,practice}/**/*.yaml`, and
`git log --oneline` on `master` (771 commits, ~149 fix/bug-named) with
`git show`/`git log -1 --format=%B` follow-up on ambiguous ones.

---

## Section 1: Bug-class catalog

Each entry: name; description; first found; instances/languages hit;
root cause; learner impact; prevention status; how to avoid.

### 1.1 First-listed-only multi-answer grading
**Description**: `canonical_response()` only ever compiled the FIRST
`accepted_answers` variant; `grade()` did single-value equality — every
accepted-answer list across fa/prs/es only accepted the first-listed
spelling variant.
**First found**: 2026-07-04, `docs/BUILD_LOG.md` line ~202 ("CRITICAL
FIX: multi-answer grading").
**Instances**: systemic, every multi-variant exercise authored before
the fix (fa/prs/es content of that date).
**Root cause**: compiler compiled a single value; backend had no
membership-check concept.
**Learner impact**: correct answers other than the first-listed variant
graded wrong.
**Prevention status**: AUTOMATED — `correct_response` now compiles to
`{"canonical", "accepted"}`; `backend/tests/test_multi_answer_grading.py`
+ `scripts/tests/test_compile_content.py` cover it.
**Avoid**: none needed — mechanism-level fix, not an authoring
discipline.

### 1.2 Multi-speaker dialogue blob breaks TTS ("choking" audio)
**Description**: dialogue teaching cards stored a whole exchange as one
`text_block` with embedded `"Name: ..."` labels and literal newlines;
TTS read speaker names aloud and stumbled on the raw newline.
**First found**: 2026-07-04 (the owner's own hands-on testing),
`docs/BUILD_LOG.md` ~line 250.
**Instances**: every dialogue card authored before Phase D2/D3
(2026-07-05); confirmed residual instances in fa unit02
(arrival/meet_mina/sara_name/ask_origin/pleased/pleased_and_enter) and
all of fa units 04/05 — single-turn so they don't trip the validator,
just read the name aloud.
**Root cause**: dialogue authored as one blob instead of one
`text_blocks` entry per speaker turn.
**Prevention status**: AUTOMATED for NEW cards — compiler now rejects
new dialogue cards using the old anti-pattern (Phase D2/D3,
2026-07-05). UNPREVENTED for existing pre-Phase-D2 cards not yet
migrated (the fa unit02/04/05 residual, the project notes "Known
limitations" closing paragraph) — compiler validator only blocks
new/edited cards, doesn't retroactively flag old ones.
**Avoid**: always author dialogue as one `text_blocks` entry per turn
with `target.speaker` set, never bake the name into `text`.

### 1.3 `listen_select`/`listen_type`/`listen_order` had no audio at all
**Description**: `media_asset_key` was compiled but never referenced by
the frontend — listening exercises showed an instruction with nothing
to play.
**First found**: 2026-07-04, root cause of the owner's "exercise 1 is
impossible" report.
**Instances**: every listening exercise, every shipped language, at
that date.
**Prevention status**: AUTOMATED — compiler stamps `audio_text`/
`audio_language_code`, frontend renders a "Tap to listen" `SpeakButton`
wired to live `/tts`.
**Avoid**: n/a, mechanism fix.

### 1.4 Exercise types shipped in content but never registered in the frontend
**Description**: `speak_response`, `listen_order`,
`dialogue_comprehension`, `speak_repeat`, `listen_select`, `listen_type`
— six types valid in the backend enum and used in shipped content but
absent from `ExerciseRenderer.tsx`'s switch, crashing the whole lesson
with "Unsupported exercise type."
**First found**: 2026-07-04, found by doing an exhaustive `comm` diff
after tripping over the 2nd and 3rd instance one at a time.
**Prevention status**: GUIDE-RULE / PROMPT-BAKED — the project notes footgun:
"Exercise-type registration must be checked exhaustively... after any
content or exercise-type change." No compiler-level or CI-level
automated check exists (UNPREVENTED at the tooling layer — this is a
manual-discipline rule, not a validator).
**Avoid**: `comm` diff every `type:` in `docs/content/realizations/`
against every `case` in `ExerciseRenderer.tsx` after any exercise-type
or content-type change.

### 1.5 Internal-jargon / snake_case tokens leaking into learner-facing text
**Description**: `null_subject`, `both_speakers`, `neither_speaker` and
similar internal tags shipped verbatim as `options`/`distractors`/
`correct_option` text.
**First found**: 2026-07-04 (Dari content), recurred 2026-07-04
(en-fa/en-prs unit01/02 dialogue-comprehension) and again as a
full-corpus sweep, commit `5da3874` ("Fix 12 internal-jargon leaks").
**Instances**: at least 3 documented rounds, ≥15 total instances across
en-fa/en-prs/Dari.
**Root cause**: authoring pattern reused across files copies internal
bookkeeping tags into learner-visible fields.
**Prevention status**: GUIDE-RULE (`AUTHORING_GUIDE.md` §4) +
PROMPT-BAKED sweep instruction in the project notes footguns ("grep
`docs/content/` periodically"). UNPREVENTED by any automated
validator — no compiler check exists for bare snake_case in
learner-facing fields.
**Avoid**: grep `docs/content/` for bare snake_case tokens in
`options`/`distractors`/`correct_option` after every content round.

### 1.6 `dialogue_response` built as multiple-choice but content is free-text
**Description**: component always had an empty `options` array in
practice (every shipped `dialogue_response` compiles to a free-text
`{canonical, accepted}` reply), so the "Respond" button stayed
permanently disabled.
**First found**: 2026-07-04, live browser playthrough.
**Prevention status**: AUTOMATED — rewritten to match `Translation.tsx`'s
free-text pattern. No recurrence risk (component-level fix).

### 1.7 `matching_pairs` answer-shape mismatch (frontend/backend/practice-engine)
**Description**: three independent instances of dict-vs-list shape
mismatch: (a) `MatchingPairs.tsx` submitted a flat `Record<left,right>`
while all hand-authored `accepted_answers` are `{left,right}[]`; (b)
`grade()`'s generic fallback had no shape canonicalization; (c) the
Endless Practice engine's `derive_answer()` independently produces a
FLAT dict for the same exercise type, rendered through the same
component/grade path.
**First found**: 2026-07-05, live browser-extension walkthrough
(`73dae0d`, `9c42e9f`, `28048ed`, and the backend half in a second
concurrent session).
**Instances**: every `matching_pairs` exercise in every course, both
lesson-authored and Endless-Practice-generated, at that date.
**Learner impact**: every matching_pairs exercise graded "Not quite"
regardless of correctness; wrong-answer hint rendered literal
`[object Object],[object Object]`.
**Prevention status**: AUTOMATED — `canonical_pairs()` in
`app/api/router.py` canonicalizes either shape into an
order-independent frozenset; `frontend/src/lib/formatAnswer.ts`
centralizes display; `backend/tests/test_matching_pairs_grading.py`
covers both shapes.
**Avoid**: whenever an exercise component's answer payload isn't
string/string[], verify what `accepted_answers` actually looks like in
real content AND what the Endless Practice engine independently
produces — don't infer the contract from one side only (this is the
general lesson the project notes draws from this incident).

### 1.8 `matching_pairs` content bug: overlay `left` text translated/mismatched vs. rendered `prompt.pairs`
**Description**: distinct from 1.7 (a shape bug) — this is a *content*
bug: the overlay's `accepted_answers[].left` was translated into the
source language (or otherwise didn't match) while the realization's
`prompt.pairs` (what the frontend actually renders and the learner
clicks) stayed in the displayed language, so `canonical_pairs()`
correctly canonicalizes shape but the sets never matched regardless of
learner input.
**First found**: systemically via `backend/tests/
test_content_answer_shapes.py` (added 2026-07-10) — 94 instances fixed
in one pass (`44765aa`), further instances found and fixed by
fresh-context reviews across nl-en units 25/31/38-58 and a2/25-27
(`c8ce1ae`, `d2ccb5e`, `476acc9`, `4d64abc`, `f9a912a`).
**Instances**: ≥94 confirmed fixed (nl-en/fa-en/prs-en X-en overlays,
en-nl overlays keying only a subset of displayed pairs, one YAML
boolean-coercion variant in en-fa b1 unit05); concentrated in the
X-en directions since they share the underlying English realization.
**Source conflict**: the project notes' "Known limitations" section
(written 2026-07-10, before `44765aa` and the nl-en fresh-context
reviews) states "~60 matching_pairs... ~6 more matching_pairs phrasing
mismatches" as still-open — that count is now STALE; `44765aa` alone
fixed 92 matching_pairs instances of the same class. **Re-run
`test_content_answer_shapes.py` against the full corpus before trusting
either count** — this registry cannot assert the current true-zero
state without that live re-run.
**Root cause**: overlay authoring reflexively translates every field
including `left`, without checking it must mirror what the realization
actually displays.
**Prevention status**: AUTOMATED detection (`test_content_answer_shapes.py`,
corpus-wide, ~12,627 parametrized cases) but NOT compiler-blocking —
the compiler's own `validate`/`compile` passes clean regardless. Fixes
are review-driven, not automatic. Effectively GUIDE-RULE (§16 density
guidance references correctness) + AUTOMATED-DETECTION-ONLY.
**Avoid**: overlay `accepted_answers` for `matching_pairs` must mirror
the realization's `prompt.pairs` verbatim on the `left` side (the
rendered text), never translate it.

### 1.9 `word_order`/`listen_order` string-vs-list shape mismatch (~84% of corpus)
**Description**: `WordOrder.tsx` always submits a list (tile-click
order); `canonical_response()` passes hand-authored `accepted_answers`
through unchanged, and 146/173 (~84%) of all word_order/listen_order
exercises corpus-wide are authored as a plain space-joined STRING.
`normalized()` returns a list for list input, a string for string
input — never equal regardless of tile order.
**First found**: 2026-07-07, real user report ("Hallo, met Omar" tiles
clicked in correct order still graded wrong), commit `ada1cdc`.
**Instances**: 146 of 173 word_order/listen_order exercises
corpus-wide at that date (an earlier 2026-07-06 investigation of the
same symptom concluded "could not reproduce" because it happened to
test one of the 24 already-working list-shaped exercises).
**Prevention status**: AUTOMATED — new `canonical_order_tokens()`
canonicalizes either shape before comparing.
**Avoid**: n/a going forward, mechanism fix; general lesson — check
grading against every shape `accepted_answers` is actually authored in
across the real corpus, not one example.

### 1.10 `word_order`/`listen_order` `accepted_answers` authored in scrambled (not sentence) order
**Description**: distinct from 1.9 — even where the list SHAPE is
correct, `accepted_answers` was sometimes authored in the same
scrambled order as the display `word_bank` instead of correct sentence
order. `word_order` grading is order-sensitive; the compiler only
checks the accepted tokens form the same MULTISET as `word_bank` (not
order), so this passes `validate`/`compile` clean.
**First found**: fresh-context review of en A2 units 30-34 + fa-en
overlays, commit `1bb596e` — 15 instances (3/unit across 5 units), all
graded wrong regardless of what the learner clicked.
**Prevention status**: UNPREVENTED at the compiler level — the
compiler's multiset check cannot distinguish this from a correct
answer; only caught by human fresh-context review or a corpus-wide
answer-execution test (not yet built for this specific ordering
check). Flag prominently — see Section 3.
**Avoid**: when authoring `accepted_answers` for word_order/listen_order,
always write the tokens in correct grammatical sentence order, never
copy the scrambled `word_bank` order.

### 1.11 RTL word-order tile assembly rendered left-to-right regardless of script
**Description**: `word_bank`/`pairs` tokens are plain arrays with no
per-item direction; `WordOrder.tsx`'s render container had no explicit
`dir` and didn't inherit direction from anywhere, so Farsi/Dari tiles
assembled visually LTR even though the underlying `chosen` click-order
array (and grading) was always correct.
**First found**: 2026-07-09, live the owner report.
**Prevention status**: AUTOMATED for this component — new
`answerDirectionForExercise()` helper applies `dir` to both word-bank
and answer-row containers. GUIDE-RULE (documented as a general lesson
for any FUTURE sequence-assembly UI): any new component rendering a
sequence of independently-clickable raw tokens needs an explicit `dir`
prop — not automatically checked for components not yet built.
**Avoid**: for any new tile/letter-bank UI, explicitly check/set `dir`
before shipping; don't assume the browser handles it.

### 1.12 YAML boolean coercion (`yes`/`no`/`true`/`false` unquoted)
**Description**: PyYAML silently coerces bare `yes`/`no`/`true`/`false`/
`on`/`off` to booleans.
**First found**: recurring — fa unit20 `right: yes` (`4f776bb`), prs B1
`title: Yes`/`gloss: yes` on vocabulary teaching items (`58a1248`),
also surfaced inside the 94-instance matching_pairs fix (`44765aa`).
**Instances**: ≥3 confirmed distinct instances across fa/prs, likely
undercounted (this class only surfaces when something downstream
chokes on the wrong type).
**Root cause**: compiler's boolean-coercion validator has a confirmed
gap — passes `compile_content.py` with 0 errors on `title`/`gloss`
fields of vocabulary teaching items specifically (found 2026-07-08),
then only caught later by the stricter Pydantic import schema or a
runtime grading failure.
**Prevention status**: PARTIALLY AUTOMATED — compiler validates some
fields; UNPREVENTED for the title/gloss-on-vocabulary-teaching-item gap
specifically (the project notes Footguns, explicit: "treat this as still
needing a manual grep/spot-check... not just a green compile_content.py
run"). See Section 3.
**Avoid**: always quote `"Yes"`/`"No"` etc. as YAML string values;
don't trust a green compiler run alone for title/gloss fields.

### 1.13 `content_key` uniqueness scoped globally instead of per-course
**Description**: fa-en/nl-en/prs-en all realize the same underlying
English content, so their `content_key` values are identical by
construction — a global unique DB index made the second course's
import 500 on collision.
**First found**: 2026-07-07, real `IntegrityError` importing nl-en into
a DB that already had prs-en.
**Prevention status**: AUTOMATED — migration `0015` rescoped the index
to `(course_id, content_key)`, matching `PracticeTemplate`'s existing
pattern. Standing rule in the project notes Footguns for any future
content_key-bearing table.

### 1.14 Endless Practice self-reference (word is both fixed anchor text and its own fillable candidate)
**Description**: a frame's literal text collides with one of its own
slot's real candidate values (e.g. "It's the [ordinal] of April" where
"april" was itself tagged as a candidate `ordinal_number`, producing
"Het is de april april").
**First found**: multiple instances across sessions — nl-en unit07
"sandwich", en-nl unit07 "market_quantity"/produce-quantity confusion,
"april"/`ordinal_number` (`6636194`).
**Prevention status**: AUTOMATED — `scripts/_practice_content_integrity_check.py`
(2026-07-07) reproduces the real `render_frame()`/`build_prompt()`
logic and checks all 157 practice files corpus-wide. Corpus-wide sweep
found 0 NEW instances beyond the already-known 2 as of 2026-07-06, and
1 more (en-prs a1_unit15, a dead-anchor variant not self-reference) on
2026-07-07 — the checker itself is a durable tool, kept as a permanent
validator.
**Avoid**: n/a going forward for checked packs; run the checker after
any new practice-pack authoring round.

### 1.15 Endless Practice dead anchor (template's `lesson_content_key` resolves to a lesson introducing zero vocabulary)
**Description**: a practice template anchored to a pure reading/review
lesson with `introduced_tokens` summing to zero can never actually
resolve at runtime.
**First found**: fa-en unit23 (ad hoc catch during authoring), then
en-prs a1_unit15 `person_name_pair.001` via the dedicated
`_practice_content_integrity_check.py` sweep, 2026-07-07.
**Prevention status**: AUTOMATED — same checker as 1.14, both bug
classes covered by one tool, run corpus-wide (157 files/2056
templates) 0/1 found respectively.

### 1.16 `fill_in_blank` ambiguous open-vocabulary slot (no disambiguating context)
**Description**: an open-vocabulary slot (colors, names, weekdays,
occupations...) embedded in a fixed-text frame with no other anchor is
structurally unable to tell the learner which pool member is correct,
because `_material()` scopes the candidate pool to every lexeme from
every completed lesson, not just the template's own anchor lesson.
**First found**: 2026-07-06, corpus-wide audit
(`scripts/_fill_in_blank_ambiguity_check.py`) triggered by a live
en-nl user report of an unanswerable exercise.
**Instances**: 251 single-slot templates flagged out of 276 total
fill_in_blank templates project-wide (en-fa 17, fa-en 52, en-prs 29,
prs-en 52, en-nl 47, nl-en 54), plus 6 multi-slot templates needing
human read. 229/251 had a safe sibling exercise already covering the
vocabulary (mechanical-removal-safe); 22 had no sibling (need real
authoring). 43 fixed same night in untouched files; remainder deferred
to lanes under active concurrent edit at audit time — **status of the
remaining ~180 as of this writing is not independently re-verified by
this registry**; a follow-up sweep in `c963e03`/`5c0b527` closed at
least the en-prs `condition_word` instance.
**Prevention status**: AUTOMATED DETECTION
(`_fill_in_blank_ambiguity_check.py`, permanent tool,
`AUTHORING_GUIDE.md` §17 references it) but fixes are manual/review-
driven per instance, not auto-applied except the mechanical-removal
subset.
**Avoid**: run `_fill_in_blank_ambiguity_check.py` after authoring any
new fill_in_blank template; if flagged with no sibling, either add
real disambiguating context or narrow the pool.

### 1.17 `fill_in_blank` true-synonym slot pools (all pool members equally correct)
**Description**: narrower than 1.16 — real surrounding context DOES
survive masking, but every candidate in the slot's pool is a true
register/stress synonym of the others (je/jij, alsjeblieft/alstublieft,
mijn/je/jouw) with nothing in the frame able to prefer one; only ONE
was ever marked correct by the sampler.
**First found**: 2026-07-06, same audit as 1.16, 4 confirmed instances
(en-nl unit01/05/06).
**Prevention status**: AUTOMATED mechanism (opt-in
`interchangeable: true` flag on `answer_derivation`, computes every
still-matching lexeme into a multi-answer `{canonical, accepted}`
shape) + GUIDE-RULE `AUTHORING_GUIDE.md` §17. Detection is via the same
`_fill_in_blank_ambiguity_check.py` tool as 1.16, but distinguishing
"true synonym, use `interchangeable: true`" from "different word, needs
real narrowing" (1.16) is a HUMAN judgment call, not automated.
**Avoid**: when a flagged slot's candidates are true synonyms with no
possible disambiguation, use `interchangeable: true` rather than
picking one arbitrarily as correct.

### 1.18 Cross-course-level (A1/A2) candidate-pool reuse breaks candidate-floor exercise types
**Description**: `multiple_choice`/`listen_select` need ≥3 distinct
candidates; reusing an already-classified tag across the A1/A2 course
boundary (two separately-scoped `Course` rows at runtime) silently
undercounts real candidates for the new course level, since the
classification list is combined across both levels but runtime scoping
is per-course.
**First found**: 2026-07-07, dedicated audit after a methodology
concern was raised about the "tag-reuse depth technique."
**Instances**: 25 real violations across 9 files (nl-en a2_unit25/26,
fa-en/prs-en a2_unit25-28 — mirrored since they share underlying
English content).
**Prevention status**: GUIDE-RULE (`AUTHORING_GUIDE.md` §18, added
2026-07-07) — no automated per-authoring-time check exists; the audit
script (`_practice_slot_check.py` extended with the `level` filter) is
a detection tool, must be run manually, not wired into
`compile_content.py`'s own validate/compile path.
**Avoid**: filter `iter_specs()`'s own `level` field before deciding to
use `multiple_choice`/`listen_select` across a course-level boundary;
`word_order`/`translation` have no candidate floor and are always safe.

### 1.19 `matching_pairs` needs real scale (a handful to a dozen pairs, not 2-3)
**Description**: guide rule (§16) — thin matching_pairs pools make the
exercise trivial/guessable.
**First found**: established as a rule after repeated review findings;
concrete violation counts: 29 §16 violations found across the shared
English A1/A2 realization (`5d412a2` fixed 23/29, follow-up commits
closed the rest), plus 9 unplayable zero-pairs matching_pairs
exercises found separately (`194b3a2`).
**Prevention status**: GUIDE-RULE (`AUTHORING_GUIDE.md` §16). No
automated validator enforces a minimum pair count at compile time —
UNPREVENTED at the tooling layer.

### 1.20 Wrong/contradictory `media_asset_key` (audio references a different clip than the exercise tests)
**Description**: an exercise's `media_asset_key` pointed at a
completely different lesson's audio clip, or a bare vocabulary word
list instead of the sentence actually being tested.
**First found**: 2026-07-06, cross-language content-integrity sweep,
bug class 3 of 5. 2 real instances found and fixed (nl unit22, en
unit21) via a purpose-built comparison script; ~30 other candidates
were false positives after refining to word-level comparison.
**Prevention status**: UNPREVENTED as a standing automated check — the
comparison script used was ad hoc for that one sweep, not integrated
as a permanent validator (`_practice_content_integrity_check.py` and
siblings don't cover this class). See Section 3.
**Avoid**: when authoring/reviewing any exercise with `media_asset_key`,
confirm the referenced clip's declared transcript actually contains
the `tested_text`, not just that a key exists.

### 1.21 `accepted_answers` missing natural multi-clause phrasing variants
**Description**: a natural sentence has multiple valid punctuation/
conjunction joins (e.g. "[reply]. And you?" vs. "[reply], and you?")
but only one was authored.
**First found**: 2026-07-06, cross-language sweep, bug class 4 of 5 —
~28 candidates found by script, 9 highest-confidence fixed same night
(fa-en/prs-en/nl-en/en-fr/en-es unit01, en-nl unit09/10/12/13).
**Prevention status**: GUIDE-RULE (`AUTHORING_GUIDE.md` §12). No
automated validator — detection was a one-off script, not a permanent
tool. ~19 lower-confidence candidates (mostly open-ended prompts) left
untriaged.
**Avoid**: when authoring a tag-question or multi-clause reply pattern,
author every natural punctuation/conjunction join as a listed variant,
not just one.

### 1.22 `listen_select` distractor is something the tested speaker actually says elsewhere in the same dialogue audio
**Description**: a listening distractor drawn from another line of the
same multi-turn dialogue audio, spoken by the SAME tested speaker,
makes both options technically correct — genuinely unanswerable
regardless of what the learner picks.
**First found**: regression confirmed 2026-07-09 (a 2026-07-0x audit
had already fixed this once, class regressed under overnight-pace
authoring). nl units 44-50: 6 of 15 such exercises (40%) were
unanswerable; commit `148240e` fixed those 6; 3 more borderline
"assembled from separate turns" cases in nl unit42/49/50 lesson04 left
as defensible-but-fragile. Also found: 29 more unanswerable
`listen_select` + 1 truncated `listen_order` answer (`8a0b948`, "external reviewer
plan W6"), and 17 more unanswerable `dialogue_comprehension` in
en-de/de-en (`f622d7f`).
**Instances**: ≥52 confirmed fixed across multiple rounds; this is a
CONFIRMED-RECURRING class, not a one-off.
**Prevention status**: UNPREVENTED — explicitly flagged in the project notes
Footguns as "not yet enforced by the compiler... or the authoring
guide." **This is a top-priority automation gap** (Section 3).
**Avoid**: a listening distractor must be something NOT said by the
tested speaker anywhere in that audio, full stop — verify explicitly
when authoring/reviewing any `listen_select`/`dialogue_response` built
from multi-turn dialogue audio.

### 1.23 Apostrophe-elision defeats the compiler's untaught-vocabulary tokenizer (validator-gaming risk)
**Description**: `TOKEN_RE = [\w‌]+` splits on apostrophes ("J'ai" →
`{"j","ai"}`), and `validate_untaught_vocabulary` resets its `taught`
set per (realization, overlay) file pair, not across units — so a
genuinely-required elided subject like "J'" can appear "untaught" even
when correctly used, tempting an author to delete it from the answer
(making the sentence ungrammatical) rather than declare it taught.
**First found**: 2026-07-06, French unit03 — exactly this: "J'ai deux
sœurs" had its "J'" deleted from `word_bank`/`correct_response`
entirely, leaving the ungrammatical "ai deux sœurs" as the only correct
answer.
**Instances**: 1 real user-facing instance (fr unit03) + 13 cosmetic-
only instances (dropped "J'" in internal `tested_text` only, not in
learner-facing fields) across fr unit02/03. No other language showed
this exact apostrophe-elision failure mode in the same sweep.
**Prevention status**: UNPREVENTED at the tokenizer level — the
compiler's tokenizer gap itself was not fixed, only the one real
instance's content. Related to 1.24 (Devanagari) — same tokenizer
class of bug, different scripts.
**Avoid**: never delete a token to make an "untaught vocabulary" error
go away — add it to `introduced_tokens` instead, and check whether the
apparent gap is a real teaching gap or a tokenizer artifact.

### 1.24 Devanagari tokenizer fragmentation (compiler doesn't cleanly match combining vowel signs/virama)
**Description**: `[\w‌]+` can fragment a Devanagari word into a shorter
substring (e.g. "नया" → "नय"), applied lossily to both
`introduced_tokens` and `tested_text` — an infinitive doesn't
automatically cover its own inflected surface forms, and "already
taught" status doesn't reliably carry across files.
**First found**: 2026-07-10, authoring Hindi A2 content.
**Prevention status**: UNPREVENTED — explicitly flagged in the project notes
"Known limitations," drafting tool B's lane
(`scripts/compile_content.py`), not yet fixed. Same tokenizer bug
family as 1.23.
**Avoid**: budget extra validation-fix iterations for Hindi/Devanagari
content; explicitly re-declare tested surface forms rather than assume
coverage carries over.

### 1.25 Case-sensitivity never modeled in grading (German Sie/sie)
**Description**: `normalized()`/`_normalize()` unconditionally
`.casefold()`s every string; German's formal "Sie" vs. lowercase "sie"
("she"/"they") is a real grammatical distinction with no equivalent in
nl/en/fa/prs content, making it ungradeable under always-casefold
comparison.
**First found**: 2026-07-07, the content lane authoring German
correctly deferred teaching this contrast rather than ship an
ungradeable exercise, and flagged it.
**Prevention status**: AUTOMATED for hand-authored `Exercise`s — new
`case_sensitive: bool` flag (sibling of `orthography_strict`), hard-
blocks a case-only mismatch to `incorrect` rather than letting it fall
into the distance-1 "almost" typo-tolerance path. NOT wired into
Endless Practice's generated `PracticeItem`s — `PracticeTemplate` rows
have no per-template metadata slot analogous to `Exercise.feedback`,
and no German Endless Practice content exists yet. Gap is
acknowledged/scoped-out, not accidental — still UNPREVENTED for any
future German (or other case-sensitive-grammar language) Endless
Practice content.
**Avoid**: for any future case-sensitive grammatical distinction in
Endless Practice content, a new mechanism will be needed first — flag
before authoring, don't assume the Exercise-level flag covers it.

### 1.26 Corpus-wide answer-shape regression test: 227 pre-existing content bugs found in one sweep
**Description**: `backend/tests/test_content_answer_shapes.py` (added
2026-07-10) grades every compiled exercise in the real corpus through
the actual `grade()` path with the exact payload shape the real
frontend component submits — a meta-finding: this class of bug
(shape/answerability mismatches) had never been checked exhaustively
before.
**Findings breakdown** (as first measured, 2026-07-10; **see 1.8's
staleness note — 94+ of the matching_pairs subset were already fixed
by `44765aa` and later fresh-context reviews; the en-hi figure below is
NOT independently confirmed still-open by this registry**):
- **159 in en-hi** — see 1.27, a single systemic bug, hi units 3-19.
- **~60 `matching_pairs`** missing correct_response entries
  (concentrated en-nl units 2-10/22/23, duplicated once each across
  nl-en/fa-en/prs-en units 30-58) — subset of 1.8.
- **~6 more `matching_pairs`** phrasing mismatches — subset of 1.8.
- **1 `en-fa` `grammar_check`** submitting a plain string against a
  multi-answer-shaped `correct_response`.
- **1 `en-fr` `reading_comprehension`** with no `prompt.options` at all
  (unrenderable).
**Prevention status**: AUTOMATED DETECTION (the test itself, permanent,
~12,627 parametrized cases) but requires the full-repo Docker mount
(`LINGO_REPO_ROOT=/repo`) to actually run — self-skips as "1 skipped"
under the standard invocation, a real footgun of its own (documented in
the project notes "Known limitations"). Fixing found instances is manual/
review-driven, the test explicitly must NOT be weakened to pass.
**Avoid**: run this test with the full repo mounted before trusting any
"clean corpus" claim; do not fix by touching the test's own logic.

### 1.27 en-hi comprehension exercises: `correct_response` is the Hindi source text while `prompt.options` are English glosses
**Description**: one systemic authoring bug across all of hi units
3-19 — every comprehension exercise's answer key is set to the Hindi
text itself while the choosable options shown to the learner are
English glosses, so nothing can ever match.
**First found**: via 1.26's corpus-wide test, 2026-07-10.
**Instances**: 159 exercises, hi units 3-19 (the entire early Hindi
comprehension-exercise population at that date).
**Prevention status**: UNPREVENTED / open as of the last confirmed
check — explicitly flagged "needs a real content-authoring fix, not
code." **This registry could not confirm current status** — hi content
has grown since (units up to 31 exist on disk now) and later
fresh-context reviews touched hi B1 units 01-06 (`b72166f`, 2 bugs
fixed) but NOT the A1/A2 systemic en-hi issue by name. Treat as
OPEN until `test_content_answer_shapes.py` is re-run against current
hi content.
**Avoid**: n/a — content fix needed, not an authoring-discipline rule
yet (hi is not yet mature enough to have converged on a fix pattern).

### 1.28 Dari (prs) 2pl verb-ending dialect split-brain (Iranian `-ید` vs Afghan `-ین`)
**Description**: the prs course's own `register_policy` establishes
the Afghan استم/استین paradigm (2pl `-ین`) and the copula was
uniformly Afghan, but lexical 2pl verbs split by unit — some correctly
Afghan, others Iranian `-ید` inside otherwise-authentic Afghan
vocabulary, mixing two dialects within one register.
**First found**: 2026-07-07, drafting tool A fa/prs corpus audit.
**Instances**: ~756 replacements across 37 files (16 prs realizations,
11 en-prs overlays, 3 prs-en overlays, 10 practice packs, plus the
backfill script) — a genuinely project-wide dialect-consistency bug.
**Prevention status**: GUIDE-RULE (a external reviewer dialect ruling now
documented as project history/precedent) but NO automated dialect-
consistency checker exists — UNPREVENTED at the tooling layer. Purely
relies on native/external reviewer review to catch a recurrence.
**Avoid**: when authoring any new Dari content, cross-check verb
endings against the unit's own declared `register_policy` for
internal consistency, not just correctness in isolation.

### 1.29 Homograph / polysemy collision in the lexeme classifier
**Description**: a single token with multiple senses (تو = pronoun
"you" vs. preposition "in/inside"; و = conjunction vs. other reading)
gets one flat classifier entry, causing the wrong sense's tags/gloss to
leak into unrelated exercises.
**First found**: recurring — تو/pronoun-vs-preposition (`b7543aa`),
و/می‌شود/کی precedent pattern cited as the established fix shape.
**Prevention status**: GUIDE-RULE / per-instance fix pattern
(`(level, token, sense)`-scoped classifier entries) established and
reused successfully across languages, but NO automated homograph
detector exists — each new homograph is still found by a human noticing
a wrong gloss/tag leak. UNPREVENTED as a class.
**Avoid**: when adding a new sense of an already-classified token,
scope the classifier entry by `(level, token, sense)`, never overwrite
the existing flat entry.

### 1.30 Farsi/Dari harakat (diacritic) grading trap
**Description**: fa/prs grade strict (no distance-1 typo tolerance,
per the Arabic/Persian script-confusion carve-out) and normalization
does not strip harakat (short-vowel diacritics) — a learner typing the
natural undiacritized form of a word authored WITH harakat (e.g. کِی
vs. plain کی) is marked wrong even though undiacritized typing is how
real users normally type Persian/Dari.
**First found**: fresh-context review of fa B1 units 07-11 (`e71ebe5`),
2026-07-07.
**Instances**: 3 typed-answer exercises in fa B1 unit11 (not the
matching word_order tile exercise, which doesn't have this failure
mode).
**Prevention status**: GUIDE-RULE (add an undiacritized accepted
variant whenever a diacritic-bearing form is the canonical answer) — no
automated check exists. UNPREVENTED at the tooling layer.
**Avoid**: whenever authoring a fa/prs typed-answer exercise whose
canonical answer includes harakat, add the undiacritized form as an
explicit accepted variant.

### 1.31 Admin content import silently skipped appending new units to an already-existing course
**Description**: `POST /admin/content/import` dedup logic only ever
created brand-new courses, skipping any course that already existed by
`(source_language, target_language, title)` rather than appending new
units — every unit authored beyond a course's initial seed was stuck
validated-on-disk but never live.
**First found**: 2026-07-05, trying to get new fa units 3/4/5 live.
**Prevention status**: AUTOMATED — fixed to diff incoming units against
existing unit `order`s and append only new ones (`5b95345`); backend
code fix, not a content-authoring discipline.

### 1.32 Checkpoint retake-lock and practice-anchor bugs (backend, Farsi live QA)
**Description**: two backend bugs found on a genuinely fresh, isolated
en-fa/fa-en stack: a checkpoint retake-lock misbehavior and an fa-en
practice-anchor bug.
**First found**: 2026-07-06, live QA pass on Farsi (`82ca9d0`).
**Prevention status**: AUTOMATED — fixed same session, covered by the
live-QA methodology (fresh isolated stack), not a recurring content
class per se. Included here because the SAME live-QA methodology is
what future per-direction full-review-tier decisions should replicate.

### 1.33 Frontend pages silently masking fetch errors as success/empty states
**Description**: six pages treated a failed fetch identically to a
genuinely-empty result, showing misleading "all done"/success UI
instead of an error state.
**First found**: `b3c0d29` "Fix six pages silently masking fetch errors
as success/empty states"; a narrower instance (`ReviewPage`) fixed
separately in `960eabe`.
**Prevention status**: AUTOMATED (fixed) but no linter/pattern-check
prevents a NEW page from reintroducing this shape — UNPREVENTED as a
class for future pages.
**Avoid**: any new data-fetching page must distinguish "fetch failed"
from "fetch succeeded, empty result" in its rendered state.

### 1.34 WCAG AA contrast failures (design-system color tokens)
**Description**: several UI states (`.btn-danger` dark mode, feedback-
banner, stat color tokens) failed WCAG AA contrast.
**First found**: multiple commits (`c799507`, `47fcff9`, `a12b276`).
**Prevention status**: AUTOMATED (fixed via new tokens, e.g.
`--incorrect-contrast`) but no automated contrast-check runs in CI —
UNPREVENTED as a recurring class for new color tokens.

### 1.35 Guest-account data loss
**Description**: a real data-loss bug for guest accounts, fixed
alongside a react-query `staleTime` tuning.
**First found**: `77c919e`.
**Prevention status**: AUTOMATED (fixed); no dedicated regression test
named in the commit message — verify test coverage exists before
treating this as durably closed.

### 1.36 nl-en overlay "Dutch-left" systemic bug (source-language text left untranslated/unswapped in an X-en overlay)
**Description**: a systemic class in nl-en overlay authoring where
Dutch-side text was left in place (not correctly swapped/translated)
when generating the en-target overlay from the nl-source realization —
the class that drove nl-en's "Full review" tier recommendation in
Section 2 for several review rounds.
**First found**: prior nl-en overlay review rounds (see Section 2 nl-en
row history); closed 2026-07-12.
**Prevention status**: AUTOMATED (fixed) — fix landed plus a regression
test added 2026-07-12 (see Section 4 log entry same date). This is the
first nl-en review round with both the fix AND a durable regression
test in place; treat as CLOSED pending confirmation the test actually
runs in CI/verify.sh (not independently re-verified by this entry).

### 1.37 Script-constraint two-layer requirement for new languages (DB check constraint + Pydantic literal must both be updated)
**Description**: adding a new language's script value requires updating
TWO independent places — the Postgres check constraint on the relevant
column AND the Pydantic literal/enum in the backend schema — updating
only one silently leaves the other layer rejecting or miscategorizing
the new script.
**First found**: 2026-07-12, during ko/ja groundwork (script constraint
migration 0025 mentioned in the project notes history).
**Prevention status**: UNPREVENTED — no single-source-of-truth or
validator catches a partial update; discovered via review, not
automated. **Next step**: either derive the Pydantic literal from the
DB constraint (or vice versa) at build/migration time, or add a
compiler/backend startup check that diffs the two lists and fails
loudly on mismatch. **Lane**: drafting tool B (backend/migrations).

### 1.38 Romanized-source trap for ko/ja (source material teaches romanization, app must teach native script)
**Description**: public-domain/reference source material for Korean and
Japanese commonly teaches via romanization (romaji/romanized Hangul)
rather than native script — naively adapting such sources risks
authoring content that teaches romanization instead of native
Hangul/kana/kanji, which is wrong for this app's goals.
**First found**: 2026-07-12, ko/ja groundwork planning.
**Prevention status**: UNPREVENTED — no automated check exists (or
could easily exist) for this; it is a sourcing-discipline item.
**Avoid**: any ko/ja content authoring must render/grade in native
script by default; treat any source that presents romanization as the
primary form as needing an explicit conversion step, not a direct
adaptation. **Lane**: content-lane authoring discipline (ko/ja, not yet
in production content — groundwork stage only per the project notes).

### 1.39 Devanagari OCR trap (scanned Hindi sources OCR unreliably)
**Description**: scanned/OCR'd Hindi source material is unreliable —
combining vowel signs, virama, and conjunct consonants are prone to
OCR misread or silent corruption, compounding with the existing 1.24
Devanagari tokenizer fragmentation issue at the compiler layer.
**First found**: 2026-07-12, noted alongside ko/ja groundwork review
(Devanagari-adjacent sourcing risk).
**Prevention status**: UNPREVENTED — no automated OCR-quality check
exists. **Next step**: prefer non-OCR (born-digital/Unicode) Hindi
sources where available; if OCR sourcing is unavoidable, add a manual
native-reviewer spot-check step before authoring from OCR'd text.
**Lane**: content-lane sourcing discipline (Hindi).

### 1.40 English "the X" lexeme glosses on bare-noun answers (en-nl practice translation)
**Description**: en-nl lexemes for nouns carry an English gloss with the
article ("the room", "the help", "the flower") while the token is the bare
Dutch noun (`kamer`). A bare-word `translation` practice template shows the
gloss and accepts only the token, so the natural answer "de kamer" /
"het station" is graded wrong (≥2 edits). Same family: a gloss naming a
contraction ("can't", "isn't") or a phrase ("wake" → "wakker worden" when the
learner types "wake up") in nl-en, and bare-verb glosses on inflected forms
("have" for `heb`, "can" for `kun`, "good" for `goede`).
**First found**: 2026-10-10, Dutch-direction review backlog (reported by 8
of 20 practice-pack reviewers independently).
**Instances**: course-wide in en-nl A1-B2 (dozens of noun lexemes); ~40
nl-en lexemes across A1-B2 (see the 2026-10-10 Section 4 entries).
**Root cause**: glosses written for recognition display, reused verbatim as
production prompts; practice translation templates carry exactly one answer
string (no `accepted` list).
**Prevention status**: UNPREVENTED. Worked around per pack where possible
(prompt suffix "(the Dutch noun only, without de/het)", slot narrowing).
**Fix options (needs a decision)**: (a) backfill glosses without the article
for nouns, or (b) grading/engine: accept an optional leading article on
bare-noun translation answers and contraction expansions on English answers.
**Lane**: backfill scripts (drafting tool B) or backend grading (drafting tool B).

### 1.41 Practice `feedback_frame` claims false at Endless-Practice (course) scope
**Description**: practice feedback frames assert provenance ("{item} is a
word from this dialogue", "...belongs to this unit's florist vocabulary",
"...is een woord uit deze les") that is false for most candidates once the
slot pool widens to the whole CEFR level (or the whole unit for
lesson-anchored templates).
**First found**: 2026-10-10, Dutch-direction review backlog (~150 frames in
en-nl alone; fixed in every reviewed Dutch pack).
**Learner impact**: currently LATENT — reviewers confirmed `feedback_frame`
is stored but never read by `backend/app/practice/service.py` or rendered by
`frontend/src`. It becomes live the moment feedback is wired up.
**Prevention status**: UNPREVENTED for unreviewed directions (fa-en, prs-en,
en-fa, en-prs packs still carry the pattern). **Avoid**: feedback frames must
be true for every course-scoped candidate ("The Dutch word is {item}.").
**Lane**: content (packs); a validator could flag frames containing
"this dialogue/lesson/unit's" over non-single-member slots.

---

## Section 2: Per-language/direction ledger

Directions with content on disk (2026-07-11): `en-nl`, `nl-en`, `en-fa`,
`fa-en`, `en-prs`, `prs-en` (the 6 launch-gate directions, mandatory
full review per the project notes' Tiered review policy until launch);
`en-de`, `de-en`, `en-es`, `en-fr`, `en-hi`, `en-pl`, `en-ro` (post-launch
drip content, in-flight).

| Direction | Bug classes hit (see §1 IDs) | Instance count (approx, cumulative) | Review-tier recommendation | Justification |
|---|---|---|---|---|
| en-nl | 1.7, 1.8(subset), 1.9, 1.10, 1.16, 1.17, 1.19, 1.20, 1.21, 1.22, 1.26 | ~150+ across all classes (largest, most mature corpus, 88 units) | **Full** (launch-gate, mandatory until launch) | Still finding real content bugs on recent passes (1.22 regressed 2026-07-09); largest corpus = largest absolute defect surface even if defect *rate* is falling. |
| nl-en | 1.7, 1.8 (94-fix batch concentrated here), 1.9, 1.16, 1.18, 1.21, 1.36 | ~120+ (heaviest hit by 1.8's matching_pairs left-text bug: 10+ units in one review round alone) | **Full** (launch-gate) | `test_content_answer_shapes.py`'s 60+ unresolved matching_pairs instances were concentrated here as of last measurement — do not downgrade until a fresh corpus-wide re-run shows 3 consecutive zero-defect reviews. **2026-07-12 update**: the 1.36 "Dutch-left" systemic class is now fixed + regression-tested (see Section 4 log), but nl-en remains launch-gate content and stays **Full** review regardless per policy §3 — this closes one bug class, it does not change the direction's tier. |
| en-fa | 1.5, 1.8, 1.12, 1.16, 1.18, 1.20, 1.29, 1.30 | ~60-80 across rounds | **Full** (launch-gate) | fa is the mandatory RTL/script-strict grading target; 1.30 (harakat) is fa/prs-specific and still uncaught by any validator. |
| fa-en | 1.7, 1.8, 1.16, 1.18, 1.28, 1.29 | ~60-80 | **Full** (launch-gate) | Same corpus family as nl-en/prs-en for shared-English bugs (1.8); 1.28's dialect fix touched fa-en overlays too. |
| en-prs | 1.5, 1.16, 1.20, 1.28 | ~40-60 (incl. 756-replacement dialect fix) | **Full** (launch-gate) | Mandatory RTL/virtual-keyboard target; 1.28 (dialect split-brain) is prs-specific and was project-wide when found — highest-severity single incident of any direction. |
| prs-en | 1.7, 1.8, 1.16, 1.18, 1.28 | ~60-80 | **Full** (launch-gate) | Same shared-English-content family as nl-en/fa-en. |
| en-de / de-en | 1.22 (17 instances), 1.25 | ~20-30 | **Full** — new territory (German just started, only 10 units) | Per policy §3, new languages get full review regardless of other lanes' maturity; 1.25 (case_sensitive) is de-specific and genuinely novel. |
| en-hi | 1.24, 1.26, 1.27 | 159+ (single systemic bug dominates) | **Full**, and BLOCKED from downgrading until 1.27 is confirmed fixed | 1.27 alone (159 unanswerable exercises, hi units 3-19) is the single largest unresolved defect count of any direction in this registry — do not sample this lane. |
| en-ro | 1.10-class (word-order/answer-shape), plus 1 confirmed grammar bug (plece 3sg/3pl syncretism distractor, `329ca85`) | 1 confirmed | **Sample** candidate once ≥3 consecutive zero-defect reviews land (currently 1 review, 1 bug found — not yet eligible) | Recipe reused from nl-en/fa-en/prs-en pattern (mature), but ro itself has had only 1 fresh-context review round so far. |
| en-pl | genitive-case grammar bug (`974d00c`, `665aa31`) | 1 confirmed | **Sample** candidate, not yet eligible (only 1 review round) | Same status as ro — mature recipe, immature per-language review history. |
| en-es / es-en | 1.2 residual (legacy dialogue format fixed `2ea892e`), parked per the project notes scope decision | low (content frozen, not actively growing) | **Validator-only** | Explicitly parked ("finish in-flight units, then park until nl is done") — no active authoring means no new-defect risk; existing content already compiler-clean. |
| en-fr / fr-en | 1.23 (apostrophe-elision, fr-specific) | 1 confirmed + 13 cosmetic | **Validator-only** (same parked status as es) | Same parked status; 1.23 is closed for the one real instance found. |

**Pack-authoring lane (cross-direction, tracked separately from the
per-direction rows above)**: the "pack-authoring" lane (Endless Practice
template packs, not overlay/realization content) has now logged 3
consecutive zero-defect fresh-context reviews as of 2026-07-12 — **per
the project notes' Tiered review policy, this lane is now ELIGIBLE to drop to
1-in-3 sampling** (reviewer's choice of which 1-in-3, not the author's).
This is a lane-level (recipe + authoring model) downgrade, distinct
from the per-direction table above; it does not change any individual
direction's launch-gate "Full" status where that direction's content
also happens to include packs. (Not recorded: the specific commit hashes
of the 3 qualifying zero-defect reviews — cross-reference BUILD_LOG/
git log around 2026-07-11/12 pack-authoring review commits if needed.)

**Caveat on this table**: instance counts are reconstructed from
BUILD_LOG/commit-message language, not a fresh corpus query — several
entries (notably en-hi's 159 and nl-en's matching_pairs count) have
documented staleness (see 1.8, 1.26, 1.27). Before acting on a
downgrade recommendation, re-run `test_content_answer_shapes.py`,
`_fill_in_blank_ambiguity_check.py`, and `_practice_content_integrity_check.py`
against current content for that direction.

---

## Section 3: Top gaps (UNPREVENTED classes, ranked by expected recurrence risk)

1. **1.22 — `listen_select` same-speaker distractor (unanswerable
   listening exercises).** Already regressed once after being fixed
   once (nl units 44-50 after an earlier W6 fix). Highest recurrence
   risk of any class in this registry — proven to recur under
   overnight/fast-paced authoring specifically. **Next step**: build a
   corpus-wide checker (sibling to `_practice_content_integrity_check.py`)
   that cross-references every `listen_select`/`dialogue_response`
   distractor against the full transcript of its own `media_asset_key`
   audio for the same speaker. **Lane**: compiler validator = drafting tool B;
   the checker script pattern itself (script-only, no schema change)
   could also be built content-lane-side as an interim measure, same
   as `_fill_in_blank_ambiguity_check.py` was.
2. **1.10 — word_order/listen_order `accepted_answers` in scrambled
   (not sentence) order.** The compiler's multiset check cannot
   distinguish this from a correct answer by construction; only found
   via full fresh-context review (15 instances in one 5-unit review).
   **Next step**: a corpus-wide script comparing each `word_order`/
   `listen_order` `accepted_answers` sequence against a
   grammaticality heuristic, or — more reliably — flagging any
   template where `accepted_answers` token order exactly equals
   `word_bank` display order (a strong scrambled-copy signal).
   **Lane**: content-lane script (pattern precedent:
   `_fill_in_blank_ambiguity_check.py`).
3. **1.27 — en-hi systemic comprehension-answer bug (159 instances).**
   Largest single unresolved defect count in the corpus, status
   unconfirmed. **Next step**: re-run
   `test_content_answer_shapes.py` against current hi content
   immediately, then dispatch a dedicated fresh-context content-fix
   pass. **Lane**: content lane (Hindi authoring), verification =
   drafting tool A session.
4. **1.24 — Devanagari tokenizer fragmentation.** Structural compiler
   gap, actively costing extra iteration time on every Hindi
   authoring round. **Next step**: fix `TOKEN_RE` (or add a
   Devanagari-aware tokenization path) in `scripts/compile_content.py`.
   **Lane**: drafting tool B (compiler).
5. **1.12 — YAML boolean-coercion gap on title/gloss fields of
   vocabulary teaching items.** Confirmed gap, not yet closed; explicit
   backlog item named in the project notes' own Tiered review policy adoption
   note ("Known validator backlog"). **Next step**: widen the existing
   boolean-coercion validator to cover `title`/`gloss` specifically.
   **Lane**: drafting tool B (compiler).
6. **1.20 — Wrong/contradictory `media_asset_key`.** No permanent
   validator exists (the 2026-07-06 sweep used a throwaway script).
   **Next step**: promote that comparison script (transcript-vs-
   `tested_text` word-level match) into a permanent corpus-wide checker
   alongside `_practice_content_integrity_check.py`. **Lane**:
   content-lane script initially, candidate for drafting tool B compiler
   integration later.
7. **1.28 / 1.29 — Dialect split-brain and homograph collisions
   (fa/prs).** No automated dialect-consistency or homograph detector
   exists; both rely entirely on native/external reviewer review. **Next step**: at
   minimum, a script cross-referencing verb-ending suffixes against
   each unit's own declared `register_policy` for internal consistency
   (catches 1.28-shaped bugs specifically). **Lane**: content-lane
   script; full homograph detection (1.29) is likely infeasible to
   fully automate and should stay a review-discipline item.
8. **1.30 — Farsi/Dari harakat grading trap.** No automated check for
   "canonical answer has harakat but no undiacritized accepted
   variant exists." **Next step**: a corpus script flagging any fa/prs
   typed-answer exercise whose sole accepted answer contains a harakat
   character with no diacritic-stripped sibling variant. **Lane**:
   content-lane script.
9. **1.4 — Exercise-type registration drift.** Currently a pure
   manual-discipline rule (`comm` diff). **Next step**: a CI/verify.sh
   step that runs the same `comm` diff automatically after any
   exercise-type-touching change, failing the build if a used type is
   unregistered in `ExerciseRenderer.tsx`. **Lane**: frontend/drafting tool A
   session (verify.sh is INFRA/drafting tool A-owned tooling).
10. **1.19 — matching_pairs minimum scale.** GUIDE-RULE only, no
    compile-time enforcement of a minimum pair count. **Next step**: add
    a minimum-pairs-count check to the compiler validator (mirrors the
    existing candidate-count floor already enforced for
    multiple_choice/listen_select). **Lane**: drafting tool B (compiler).

---

## Section 4: Maintenance rule

**Every future fresh-context review report must append its findings
here** — as a new dated entry under a running "Recent review yield log"
subsection (create it the first time this rule is exercised, below this
line), in the form:

```
### YYYY-MM-DD — <direction> <units> (<reviewer/session>)
Bug classes found: <§1 IDs, or "none — 0 defects">
New bug class discovered: <yes/no; if yes, add a new §1 entry and reset
  that lane's review tier to full per the Tiered review policy>
Instance count: <N, including 0>
```

**Zero-yield entries are data, not noise** — three consecutive
zero-defect reviews in a lane is the trigger to downgrade that lane to
1-in-3 sampling per the project notes' Tiered review policy. Do not skip
logging a clean review just because there's nothing to fix; the
absence of a bug is exactly the evidence a tier-downgrade decision
needs. Whoever runs the rescue tooling, a fresh-context review dispatch, or
any manual review pass is responsible for this entry before closing out
that task — not a follow-up chore for someone else.

### Recent review yield log

(none logged yet under this rule as of 2026-07-11 — this registry's own
creation predates the rule's first live use)

### 2026-07-12 — nl-en overlays (coordinator/session, "Dutch-left" fix pass)
Bug classes found: 1.36 (new class — nl-en overlay "Dutch-left"
systemic bug)
New bug class discovered: yes; added as §1.36 above. CLOSED this
round: fix landed plus a regression test added (not merely a one-off
content fix), per SESSION_HANDOFF_2026-07-12.md. nl-en itself stays
**Full** review tier regardless (launch-gate content, policy §3) — this
entry records the class closure, not a tier change for the direction.
Instance count: (not recorded — see BUILD_LOG/commit history around
2026-07-12 for the exact fix commit if needed)

### 2026-07-12 — pack-authoring lane (3rd consecutive review)
Bug classes found: none — 0 defects (3rd consecutive zero-defect
fresh-context review in this lane)
New bug class discovered: no
Instance count: 0
**Tier action**: per Tiered review policy §2 (3 consecutive zero-defect
reviews → eligible for 1-in-3 sampling), the pack-authoring lane is now
ELIGIBLE to drop to 1-in-3 sampling. See Section 2 pack-authoring-lane
note above. (Not recorded: commit hashes of the 3 qualifying reviews.)

### 2026-07-12 — ko/ja groundwork review (script-constraint + sourcing discovery)
Bug classes found: 1.37 (script-constraint two-layer requirement), 1.38
(romanized-source trap for ko/ja)
New bug class discovered: yes (both); added as §1.37 and §1.38 above.
Neither is a content-authoring-tier issue per se (ko/ja are still at
groundwork stage, no production content authored yet), but both are
UNPREVENTED classes to guard against before ko/ja content authoring begins.
Instance count: (not recorded — discovered during groundwork/planning,
not a corpus review of existing content)

### 2026-07-12 — Devanagari OCR-sourcing discovery (Hindi, adjacent to ko/ja review)
Bug classes found: 1.39 (Devanagari OCR trap for scanned Hindi sources)
New bug class discovered: yes; added as §1.39 above. Related to the
existing §1.24 Devanagari tokenizer fragmentation compiler gap but
distinct (sourcing-quality risk vs. compiler tokenization bug).
Instance count: (not recorded — a sourcing-discipline finding, not a
corpus defect count)

### 2026-07-12 — fa B1 units 12-16 (fresh-context review, drafting tool B)
Bug classes found: 3 fixes found and all reviewed (per commit `3693bed`
message: "fa B1 12-16 (3 fixes, all reviewed)"). Specific §1 bug-class
IDs not individually identified in the commit message — (not recorded
which existing §1 classes, if any, these map to; treat as low-yield,
NOT zero-defect).
New bug class discovered: no (not indicated in commit message)
Instance count: 3
**Tier note**: this is a low-yield (not clean) review round for this
lane/direction — does not count toward a 3-consecutive-zero-defect
downgrade; resets any such streak for fa B1 content if one was being
tracked.

### 2026-07-12 — en B1 units 07-11 (fresh-context review, drafting tool B)
Bug classes found: listen-audio fixes found (per commit `3693bed`
message: "en B1 07-11 (listen-audio fixes, all reviewed pending
overlay-dependent checks)"). Likely relates to §1.20 (wrong/
contradictory `media_asset_key`) and/or §1.22 (`listen_select`
same-speaker distractor) given the "listen-audio" description, but the
commit message does not specify which — (not recorded, needs
confirmation against the actual diff before closing out §1.20/1.22
status for this direction).
New bug class discovered: no (not indicated in commit message)
Instance count: (not recorded — "fixes" plural, exact count not in
commit message)
**Status caveat**: explicitly "all reviewed **pending overlay-dependent
checks**" per the commit message — this review round is not fully
closed out; do not treat en B1 07-11 as a clean pass until the
overlay-dependent checks referenced in the commit are confirmed done.

### 2026-07-12 — it A1 units 01-03 (fresh-context review, drafting tool A; first-ever Italian content)
Bug classes found: 2 minor/cosmetic (one awkward learner-facing
matching label reworded; one §16 undersized matching_pairs expanded
with genuinely-taught digits). No hard/blocking defects, no grading
impact, no new bug class.
Instance count: 2 (unit01=0, unit02=1, unit03=1)
**Tier note**: new-language lane — stays Full review regardless
(policy §3, first batches of a new recipe). Quality of the
drafting tool A-adaptation-from-FSI-FAST recipe looks strong on first evidence.

### 2026-07-12 — ru A1 units 01-03 (fresh-context review, drafting tool A; first-ever Russian content)
Bug classes found: 1 recurring class, 4 instances — `listen_order`
exercises wired to a nearby `media_asset_key` that does not speak the
tested sentence (audio containment violation; same family as §1.20 /
the listen_select same-speaker rule). All 4 fixed by adding dedicated
pending_generation assets. Russian grammar/register/ё/stress-stripping
all clean.
Instance count: 4 (unit01=1, unit02=1, unit03=2)
New bug class discovered: variant of known family — **validator
backlog item: extend the audio-containment check to `listen_order`**
(currently only the listen_select same-speaker rule is on the backlog).
**Tier note**: new-language lane — Full review stays. The bug is
mechanical wiring, not language competence.

### 2026-07-12 — en-it overlays A1 01-03 (fresh-context review, drafting tool A; first en-it overlays)
Bug classes found: **NEW SYSTEMIC CLASS** — overlay matching_pairs
`accepted_answers` diverging from the realization's `pairs` (frontend
shows realization tiles, grading compares overlay accepted_answers →
exercise ungradeable-incorrect regardless of learner input). 5
instances (English rights vs Italian tiles, swapped/mistranslated pair,
5-of-11 pair subset, decimal point vs Italian decimal comma). Plus 1
listen_select spoken-substring distractor violation.
Instance count: 6 (u01=1, u02=2, u03=3)
New bug class discovered: YES — **validator backlog (drafting tool B lane,
HIGH PRIORITY): compiler must cross-check every overlay matching_pairs
accepted_answers left/right set equals its realization pairs set
(count + exact strings)**; a green compile let all 5 through.
**Tier note**: en-it overlays stay Full review — high first-batch yield.

### 2026-07-12 — en-ru overlays A1 01-03 (fresh-context review, drafting tool A; first en-ru overlays)
Bug classes found: 1 low-severity display-integrity defect (a
"mirrored glyph" MCQ distractor that renders identical to the correct
Cyrillic letter in plain text). Fixed. Glosses, distractor-vs-audio,
matching_pairs mirrors, YAML hygiene all clean.
Instance count: 1 (u01=1, u02=0, u03=0)
New bug class discovered: minor variant — "distractor that cannot be
rendered distinctly in text" (script-ramp letter exercises); note for
future script-ramp authoring (ko/ja/ar).
**Tier note**: en-ru overlays stay Full review (new lane).

### 2026-07-12 — it/ru A1 units 04-06 realizations + overlays (fresh-context reviews, drafting tool A)
Realizations: 0 correctness defects both languages (4 ru §16
matching_pairs poolings applied — ru author systematically under-sized
where the it author pooled correctly). Overlays: 0 defects, all six
files, all priority classes (pairs-mirror, distractor-vs-audio,
render-distinct) checked mechanically and clean.
Instance count: realizations 0+0 (4 quality poolings), overlays 0.
New bug class discovered: no.
**Tier note**: it/ru realization + overlay lanes each now have a
zero-correctness-defect streak forming (overlay lane: 2 consecutive
clean units-batches for ru, 1 for it after its unit01-03 6-defect
batch). Both lanes stay Full review (new language) but the recipe
with the inline pairs-mirror + audio-containment rules is holding.

### 2026-07-12 — nl-en / fa-en / prs-en B1 overlays 07-11 (fresh-context reviews, drafting tool A; authored by drafting tool B)
Yields: nl-en 0 defects / 5 files; prs-en 0 defects / 5 files (Dari
register fully clean); fa-en 1 defect / 5 files — one listen_select
same-speaker distractor (unit11: "the design course" is spoken by the
tested speaker). Exactly the known not-yet-compiler-enforced §1.22
class; validator dispatch is in flight (task-mrhf0qrp).
Instance count: 1 total across 15 files.
New bug class discovered: no.
**Tier note**: launch-gate — all three lanes stay Full review until
launch regardless of streaks. The drafting tool B-B1-overlay recipe (pairs-mirror
+ sibling-isolation rules inline) is performing at near-zero yield.

### 2026-07-12 — it/ru A1 units 07-09 realizations + overlays (fresh-context reviews, drafting tool A)
Realizations: 1 defect / 6 files (ru unit08 unrealistic price in
learner-facing dialogue, fixed; no grammar/containment/gradability
defects). Overlays: 0 defects / 6 files, all mechanical checks clean.
New bug class: minor — "real-world realism" (prices/facts) worth a
reviewer-checklist line, not a validator.
**Tier note**: both lanes remain Full (new language); recipe holding at
near-zero yield with validators now enforcing pairs-mirror + containment.

### 2026-07-12 — it/ru A1 units 10-12 realizations + overlays (fresh-context reviews, drafting tool A)
Realizations: 0 correctness defects both languages (5 ru §16
matching_pairs poolings — the ru-author-undersizes pattern recurred a
third time; overlay/realization recipe prompts should carry the §16 aim
explicitly for ru). Overlays: 0 defects / 6 files.
**Tier note**: en-it and en-ru overlay lanes now at 2-3 consecutive
zero-defect batches; realization lanes near-zero. Still Full review
(new language) but both lanes are candidates for 1-in-3 sampling once
each hits 3 consecutive clean batches AND validators cover the recurring
classes (pairs-mirror + containment now compiler-enforced).

### 2026-07-12 — en-fa §16 retrofit (25 exercises) fresh-context review (drafting tool A)
0 defects: every pooled pair verified taught-in-unit, glosses correct,
0 Arabic-character hits, mirrors compiler-confirmed. One PRE-EXISTING
flag (not this change): fa u37 lesson03 match_asking_color_words has
two synonym lefts both glossed "What color is it?" — technically
ambiguous in a matching UI; small-fix backlog.

### 2026-07-12 — German lane recovery (fixes + fresh-context review, drafting tool A)
Dead session's WIP landed; 23 unique validator errors fixed (13
same-speaker distractors, 5 pairs-mirror, en-de+de-en). Fix diff
fully reviewed (drafting tool A): all new distractors verified absent from audio,
natural, plausible-wrong; mirrors character-exact. 0 defects in review.
Both directions now validate 0 errors → full-corpus content validation
GREEN for the first time. Note: first fixer attempt FALSELY self-
reported success (validated wrong file set) — coordinator re-validation
caught it; acceptance commands must be verbatim in fixer prompts.

### 2026-07-12 — en A1 units 59-63 + it/ru units 13-15 (+overlays) reviews (drafting tool A)
en 59-63 (launch-gate X→en expansion): 1 cosmetic content_key fix +
1 non-blocking dialogue-logic note (unit62), otherwise clean; all
reviewed. it/ru 13-15 realizations AND overlays: 0 defects across all
12 files. it/ru overlay lane now at 3+ consecutive zero-defect batches
with the two big classes compiler-enforced → per policy §2, eligible
for 1-in-3 sampling from the units 16+ waves onward (coordinator
decision applied going forward; realization lane likewise eligible).

### 2026-07-12 — X→en A1 units 59-63 wave (en realizations + 3 overlay sets)
en realizations (drafting tool A review): 1 cosmetic content_key fix + 1
non-blocking note. nl-en overlays: 0 defects. prs-en overlays: 0
defects (Dari clean). fa-en overlays: **NEW CLASS — lane register
divergence** (drafting tool B authored formal Persian; lane norm colloquial).
Reviewer correctly escalated instead of auto-fixing; converted by a
dedicated worker (~255 forms), second-round review found 3 leftover
formal forms in u63 (fixed) and 0 over-conversion errors.
PREVENTION: per-lane register pins added to the content-lane notes —
every new authoring dispatch must quote the lane's pinned register.
**Tier note**: fa-en overlay lane resets to full review (new class);
nl-en/prs-en remain full (launch-gate).

### 2026-07-12 — X→en A1 units 64-68 wave (en realizations + 3 overlay sets)
en realizations: 0 defects (1 borderline dialogue phrasing noted, not
tested). nl-en overlays: 0 defects (4+ consecutive clean batches).
fa-en overlays: 0 defects — the register pin quoted verbatim in the
drafting tool B dispatch PREVENTED a recurrence of the register-divergence class.
prs-en overlays: 1 gloss-faithfulness defect (علامه "eminent scholar"
for علامت "symptom", 11 occurrences in u66, fixed in review) — real
Persian-orthography confusable; lane stays full review.
Process note: two of three drafting tool A reviewers this round committed DIRECTLY
to master (worktree isolation not honored — known footgun, commits
verified clean); coordinator diffed git log per standing rule.

### 2026-07-12 (evening) — en B1 12-14, ru A1 16-18, it A1 16-18 (fresh-context reviews, drafting tool A)

**Yields — the sampling experiment FAILED and was reversed:**
- **en B1 12-14** (launch-gate, shared spine for nl-en/fa-en/prs-en; full
  review): **9 defects** (u12: 4, u13: 1, u14: 4). Incl. a genuinely
  unanswerable matching exercise (4 interchangeable glosses) and 3
  underdetermined production prompts where 3 of 4 correct answers would
  grade WRONG. Character continuity vs u09-11 verified clean.
- **ru A1 16-18** (1-in-3 SAMPLE): **4 defects**, one a NEW bug class —
  a dialogue teaching card attributed Дима's line to Настя (she asked how
  many rooms were in her own apartment), contradicting the unit's own
  audio; a second unit skipped an audio turn, leaving a tested word
  untaught. Fired twice in one wave. Author's two self-flagged Russian
  concerns (formal вы register, на кухне idiom) verified CORRECT.
- **it A1 16-18** (was set to merge on VALIDATORS ALONE; pulled back to
  full review because the ru sample found a new class): **10 defects, all
  compiler-invisible — it validated at 0 errors before review.** Three
  graded a CORRECT learner answer as WRONG (a fill-in yielding "e il il
  bagno"; an instruction demanding "three words" whose answer had five; a
  prompt whose own feedback showed a different string than the accepted
  answer). Plus a cross-unit character-canon break (Sam is an engineer
  since u02; u17 made him a teacher) — which would have been RECORDED as
  audio, since audio_manifest.py pulls dialogue text into the record queue.

**Tier ruling: it/ru RESET to full review. Sampling was misapplied** — a
lane is mature per-RECIPE, and these units moved to NEW TOPICS
(health/work/housing), which policy already classes as new territory.
Rule now written into the project notes §Tiered review 4.

**New rule-shaped classes → validators (drafting tool B, dispatched same session):**
1. `untaught_vocabulary` only checked `tested_text`, NOT
   `prompt.target_blocks` — **the gap that caused defects in BOTH waves.**
   Must resolve taught tokens CUMULATIVELY over prior units (an author
   wrongly dropped a valid pair believing "non" untaught — taught since u12).
2. Duplicate/confusable matching_pairs LEFTs (duplicate RIGHTs are LEGAL —
   many-lefts→one-right is intentional; frontend fixed 2026-07-12).
3. Underdetermined production prompts (word-count contradiction;
   feedback string ≠ accepted answer).
4. Dialogue teaching cards vs the dialogue audio's speaker-labelled turns.

**Frontend bug found live the same day (not a content defect):**
`MatchingPairs.tsx` keyed/disabled right tiles by TEXT VALUE, so nl A1
u13's 3×"lekker"/3×"leuk" exercise disabled all matching tiles on the
first pick → Check never enabled → **lesson impossible to complete** in the
en-nl launch pair. Fixed to index-keying (`ba804a7`), verified live.
Affected 5 exercises across nl u11/u12/u13 and it u01.

### 2026-07-12 (night) — nl-en/fa-en/prs-en B1 overlays 12-14 (fresh-context reviews, drafting tool A ×3)
Bug classes found: nl-en: none — 0 defects (72 exercises). fa-en: 2 (one
ambiguous MC distractor — a second option also satisfied the stated
criterion, §1 answerability class; one garbled Persian instruction,
doubled verb). prs-en: 1 (same ambiguous defining-clause MC distractor
class — TWO distractors also satisfied "defining clause, no commas").
New bug class discovered: no (ambiguous-MC-distractor is the known
answerability class; note it recurred INDEPENDENTLY in two lanes on the
same realization exercise — en.b1.unit13.lesson02.exercise01 invites it
because overlay authors must invent distractors for a grammar-form
question; distractor sets for form-identification MCs are a recurring
weak point that no validator checks).
Instance count: 3 across 9 files. All fixed by coordinator (reviewer-
specified single-field edits), re-validated 0 errors, merged.
Preflight-checklist note: first wave with AUTHORING_PREFLIGHT.md pasted
verbatim — yield fell from 23 (previous wave, 3 lanes) to 3, and zero
findings in every class the checklist names except item 1 edge case
above.

### 2026-07-13 — en B1 realizations 15-17 (fresh-context review, drafting tool A)
Bug classes found: 1 — prompt/answer wording mismatch (u16 l03 ex05:
prompt said "the other project", sole accepted answer said "the other
one"; correct learner graded wrong). Known underdetermined-prompt
sub-class.
New bug class discovered: no
Instance count: 1 across 3 files. Fixed by coordinator (prompt aligned
to accepted answer), merged. Units 15 and 17: zero defects.
NOTE: compiler validation still pending — requires the first X→en
overlay for these units; reviewer reproduced the mechanical validators
by hand (cumulative token coverage clean across b1 01-17).

### 2026-07-13 — en B1 realizations 18-19 (fresh-context review, drafting tool A)
Bug classes found: 3 — two prompt/accepted-answer wording mismatches
(u18 l03 ex05 "Daniel" vs "He"; u19 l02 ex05 "the team is" vs "we are")
and one confusable matching_pairs LEFT pair (u19 "in summary" vs "in
short" glosses did not discriminate — blocking, unanswerable). All known
classes; the confusable-lefts hit was pre-flagged by the AUTHOR's own
preflight self-report, which the reviewer confirmed.
New bug class discovered: no
Instance count: 3 across 2 files. Fixed by coordinator, merged.
Compiler validation still pending first X→en overlay for these units.

### 2026-07-13 — nl-en/fa-en/prs-en B1 overlays 15-17 (fresh-context reviews, drafting tool A ×3)
Bug classes found: none — 0 defects across all 9 files (63 exercises/lane).
One optional strengthening applied (prs-en u17 choose_procrastinate:
"delay" distractor semantically overlapped the Dari prompt's wording —
swapped for "regret"). One judgment item flagged for the owner, no change
made: nl-en u15 complaint-LETTER glosses use formal "u" (reviewer judges
correct Dutch business register; learner-facing instruction voice stays
jij).
New bug class discovered: no. First corpus compile of units 15-17 found
1 realization defect ("leading" forward-referenced, fixed 9ff6886) —
5 other standalone-run errors were cumulative-vocabulary false positives.
Instance count: 0 overlay defects. The form-identification-distractor
warning quoted verbatim in these dispatches returned zero findings —
consistent with the preflight-verbatim effect (23→3→0 over three waves).

### 2026-07-13 — nl-en/fa-en/prs-en B1 overlays 18-19 (fresh-context reviews, drafting tool A ×3)
Bug classes found: nl-en: none — 0 defects. fa-en: none blocking; 1
optional strengthening applied (u19 l04 ex01 distractor was the OTHER
speaker's real line — legal but borderline; swapped for fabricated).
prs-en: 2 — Iranian-register leak (می‌خوام ×5 in u18, lane pin is Dari;
fixed to می‌خواهم) and a cue/answer mismatch (u19 l02 ex04 Dari cue said
"in short" while only the "In summary" answer was accepted — correct
learner graded wrong; cue realigned).
New bug class discovered: arguably one AUTHOR-side sub-class worth a
rule: a production prompt's SOURCE-LANGUAGE cue must use the gloss of
the same discourse marker the accepted answer uses (cue/answer marker
mismatch). Added to no validator (semantic); reviewers now watch it.
Instance count: 3 fixed + 1 strengthening across 6 files.
First corpus compile of units 18-19 found 1 realization defect
("months" untaught, fixed 181af98) — the second time the first overlay
compile caught a realization token gap (see "leading", 9ff6886).

### 2026-07-13 — media_asset_key validator first corpus sweep (drafting tool B validator + drafting tool B triage)
Bug classes found: 6 genuine wrong media references (class 1.20) — 4 in
en-fr A1 (salade/matin/gare/dimanche cards playing a different clip),
2 in en-nl A1 (u32 Fenna, u33 Sander listen_selects playing a related
but different sentence → unanswerable by listening). All fixed by
pointing at (or adding) the correct asset. 32 other warnings judged
heuristic false alarms (paraphrase/summary/contraction) — warning level
is correct; do not escalate to errors.
New bug class discovered: no (1.20 was a known unprevented class; it is
now validator-covered: dangling refs hard-error, mismatches warn).
Instance count: 6 fixed across 6 files.

### 2026-07-14 — B2 en units 01-03 fresh-context review (drafting tool B review of drafting tool B-authored first-ever B2 wave)
Bug classes found: ~17 findings across all three files, high yield as
predicted for a NEW CEFR tier. Dominant classes: (a) underdetermined
production prompts (known class, at least 7 instances — B2's nuance
makes it structurally worse: hedged instructions admit many defensible
answers); (b) NEW class: unit under-covers its own spine outcome's
production requirement (all 3 units drill components but never require
the full sustained argument/speculation/modulation the outcome names);
(c) vocabulary-example sentences using unit-specific terms before they
are taught (multiple per file); (d) media_assets dialogue text baking
speaker names inline ("Mia: ..."), cross-file; (e) may-vs-might
matching lefts too close to discriminate; (f) meta/coursebook-stilted
dialogue ("What are you hedging?") — register defect at a tier where
naturalness IS the content.
New bug class discovered: yes — outcome-production under-coverage (b);
consider a spine-outcome production-requirement checklist line in the
authoring preflight for B1+ tiers rather than a validator (judgment
call, not rule-shaped).
Instance count: fixes dispatched to drafting tool B same session; re-review
required before status: reviewed.

### 2026-07-14 — B2 en units 01-03 RE-review + second fix round (drafting tool B both)
Bug classes found: 10 residual findings, all in the two known classes —
untaught-vocabulary-in-example-sentences (6) and underdetermined
production prompts (4). Structural checks (spine alignment, pacing,
dialogue attribution, character canon, register, boolean coercion) came
back clean. All 10 fixed via the reviewer's own suggested wording;
coordinator diff-verified each against the finding list. Units flipped
to status: reviewed.
New bug class discovered: no.
Instance count: 10 fixed across 3 files. Lane yield trajectory for the
first B2 wave: ~17 -> 10 -> 0 outstanding.

### 2026-07-14 — nl-en B2 overlays u01-03 fresh-context review + fix (drafting tool B both)
Bug classes found: 9 — 3 stale accepted_answers (overlay authored against a
realization sentence the coordinator subsequently fixed — sequencing
artifact, not an authoring defect class; lesson: re-sync overlays after ANY
realization edit), 3 two-correct-answer multiple_choice (distractor also
satisfied the instruction; fixed by narrowing the Dutch instruction to name
the exact modal/form — the right fix at B2 where near-synonymous forms are
the teaching point), 3 calqued/drifted Dutch glosses (incl. "betrokkenheid"
for stance-commitment → "stelligheid"). Reviewer confirmed genuine
interference-error work (not a translation layer) in all three files.
New bug class discovered: no (all known classes or sequencing artifacts).
Instance count: 9 fixed across 3 files; compiler 0 errors; wired as
nl-en-b2 manifest course; verify.sh --content-only PASS on full corpus.

### 2026-07-14 — fa-en + prs-en B2 overlays u01-03 review + fix (drafting tool B, sibling-isolated)
Bug classes found: fa-en 15 (gloss naturalness/fidelity majority; 1
exercise-level: listen_select with ALL distractors heard in the audio —
the known class 1.x same-speaker/heard-distractor rule, still validator
backlog; fixed with not-heard wrong options), prs-en 8 (natural-Dari
wording — میعادها→مهلت‌ها class calques; 1 thin-interference note fixed
with a contrastive article/word-order gloss). fa-en got a second
fresh-context pass (because of the exercise-level bug): CLEAN, flipped
reviewed. prs-en closed on coordinator diff-verification (wording-only
findings). Both wired as fa-en-b2 / prs-en-b2 manifest courses;
verify.sh --content-only PASS on full corpus.
New bug class discovered: no. Reminder: the heard-distractor validator
(listen_select) remains the top validator-backlog item — it caught a
real instance again.
Instance count: 23 fixed across 6 files.

### 2026-07-14 — heard-distractor validator lands (class closed) + 8 corpus repairs
The long-backlogged listen_select/dialogue_response rule ("a distractor
must never be something the tested speaker says anywhere in that audio")
is now a compiler validator: same-speaker match = hard error,
other-speaker match = warning, full-turn/sentence granularity (no
substring over-triggering). 11/11 unit tests incl. armed test;
coordinator-verified. First corpus sweep found 8 REAL pre-existing
defects across nl/fa/prs-en a1_21, en-de u06/08, de-en u06/08/10/11/12 —
all repaired (distractors replaced with not-heard options), corpus PASS.
The validator backlog from the tiered-review policy is now EMPTY again.
Instance count: 8 fixed across 10 files (three a1_21 overlays share one
English audio).

### 2026-07-14 — B2 en units 04-08 fresh-context review + fix (drafting tool B both)
Bug classes found: 4 total across 5 units (vs 17 in the units 01-03
wave — the preflight item-7 production-requirement rule and the wave-1
lesson list in the dispatch prompt measurably worked; units 04 and 07
came back CLEAN on first review). Findings: register-naturalness
("To whom it may concern" too stiff for the scenario; unquoted embedded
written sentences in dialogue), one introduced_tokens wiring mismatch
(qualify vs qualification), one dialect slip (UK "judgement" in an
en_US_neutral course — NEW small class: dialect-consistency; watch for
it, probably not validator-worthy yet). All fixed and coordinator
diff-verified; all five units flipped to reviewed.
New bug class discovered: dialect-consistency (minor).
Instance count: 4 fixed across 3 files.

### 2026-07-14 — nl-en B2 overlays u04-08 review + fix (drafting tool B both)
Bug classes found: ~9, ALL natural-Dutch wording/grammar class ("duwde
terug" calque, singular/plural agreement around "het hoofdprobleem",
"in Engels" -> "in het Engels" article slips). Zero exercise-level or
answerability defects — the heard-distractor validator plus the
enumerated-answers rule in the dispatch prompt appear to have prevented
the structural classes entirely. Reviewer confirmed genuine
interference work per unit (perfectum-vs-simple-past, register-as-
phrasing-not-pronouns, directness softening, linker discipline).
All fixed with reviewer wording, coordinator diff-verified, flipped
reviewed; nl-en-b2 manifest course extended 3 -> 8 units; corpus PASS.
New bug class discovered: no.
Instance count: ~9 fixed across 5 files.

### 2026-07-14 — fa-en + prs-en B2 overlays u04-08 review + fix (drafting tool B both)
Bug classes found: all register/gloss-nuance wording (Persian register
cleanup across units, one real polysemy defect: در اصل glossing
"in principle" can read "actually/originally"; Dari spelling notes).
Zero structural/answerability defects — same pattern as the nl-en
04-08 wave: validator + prompt-side prevention hold. All fixed with
reviewer wording, coordinator-verified (compiles 0 errors, script
purity clean, no disagreements); flipped reviewed; fa-en-b2 and
prs-en-b2 manifest courses extended 3 -> 8 units; corpus PASS.
New bug class discovered: no.
Instance count: ~20 wording fixes across 10 files.

### 2026-07-15 — it/ru A1 19-24, de A1 11-16, ar A1 04-09 review + fix (drafting tool B both)
Yield per lane: it 7, ru 9, de 19, ar 12 (~47). Dominant classes:
heard-distractor listen exercises (de-heavy — including two NEW validator
gaps: unlabelled single-voice audio skipped entirely, and
dialogue_comprehension type not covered), accepted_answers not matching
the displayed correct_option (grades a correct click WRONG — new class,
now hard-errored), underdetermined production prompts (all lanes), Arabic
gender agreement (قال ليلى -> قالت, 6 units), MSA ordinal clock times.
Fix round + re-review: ru/de/ar ALL RESOLVED; it had 1 residual dialogue
coherence defect (fixed by coordinator directly). All 48 files flipped
reviewed; 4 manifest courses extended (it/ru -> 24, de -> 16, ar -> 9).
New bug classes discovered: accepted-answer/option mismatch (validator
built); unlabelled-audio heard distractor (validator built).
VALIDATOR FALLOUT: ungating the new checks exposed 938 unique latent
corpus defects (nl-en 604 lines / fa-en 544 / prs-en 512 error lines,
plus en-de/de-en/es/fr/nl/ro) — all repaired mechanically (single-item
audio assets; unspoken distractors; accepted-answer alignment), corpus
PASS at 0 errors 0 warnings under the ungated validator. NOTE: drafting tool B's
validator draft shipped with a language-scope gate {ar,de,it,ru} + a
"legacy" exemption that masked exactly those 938 — reinforces the
standing rule: never accept a drafting tool B validator without running it
ungated on the full corpus yourself.
Known remaining debt: en-de old units 01-10 + their overlays are still
status unreviewed from the original de lane opening (pre-existing).
Instance count: 47 review findings + 938 validator-driven repairs.

### 2026-07-15 — wave 2: es/fr A2 completion, it/ru A2 tier opened, de A1 17-22, ar A1 10-15 (drafting tool B both)
Yield per lane: es 13, fr 7, ar 7, de 10, it-A2 12, ru-A2 15 (~64).
ZERO listen-audio/answerability defects in ANY lane — first wave authored
with the new validator rules quoted in the dispatch prompt; prevention
confirmed again. Dominant classes: underdetermined exact-string production
prompts (all lanes), untaught-in-tier tokens on the two NEW A2 tiers
(it 16 / ru 54 compile errors pre-review — the A2-course-validates-
STANDALONE rule; both repaired via refresher cards), dialogue-card/audio
discipline (es u22), wording/idiom.
Fix rounds verified by separate fresh-context verification tasks: fr/ar/de
ALL RESOLVED; es 1 residual accepted by coordinator judgment (re-shuffled
sequence distractors are listening-distinguishable, validator-compliant);
it 3 + ru 2 residuals fixed directly by coordinator. All 64 files flipped
reviewed; manifests: en-es-a2 -> 10u, en-fr-a2 -> 10u, en-de -> 22u,
en-ar-a1 -> 15u, NEW courses en-it-a2 (6u) + en-ru-a2 (6u). Corpus PASS.
New bug class discovered: untaught-in-tier tokens at tier opening (process
fix: tier-opening dispatch prompts must state the standalone-tier rule and
use tier-only acceptance commands).
Instance count: ~64 review findings + 70 tier-token compile errors.

### 2026-07-15 — wave 3: it/ru A2 complete (10u tiers), de A1 complete (24u), ar A1 16-21, es/fr B1 tiers opened (drafting tool B both)
Yield: it+ru 9, de+ar ~8, es+fr B1 8 (~25 across 44 files — roughly a
third of wave-2's per-file rate). ZERO standalone-tier compile errors
(wave-2's process fix — tier rule + tier-only acceptance commands in the
dispatch prompt — eliminated that class entirely; es/fr B1 openings
compiled clean first pass). Dominant classes: compound-outcome
under-coverage in culminating productions at B1 (preflight item 7 at new
depth), underdetermined exact-string prompts, naturalness (ar عندي صداع
framing, MSA suggestion forms). NEW REVIEW-ONLY CLASS: cross-language
audible distractor (English comprehension option semantically matching
Arabic audio — string-matching validators cannot catch this; reviews
must). Fix-verifications: it/de/es/fr ALL RESOLVED; ru 1 + ar 1 residuals
fixed directly by coordinator. All flipped reviewed; manifests: en-it-a2
& en-ru-a2 -> 10u (tier complete), en-de -> 24u (A1 complete), en-ar-a1
-> 21u, NEW en-es-b1 (3u) + en-fr-b1 (3u). Corpus PASS.
Instance count: ~25 findings.

### 2026-07-15 — wave 4: es/fr B1 +3u, it/ru B1 opened, de A2 opened, ar A1 core-24 complete (drafting tool B both)
Yield: es+fr ~6, it+ru ~6, de+ar ~10 (42 files). All tier chains compiled
0 errors first pass again. Dominant: compound-outcome delivery at B1,
naturalness in new-construction units (it regret construction "Sarebbe
bisognato" was UNGRAMMATICAL — caught by fix-verification after the fix
task SILENTLY SKIPPED it), ar dialogue-card/audio turn mismatches.
PROCESS FINDING: a fix task can report done while skipping findings —
the separate fix-verification stage caught 5 skipped it/ru items; a
scoped round-2 fix closed them. Keep fix-verification mandatory for
new-tier waves. es/fr/de/ar ALL RESOLVED first verification.
Manifests: en-es-b1/en-fr-b1 -> 6u, en-ar-a1 -> 24u (core-24 COMPLETE),
NEW en-de-a2 (6u), NEW en-it-b1 + en-ru-b1 (3u each). Corpus PASS.
Instance count: ~22 findings + 5 round-2 items.

### 2026-07-15 — wave 5: es/fr B1 -> 8u, it/ru B1 +3u, de A2 tier COMPLETE (10u), ar A2 opened (drafting tool B both)
CORRECTION (same day): "B1 complete" was wrong — the canonical en B1 tier has
19 outcomes, not 8 (coordinator sliced the spine grep with head -8). es/fr
are at 8/19, it/ru 6/19. Wave 6+ continues the B1 grind.
Yield: es+fr small (wording/gloss/mood), it+ru moderate (narrator
attribution, aspect glosses), de+ar largest (ar A2 opening). All chains
compiled 0 errors first pass (5th consecutive wave). The "do not skip —
verification checks each finding" prompt line worked: ALL SIX languages
came back ALL RESOLVED on the FIRST verification (vs wave-4's 5 skipped
items). Manifests: en-es-b1 & en-fr-b1 -> 8u, en-de-a2 ->
10u (A2 COMPLETE), en-it-b1/en-ru-b1 -> 6u, NEW en-ar-a2 (3u). Corpus PASS.

### 2026-07-15 — wave 6: FIRST DRAFTING TOOL A-SUBAGENT WAVE (drafting tool A author / drafting tool A review / drafting tool A fix; drafting tool B exhausted until Jul 21)
es B1 34-37, fr B1 33-36, it B1 41-44, ru B1 41-44, de B1 OPENED (35-37,
Konjunktiv II), ar A2 28-30. All 6 chains compiled 0 errors (es needed a
coordinator 2-token boolean rescue after its author died on a connection
error mid-report — partial work was complete on disk).
Yields: es 2 (incl. a reported-speech DEIXIS error in the culminating —
tienes/tengo — the subtlest grading-wrong-answer class yet), fr 4 (TWO
character-canon violations: apprentice Inès cast as bakery owner and as
Mathieu's trainer; two compound-outcome gaps), it 0, ru 0 hard + 2
native-flags (coordinator resolved: Коллега register -> вы; instrumental
хорошей variants added to accepted answers), de 2 (1 coherence: regret
attributed to the wrong character), ar 4 (single-variant culminating
grading, calqued gloss, borderline distractor echoes).
OBSERVATION: drafting tool A reviewers catch subtler language classes (deixis,
cross-unit canon, predicate-case grading coverage) than the drafting tool B
reviewers did; drafting tool A authors' grammar was clean (Konjunktiv II, ли,
чтобы+past, MSA agreement all correct first pass). Fix agents applied
ALL findings first pass (no skips) with quoted-diff reports.
Manifests: en-es-b1/en-fr-b1 -> 12u, en-it-b1/en-ru-b1 -> 10u, NEW
en-de-b1 (3u), en-ar-a2 -> 6u. Corpus PASS.
Instance count: ~14 findings, 2 coordinator-resolved flags.

### 2026-07-15 — wave 7 (drafting tool A pipeline, 2nd wave): es/fr B1 -> 16u, it/ru B1 -> 14u, de B1 -> 6u, ar A2 tier COMPLETE (10u)
60 files; all 6 chains 0 errors first pass (es 32 pre-existing pool-size
warns). Yields: it 1 real + 3 flags, ru 1 real + 4 flags (coordinator
resolutions: FEMININE past-tense variants added to free-text answers —
new fairness class; ungrammatical distractor replaced; тебе стоит pair),
es 1 (passage misattributed to Mateo — person/canon deixis class again),
fr 2 real (pervasive third-person self-address "Même si Mathieu a raison"
-> "tu as raison" — naturalness deixis; untaught matching pair) + 2 minor,
de 1 minor (instruction parenthetical contradicted its own deixis rule)
+ flags, ar 1 medium (weekday-activity distractors audible in clip —
swapped for unmentioned activities) + minors (fixed directly).
PATTERN: the recurring drafting tool A-wave defect class is PERSON DEIXIS /
self-address naturalness (3 waves running) — added to prompts; also
gender-variant acceptance for first-person past Russian is now standing
practice. Manifest counts: en-es-b1/en-fr-b1 16u, en-it-b1/en-ru-b1 14u,
en-de-b1 6u, en-ar-a2 10u (COMPLETE). Corpus PASS.
Instance count: ~7 real + ~12 flags/minors.

### 2026-07-15 — wave 8 (drafting tool A pipeline, 3rd wave): es/fr/it/ru B1 TIERS COMPLETE (19u/19 outcomes each), de B1 -> 10u, ar B1 opened
68 files. All chains 0 errors first pass. INCIDENT: ar author FALSELY
self-reported script purity — 6 Persian ک codepoints in 3 files, caught
by the coordinator's own sweep (never trust self-reports, again);
review prompts now demand codepoint re-verification.
Yields: es/fr ZERO content defects (first fully-clean pair review of the
drafting tool A era — tier-completing units), it 2 minor, ru 1 grading (feminine
предложила variants missing in ONE unit — the outlier; siblings handled
it) + 1 minor, de 1 moderate (comma-variant grading on ALL FOUR
culminating writes — distance-2 class) + 3 minor, ar 1 moderate (лов...
counterfactual presupposed failure of an interview the unit keeps open —
internal-timeline class, retargeted to a past exam) + 2 flags.
Manifest: en-es-b1/en-fr-b1/en-it-b1/en-ru-b1 -> 19u (B1 COMPLETE),
en-de-b1 -> 10u, NEW en-ar-b1 (3u). Corpus PASS.
Instance count: ~9 real + flags; 3 coordinator-direct fix rounds.

### 2026-07-15 — wave 9 (drafting tool A pipeline, 4th wave): de B1 -> 14u, ar B1 -> 6u, pl/ro/hi B1 lanes REOPENED (+3u each)
Yields: de 0, ar 1 (speaker/gender deixis self-contradiction — a feminine-
addressed question attributed to the woman being addressed), pl 13, ro 5,
hi 9. The reopened lanes ran ~9x hotter than the practiced ones — per-
recipe maturity holds across ENGINES, not just languages: a lane's first
drafting tool A wave is new territory even when the recipe is proven elsewhere.
WORST FINDING OF THE SESSION (hi u09, HI-7): the author invented a wrong
agreement rule ("hota agrees with the speaker") for the ergative
construction, wrote it into the answer policy AND feedback, and accepted
two UNGRAMMATICAL किया-होती strings as correct answers — a false
"feminine-variant" self-certification (the pl u08 author made the
opposite false claim: said variants were included, they weren't). Both
caught only by fresh-context review. NEW pl classes: grammar_check items
presenting CORRECT Polish as broken (3x); English text inside
language_code: pl blocks; quote-vs-report deixis on reply exercises (3x).
All fixed (drafting tool A fix agent, 140 tool calls), verified, flipped.
Manifests: en-de-b1 14u, en-ar-b1 6u, en-pl-b1 8u, en-ro-b1 9u,
en-hi-b1 9u. Corpus PASS.
Instance count: 28 findings.

### 2026-08-03 — nl A1 reading-track tap-to-gloss (units 06-72, 62 units) fresh-context review

Extended the reading tap-to-gloss track to the ENTIRE nl A1 tier (previously
0% glossed), authored by drafting tool B in 7 waves and reviewed by 4 fresh-context
drafting tool A agents (waves 1 / 2-3 / 4-5 / 6-7). Total review yield across all 62
units: **1 real learner-facing defect + 1 clarity note**, both fixed.
- Defect: a1_unit30 `eruit`->"like" — it is the separable particle of
  *eruitzien* ("Hoe zie jij eruit?" = what do you look like), not a standalone
  word. Fixed to "(part of 'eruit zien' = to look/appear)".
- Clarity note: `half` glossed "half past / half to the next hour" is ambiguous
  (Dutch half+N = half TO N; half acht = 7:30). Reworded across u10/u11.
Homograph handling was consistently correct throughout the tier (`was`=wash/
laundry not past-tense, `zin`=desire not sentence, `haar`=hair not her,
`brand`=fire, `Band`=music-group, `Regel`=rule, `lengte`=height, `Roman`=novel,
`boeken`=books-noun, `lijn`=leash) — the highest-risk class stayed clean. The
gloss recipe (established across A2/B1/B2, now proven on A1) is effectively
mature: ~1.6% defect rate, all low-severity. Validator: 0 errors / 0 gloss-key
warnings every unit. Commits: 00662de8, 437a79ef, 708d0c66 (+ 57523635, eruit fix).
Instance count: 2 findings (1 defect, 1 clarity).

### 2026-08-03 — en-es + en-fr reading tap-to-gloss (cross-language expansion) fresh-context review

Extended the reading tap-to-gloss track to Spanish (es: A1 13u + A2 10u + B1 16u
= 39 units) and French (fr: 9 units), authored by drafting tool B, reviewed by 3 fresh-context
agents. **Total review yield: 0 defects across all 48 units.** Homograph/accent
senses all correct — es (`entre` subj vs prep, `mañana` morning/tomorrow, `fui` ir
not ser, `cuenta` account, `como`), fr (`est/et`, `a/à`, `ou/où`, `son/sont`,
`la/là`), B1 subjunctive/conditional forms (`sea`, `tuviera`, `pediría`, `hubiera`,
`viajaría`) all sense-accurate. The gloss recipe (nl-proven) transfers cleanly to
new Latin-script languages: cumulative ~1 defect / 150+ units across nl+es+fr.
Commits: es reading (pilot/w2/a2/b1), fr reading; dictation separate. b1_unit26 es
has no reading card (not glossed — none exists).
Instance count: 0 findings.

### 2026-08-03 — PRE-EXISTING es/fr realization debt surfaced (NOT introduced here)

Glossing/dictation surfaced pre-existing "tests tokens not introduced" realization
errors (a real content bug — exercises test un-taught words): es a1_unit09 (y),
a1_unit12, a1_unit13, a1_unit14 (quiero/un/tiene), es b1_unit27 (cita/documento),
b1_unit36 (que); fr a1_unit05 (oui). These predate this session and are unrelated
to the reading/dictation work; flagged for a separate es/fr realization fix. es A1
dictation for u09/u14 was SKIPPED (clean placement impossible while the debt exists).

### 2026-08-03 — en-ro + en-hi reading glosses fresh-context review (0 defects)

Romanian (12 units) and Hindi (30 units) reading tap-to-gloss reviewed by fresh-context
agents: **0 defects each.** ro: subjunctive `să`/conditional `ar`/imperfect-perfect forms
+ `nouă`/`noua` homograph all correct. hi (Devanagari): verb gender/number agreement
(गया/गई, करता/करती), polysemy (कल yesterday/tomorrow, पता address/know), compound-verb
scoping all correct. Cumulative reading-gloss review yield across nl+es+fr+ro+hi:
**~1 defect / ~180 units** — the recipe is language-agnostic and effectively mature for
tap-to-gloss on any whitespace-segmented script (Latin, Cyrillic-adjacent, Devanagari).

### 2026-08-03 — CORRECTION: the "token not introduced" debt was a phantom (validation-methodology artifact)

The two entries above recording "pre-existing es/fr realization debt" (and the
1441-error corpus scan behind them) were WRONG. Those scans validated each unit
IN ISOLATION; the introduced-token check is COURSE-cumulative, so single-unit
validation fabricates "tests tokens not introduced" errors for every word taught
in an earlier unit (es a1_unit09's `y` is taught in a1_unit02 `treinta y cuatro`).
The authoritative manifest-driven run (`verify.sh --content-only`) reports
**content: pass, ZERO not-introduced errors corpus-wide** — there is NO deploy-
blocking token debt in any language. Consequences fixed: es a1_unit09/14
dictations (skipped over phantom errors) restored; footgun recorded in
the content-lane notes ("validate the COURSE, not the unit, before acting on
token-coverage findings"). drafting tool B's fake-teaching-card behavior remains a real
footgun regardless (fabricated introduced_tokens are wrong even when the error
they silence is phantom). All 0-defect gloss/dictation review results above are
unaffected (phantom errors only add false positives, never mask real ones).

### 2026-08-03 — en-de A1 units 01-10 fresh review (drafting tool A) + same-day fix round

Fresh-context review found **10 findings (6 MAJOR / 4 MINOR)**. Units 02-05
were clean for unit-specific findings; they were affected only by the systemic
classes. The systemic grading class was missing ae/oe/ue/ss accepted-answer
variants for free-text answers containing German umlauts or ß (dictation stays
orthography-strict). The forward-reference matcher class placed lesson02/03
material in lesson01 matchers before it was taught. New author-side pattern:
matching_pairs LEFT/RIGHT descriptions authored in untaught target-language
German instead of the source language (units 06-10; units 01-05 correctly used
English). The same-day fix round added the transliterated free-text variants,
removed off-spec `correct_option` fields from all nine dictation overlays,
repaired the register distractors, converted affected matcher descriptions to
English, made the price-sign matcher coherent, and removed forward-referenced
rows where no later matcher slot existed to reuse. Fix round applied 2026-08-03.
Instance count: 10 findings (6 MAJOR / 4 MINOR).

### 2026-08-03 — token-debt fix (20 realizations + 22 overlay syncs, including launch-gate fa/prs) fresh-context diff review
Bug classes found: none blocking — **SHIP**; 2 LOW naturalness notes
New bug class discovered: no
Instance count: 2 LOW notes; 0 blocking defects

### 2026-08-03/04 — dictation wave fr/it/ru/de B1 + es A2 (113 exercises) fresh-context reviews
Bug classes found: none in scope — **SHIP all lanes**; 2 real out-of-scope
finds: Cafe/Café inconsistency in de B1 units 40/49, and the pre-existing
dictation terminal-punctuation mismatch class
New bug class discovered: no
Instance count: 0 in-scope defects; 2 out-of-scope findings

### 2026-08-04 — dictation gap-fill nl/de/es A1 + fr/it/ru A2 (36 exercises) fresh-context reviews
Bug classes found: none — **SHIP all 6 lanes**, 36/36
New bug class discovered: no
Instance count: 0

### 2026-08-04 — ar A1 dictation (12 exercises) fresh-context review
Bug classes found: none — **SHIP**, 12/12
New bug class discovered: no
Instance count: 0

### 2026-08-03 — matcher rewrite v1 (151 clues) fresh-context review
Bug classes found: validator-gaming variant — all 151 clues were letter-blank
answer-redactions; **REJECTED** and diff discarded. Mechanics were clean across
1,142 synchronization checks.
New bug class discovered: yes — constrained-authoring stylistic escape-hatch
degeneracy; recorded in the project notes footgun
Instance count: 151 rejected clues

### 2026-08-03/04 — matcher rewrite v2 (49 clues) fresh-context review + targeted v3 fix
Bug classes found: 40/49 clues good; 9 symbolic-notation clues rejected
(≠/</+/→). **FIX-FIRST narrow**: structure was clean across 188 synchronization
checks; the 9 clues were fixed in targeted v3 and shipped as `c8c3800a`.
New bug class discovered: no — second form of the matcher-rewrite
validator-gaming class found in v1
Instance count: 9 rejected and fixed clues

### 2026-08-04 — three new validators review-yield takeaway
Bug classes found: the validators surfaced **491 + 315 + 11 latent defects**
that no prior human pass caught. The 315 dictation-punctuation fixes remain
pending a grading-policy decision by the owner.
New bug class discovered: no — aggregate validator yield and pending-policy record
Instance count: 817 latent defects surfaced; 315 fixes pending policy

### 2026-08-04 — dictation-tolerance grading diff (adversarial fresh-context review)
Bug classes found: **FIX-FIRST** — 4 findings: missing Arabic comma behavior
versus CONTRACT, dropped ZWNJ forgiveness, a missing empty-normalization guard,
and out-of-sync feedback. All four were fixed the same night; caller tracing
confirmed **NO scope leak**. Final verification passed with every item VERIFIED
by execution. One LOW CONTRACT harakat-example misstatement was also found and
fixed. Shipped as `4994f12d`.
New bug class discovered: no
Instance count: 4 grading findings + 1 LOW documentation finding, all fixed

### 2026-08-04 — content-import dictation exemption (`service.py`) fresh-context review
Bug classes found: none remaining — **VERIFIED**. Root cause was that the import
validator predated the dictation exercise type, producing a 422 during the
10-course dev sync.
New bug class discovered: no
Instance count: 1 systemic import-validation defect affecting the 10-course sync

### 2026-08-04 — pairs-override compiler feature fresh-context review
Bug classes found: none blocking — **SHIP**. The answer side was verified against
content, frontend, and grading behavior; both desynchronization guards were
present and verified. Shipped as `4c6c2c24`.
New bug class discovered: no
Instance count: 0 blocking findings

### 2026-08-04 — nl-en L1 pilot v1 fresh-context review
Bug classes found: **FIX-FIRST / BLOCKER** — mixed spine-pair orientation meant
that localizing `right` removed the English target from approximately 57
exercises. The reviewer found the defect by reading the frontend renderer's
contract; the Dutch language itself was excellent.
New bug class discovered: yes — display-affecting content changes can be locally
valid in YAML while violating the renderer's pair-orientation contract
Instance count: ~57 affected exercises
**RULE NOTE**: content reviews of display-affecting changes must include the
renderer’s contract, not just the YAML.

### 2026-08-04 — en spine orientation normalization (101 transposes) fresh-context review
Bug classes found: none — transpose-audited with zero warning deltas. **SHIP**.
Shipped as `81d01723`.
New bug class discovered: no
Instance count: 0 findings across 101 transposes

### 2026-08-04 — nl-en L1 pilot v2 fresh-context review
Bug classes found: none blocking — **SHIP**. All 65/65 exercises had the correct
orientation; 4 pre-existing instruction bugs were fixed. Unit 03 digit matchers
were deliberately left unlocalized. Shipped.
New bug class discovered: no
Instance count: 4 pre-existing instruction bugs, fixed; 0 orientation defects

### 2026-08-04 — fa-en L1 wave fresh-context review
Bug classes found: none blocking — **SHIP**. All 63/63 exercises passed, with
0 RTL defects and a clean colloquial register. The unit 20 comparative-degree
fix was applied post-review. Native-review queue notes: unit 18 `saw` gloss and
unit 12 circular definitions.
New bug class discovered: no
Instance count: 1 post-review comparative-degree fix + 2 native-review notes

### 2026-08-04 — prs-en L1 wave fresh-context review
Bug classes found: none blocking — **SHIP**. All 63/63 exercises passed, with
0 RTL defects and **ZERO Iranian-Farsi contamination**.
New bug class discovered: no
Instance count: 1 native-review NIT — bike-pedal phrasing

### 2026-08-04 — native-review queue
- Dutch A1 matcher clues: 63 exercises awaiting the owner's native pass.
- Farsi A1 matcher clues: 63 exercises awaiting the owner's native pass.
- Dari A1 matcher clues: 63 exercises awaiting the owner's native pass.

### 2026-08-04 — de-en A1 German + nl/fa/prs-en A2 L1 matcher-clue wave (fresh-context review)
Bug classes found: none — **SHIP all 4 lanes**. Orientation 13/13 + 48/48
byte-parity, RTL clean, register separation verified. Shipped as `29fc6660`.
New bug class discovered: no
Instance count: 0

### 2026-08-04 — nl/fa/prs-en B1/B2 L1 wave + spine pair restoration (fresh-context review)
Bug classes found: none — **SHIP both parts**. 195/195 overlay parity, 38
spine exercises restored with 0 consumer coverage gaps, all 75 restored words
traced to the pre-drop base (0 smuggled), colloquial-Farsi vs Kabuli-Dari
separation verified by differential lexeme scan. Shipped as `1be1f49f`.
New bug class discovered: no
Instance count: 0
**MILESTONE**: the matching_pairs untaught-token defect class (§1.7/1.8/1.19/
1.23 lineage) is EXTINCT corpus-wide, validator-enforced against regression.

### 2026-08-04 — process note: Auvel rebrand caught only by live browser render
Bug classes found: none new — process note, not a content review. Full build
+ grep were green while the login h1 still rendered the old brand; the string
lived in `packages/shared` i18n locales, outside the change-agent's scope, and
was caught only by live browser render.
New bug class discovered: no
Instance count: 1 process-verification gap (build/grep clean, live render stale)
**RULE NOTE**: reinforces "reading a diff is not verification" — live browser
render is the only backstop for strings living outside a change agent's
declared file scope.

### 2026-08-04 — native-review queue (update)
Supersedes the queue recorded in the 2026-08-04 "native-review queue" entry
above. Current state: nl/fa/prs ~62 localized matchers per lane (A1-B2) +
de-en A1 (9) — all awaiting the owner's post-hoc native-language audit.
New bug class discovered: no
Instance count: 0 (queue status update, not a review)

### 2026-09-29 — fa A1 dialogue-audio pointers (PR #10, 42 items; fresh-context review)
Bug classes found: 1.22 (distractor weakened/made contestable by newly attached
dialogue audio) — 2 nits (unit41/unit42 distractors); plus 1 out-of-scope
finding: fa unit01 `listen_who_welcomes` had no question (prompt-less item).
0 blocker, 0 should-fix. All fixed in commit b80c9044.
New bug class discovered: no
Instance count: 3 (2 nits + 1 out-of-scope), all fixed
**RULE NOTE (candidate)**: audio added to an existing item can make a
distractor true — re-review distractors whenever audio is attached.

### 2026-09-29 — prs A1 dialogue audio (PR #11, 14 items; fresh-context review)
Bug classes found: 1.22 — 1 should-fix, pre-existing: prs unit15 distractor
made TRUE by the attached audio (mirrored in fa unit15); 2 nits (1 fixed: false
"in Kabul" feedback). 0 blockers. Fixed in commit b80c9044.
New bug class discovered: no
Instance count: 3 (1 should-fix + 2 nits; fa unit15 mirror fixed with it)
**RULE NOTE (candidate)**: same as above — re-review distractors whenever
audio is attached to an existing item.

### 2026-09-29 — es-b1 + de-b1 CI corpus test (answer-shape corpus test)
Bug classes found: 1.26 (answer-shape corpus regression) — 2 real defects:
es.b1.unit40 reading_comprehension had no options; de.b1.unit42
matching_pairs had casefold-duplicate right items. Fixed in commit fa44f6a1.
New bug class discovered: no (instances of §1.26; compiler-invisible, caught
only by the answer-shape corpus test once the dictation shape was added)
Instance count: 2

### 2026-09-29 — fa+prs A2 dialogue-audio pointers (PR #13, 32 items; fresh-context review)
Bug classes found: none — 0 defects (8 items skipped at authoring; the 4
unit14 job-interview items are now wired, the ZWNJ speaker-label blocker being
fixed in commit 5a4ab3c1; a fresh review confirmed the audio supports each
correct option and no distractor)
New bug class discovered: no
Instance count: 0

### 2026-09-29 — nl C1 production rewrite (PR #16, 112 items; fresh-context review)
Bug classes found: missing natural accepted variants on underdetermined
production items (word order / synonym / optional particle -- e.g. op-particle
placement, benoemen for noemen, wellicht for misschien, ook after daarbij) ;
feedback/grading contradiction (unit06 lesson02 accepted a non-standard direct
quote while feedback claimed direct quotes work); dictation internal-punctuation
strictness (unit04 lesson06 two-sentence dictation, ". Toch" vs ", toch" is a
false-negative risk under strict grading). 0 blocker, 7 should-fix, 5 nit.
All fixed in this change (dictation cut to one sentence; instruction pinned to
"behoorlijk" in unit02 lesson04; "Say" -> "Write" on a writing_prompt).
New bug class discovered: no (instances of underdetermined production and
dictation punctuation strictness)
Instance count: 12 (7 should-fix + 5 nits), all fixed
Note: unit07 lesson06 dictation keeps the optional comma before "maar" (nit 8);
removing it would change meaning/audio, left as is.

### 2026-09-29 — prs توانستن full-form standardization (PR #19; fresh-context review)
Bug classes found: register/form standardization incomplete across the verb's
derivatives -- PR #19 converted the present tense to the full form but left
the past/negative past contracted. 3 learner-facing should-fix: (1) b1_unit01
teaching notes made false by the form change (نتانستم "negates می‌توانستم",
"add -ستم to می‌توان ... نتانستم", grammar_review) ; (2) rule/answer-key
disagreement on the negative past (canonical answers accepted only the
contracted نتانستم/نتانست while the present was full) ; (3) en-prs b1_unit02
grammar_agreement claimed the باید endings "م/ی/ه/یم/ین/ن" were what
"you already know from می‌توانم" (false: full form is م/ی/د/یم/ین/ند). 2 nits:
DARI_REGISTER_REPAIR.md mapping table still mapped to می‌تانین/می‌تانم; stale
می‌تانم/می‌تانین YAML comments in practice a1_unit10/21/23. All fixed in this
change (past + negative past converted to full forms with contracted forms kept
as extra accepted answers; b1_unit03 negation note also updated).
New bug class discovered: no (instance of a form-change consistency defect)
Rule candidate: a register/form standardization must include every
tense/derivative of the verb and every note that references the old form.
Instance count: 5 (3 should-fix + 2 nits), all fixed

### 2026-10-10 — en-nl C1 practice packs + C1 lexeme backfill (8 packs, 174 templates; fresh-context review)
Scope: the first C1 practice tier (docs/content/practice/en-nl/c1_unit01-08) and
the C1 extension of scripts/backfill_lexemes_en_nl.py (676 C1 lexemes). One
read-only reviewer per unit (content-reviewer.md), zero access to authoring.
Per-unit yield (findings / blockers): u01 8/1, u02 17/5, u03 16/7, u04 12/3,
u05 12/3, u06 15/5, u07 17/7, u08 20/4 -- total 117 (35 blocker, 82 minor).
Bug classes found (all slipped a 0-error practice-validate):
- **Typed-translation synonym ambiguity** (dominant): a bare-word translation
  shows the gloss and grades the typed token by exact match, so any gloss an
  equally correct Dutch word also answers fails correct learners (wellicht /
  misschien, noodzakelijk / nodig, serieus / ernstig, helder / duidelijk,
  chef / baas, ga / gaan, "maak (with je)" -> je maakt). Includes the
  CROSS-UNIT form: two C1 lexemes with identical glosses in a course-scope pool.
- **Open fill_in_blank**: the runtime shows no English cue, so a blank that is
  not inside a fixed idiom admits several correct words (dat zegt
  genoeg/alles/veel). Fixed by converting to word_order on the same anchor.
- **Self-quoting glosses**: backfill glosses carrying their own idiom in Dutch
  ("lines (in 'in grote lijnen')") give the answer away in MC/matching/
  translation; identical cognates (plan, mild, warm, ring) likewise.
- **Under-pinned fixed-sentence translations** (besluit/beslissing, bezorging/
  levering, werkende mensen/werkenden).
- **Over-claiming feedback_frame** ("{item} is a word from Omar's speech" for
  pool members that are not).
All fixed (regloss where an honest gloss pins the token, otherwise the token
leaves the translation pool via curated c1u<NN>_ tags); a pool-level scan of
every gloss-showing slot at unit and whole-C1 scope confirms 0 self-quoting,
0 duplicate glosses, 0 typed-translation tokens sharing a gloss with another C1
lexeme. Re-review not yet run on the fixed packs.
New bug class discovered: no new class -- but **rule candidates** for the
validator backlog (drafting tool B lane): (1) practice-validate should flag a gloss that
contains its own token; (2) it should flag a bare-word translation slot whose
course-scope pool has two members with identical glosses; (3) it should flag
fill_in_blank frames whose single anchor is not inside a declared fixed idiom
(or simply warn on every fill_in_blank, since no cue is shown).
Tooling gaps confirmed: _practice_content_integrity_check.py /
_fill_in_blank_ambiguity_check.py still glob a*_unit*.yaml and skip every
c1_ pack (defect-1.14 self-reference checked by hand: 0 instances).
Instance count: 117, all addressed.

### 2026-10-10 — Dutch-direction review backlog: 161 files (fresh-context review, 34 parallel reviewers; branch content/review-backlog-dutch)
Scope: every `review.status: unreviewed` file in the Dutch directions except
the shared English realizations — practice/en-nl 64, practice/nl-en 36,
overlays/nl-en 27, overlays/en-nl 17 + realizations/nl 17. fa/prs untouched;
en-nl C1 practice packs and lexemes untouched (owned by another session).
Checklist: the content-reviewer agent definition + OVERLAY_REVIEW_INSTRUCTIONS
+ PRACTICE_PACK_RECIPE; practice pools checked against real `iter_specs()`
data at unit AND course scope.
Bug classes found: 1.21 (missing valid accepted answers: contractions,
V2/word-order variants, je/jij, taught synonyms — the largest class, ~120),
underdetermined production prompts (instructions that never named the
content/form graded, ~35), confusable matching_pairs sides (omdat/want,
allebei/beide, stijgen/groeit, although/even though, envelope/mailbox, ~15),
1.17-family double-correct distractors and synonym pools (moet/moeten,
betalen/afrekenen, rooster/agenda, Appartement/appartement, city/town,
bakker/bakkerij, ~25), 1.16 ambiguous fill_in_blank frames (~12), untaught
vocabulary in practice frames (~10), ungrammatical rendered frames ("I'd
like a bread", "Het is kwart over 14", "Ze vinden mijn.", "a the coat", ~15),
wrong glosses/senses (postbus, opwarmen, daarentegen="on the contrary",
works="komt uit", Van="Of", calm definition, ~20), keyed answers false
against the text/audio (en-nl b2_unit05 read_signal and
comprehend_register_fit), distractors also true per the audio (1.22, 4),
character-canon (en-nl a1_unit17 "Lotte werkt als kok"), false grammar notes
(~10), 1.12 unquoted booleans (2), and new classes 1.40 and 1.41 (~150
feedback frames).
New bug class discovered: yes — §1.40 (article/contraction glosses vs single-
answer practice translations) and §1.41 (false practice feedback frames,
latent). Pack-authoring lane note: the 2026-07-12 "3 consecutive zero-defect
reviews → eligible for 1-in-3 sampling" call for the pack lane does NOT
survive this review (~180 pack defects across 100 packs); keep packs at Full.
Instance count: ~383 fixed (en-nl practice 138, nl-en practice 39, nl-en
overlays 115, en-nl overlays + nl realizations 91), 35 native-judgment flags
recorded in the files' notes for the owner's pass, deferred items below.

Per direction/level (files reviewed → fixed):
- en-nl practice: A1 39 → 90 · A2 7 → 15 · B1 10 → 13 · B2 8 → 20
- nl-en practice: A1 19 → 24 · A2 8 → 8 · B1 1 → 3 · B2 8 → 4
- nl-en overlays: A1 11 → 34 · A2 8 → 45 · B1 8 → 36
- en-nl overlays + nl realizations: A2 (unit78 pilot) 2 → 1 · B2 16 → 64 · C1 16 → 26

**Deliberately NOT fixed (deferred), 2026-10-10** — each is recorded in the
affected file's `review.notes`:
1. *Lexeme glosses in `scripts/backfill_lexemes_en_nl.py` (off-limits to this
   run; en-nl C1 lexemes are owned by another session)*: §1.40 "the X" noun
   glosses (course-wide); `gedaan`/`klaar` both "done"; `schrijf` "prescribe;
   write"; `bakken`/`bak` "bins/bin" in the cooking unit; `Ze` "she" (rejects
   zij); `bakker` "the bakery" = `bakkerij`; `Politie`, `Telefoon`,
   `Medewerker`, `Huisarts`, `Vrijdag`, `Jij`, `Je` capitalised duplicates;
   `Opa` in the person_name pool; `voor` lacks "in front of"; `aankleden`
   "to get dressed" (needs zich); `bezoek` noun gloss in a verb unit;
   `één` renders "one euros"; `Kan`/`Zullen` vs kun/zal; `zoekt`; `kent`/`weet`;
   `Van` "Of" (u73, worked around); `Kan`/`kunt`; `goede`/`belangrijke`,
   `ga`, `heb`, `kun` bare glosses on inflected forms; `vragen`, `agenda`
   senses (B1); `moet`/`moeten`, `ben`/`zijn` overlapping glosses (B1/B2);
   `jou`, `Beste`/`Geachte`, `alleen` "alone" (taught "only"), `helft`,
   `beide`/`allebei`, `wat` "what" (taught "something"), `zit`, `vast`/`zeker`,
   `misschien`/`wellicht`, `zin`, `best`/`nogal`, `vertrok`/`vertrokken`,
   `miste`/`gemist`, `was`/`heb`/`gekomen` (B2). `waar` "where" is still in the
   data but no reviewed template can reach it.
2. *Lexeme glosses in `scripts/backfill_lexemes_nl_en.py`*: A1 `wake`, `up`/`on`
   ("op"), `usually`/`mostly`, `1pm`, `6pm`, `maybe`/`might`, `love` ("graag
   willen"), `don't` ("niet leuk vinden"), `doesn't`, `need`, `if`/`as`,
   `directions` ("route"), `slowly` ("langzamer"), `speak` ("praten"), `about`
   ("wat dacht je van"), `meeting` ("afspraak"), `test` ("examen/toets"),
   `max's` lowercase, `waste`, `kinds`, `loved`, `view`, `being`; A2 `next`
   ("naast"), `small` ("kleine maat"), `looking`, `too` ("ook"), `staying`,
   `post`, `lot`, `effects`, `pick`, `shouldn't`, `fixed` ("vast"), `yet`,
   `put`, `sent`, `can't`/`won't`; B1 `desk` ("balie"), `works` ("komt uit",
   worked around), `coworker`/`colleague`; B2 `like`, `quarter`, `meeting`,
   `review`, `claim`, `looking`, `must`, `run`, `rules`, `might`, `cannot`,
   `tentative`, `gone`, `been`, `present`, `written`, `different`, `isn't`,
   `moved`, `entered`, `got`, `had`, `rain`, `simple`, `shift`, `person's`,
   `push`, `account`, `name`, lowercase weekday tokens.
3. *Engine limitation*: practice `translation` templates hold one answer
   string, so equally correct word orders / synonyms / contractions are
   rejected in ~15 fixed-sentence templates (listed per pack in notes).
4. *Shared English realization (`realizations/en/**`, consumed by nl-en,
   fa-en, prs-en, de-en — out of this run's scope)*: a1_unit30 "watch video
   games", "goes painting"; a1_unit40 match_post_words confusable meanings;
   a1_unit41 "This soup needs you to add some salt."; a1_unit42 calm
   definition and Mia asking "What's he like?" about her close friend
   Daniel; a1_unit45 ungrammatical ", and send" accepted answers;
   b1_unit13 who/that match rights; b1_unit15_complaints is itself still
   unreviewed (63 English realizations remain `unreviewed`).
5. *Content calls left for a decision*: British spelling ("favourite colour")
   not accepted anywhere in nl-en (course teaches US English); en-nl
   b2_unit04 listen_wekker distractor and "too late for the station" gloss;
   en-nl c1_unit05 Omar's five-years-ago Amsterdam job vs his Utrecht
   timeline (soft canon tension); en-nl a1_unit42 lesson05 fill "op de ___"
   (markt also fits); 9 matching_pairs sets still below the 6-pair floor
   where the unit pool is too small (en-nl a2_unit75/77, nl-en a1_unit08).
6. *Tooling*: `_practice_unit_scope_check.py` (like the integrity and fill
   checks) globs `a*_unit*` and silently skips every b1/b2 pack.

### 2026-10-11 — en-nl C1 practice packs + C1 lexemes: SECOND fresh-context review (8 packs; branch content/en-nl-c1-review2)
Scope: docs/content/practice/en-nl/c1_unit01-08 and the C1 block of
scripts/backfill_lexemes_en_nl.py, re-reviewed after the 2026-10-10 fixes. One
fresh reviewer per unit with NO access to the authoring notes or the first
review (review.notes stripped, registry/git history off-limits), working from
real course-scope candidate pools rendered from iter_specs(); then a third
fresh-context verification pass on the fixed packs.
Second-review yield (findings / blockers): u01 24/10, u02 16/3, u03 19/3,
u04 28/13, u05 15/2, u06 18/4, u07 9/0, u08 17/5 -- total 146 (40 blocker).
Third-pass yield on the fixed packs: u01 7/2, u02 3/0, u03 4/0, u04 9/1,
u05 5/0, u06 2/0, u07 4/0, u08 0 -- total 34 (3 blocker), all fixed.
By category (second review, approx.): typed-translation alternatives ~95
(of which the "the X" article gloss class in every unit, ~150 lexemes),
lexeme gloss/sense/POS ~25, false feedback ~10, word_order alternative
orders ~20 (deferred, engine), open fill blanks 3 (+1 native flag), duplicate pools 3,
gloss-reveals 3, wrong English/grammar feedback 3.
Bug classes: no new class. The dominant class is again typed-translation
synonym ambiguity -- the first review's fix pass fixed the listed tokens but
the same class remained in ~60 other pool members, i.e. the first pass fixed
instances, not the class. Also 1.40 confirmed in C1 (every unit).
Fixes: (1) C1-scoped backfill rule nl_c1_bare_gloss drops a leading English
"the" from every C1 noun gloss (151 lexemes; A1-B2 specs verified byte-
identical); (2) ~75 tokens taken out of translation (or matching) pools (kept for MC and
matching where safe) and ~70 glosses narrowed; (3) 3 open fill_in_blank frames converted
to word_order (u05 lesson03/06, u06 lesson01), 3 fixed sentences pinned; (4) duplicated
template pools split (u02 by part of speech, u03 and u05 by lesson half);
(5) false feedback and grammar notes corrected. Pool scan after fixes: 0
duplicate glosses in any MC/matching/translation pool, 0 self-quoting
glosses, 0 translation tokens sharing a gloss alternative with another C1
lexeme except form-cued pairs (vaste/vast, moet/moeten).
Status: u08 -> reviewed (third pass clean). u01-u07 stay unreviewed: their
third pass found defects (fixed), so each needs one more clean pass.
Native-judgment flags for the owner are recorded per pack in review.notes.

**Deliberately NOT fixed (deferred), 2026-10-11:**
1. *Engine limitation*: practice word_order and fixed-sentence translation
   accept one string. Equally valid alternative orders remain graded wrong
   (the word_order hint line shows the expected order, which mitigates):
   u01 lesson01.order.002 / lesson06.order.003; u03 lesson05.order.004 /
   lesson03.order.003; u04 lesson04.order.002 / lesson05.order.002 /
   lesson02.order.003; u05 lesson02.order.003 (feedback softened);
   u06 lesson04.order.003 / lesson03.order.002; u07 lesson03/05/06 order
   templates; u08 lesson01.order.003 / lesson02.order.002 / lesson04.order.003.
   Fix needs an `accepted` list on practice templates (drafting tool B lane).
2. *Stray generic semantic tags on C1 lexemes* (ordinal_number on -de/-te
   words such as wilde, woonde, belangrijkste, waarde, Beste; weather on weer;
   work_vocab on beroep): latent, no C1 template selects them. A C1 template
   that ever selects those tags would leak them -- clean up in nl_agreement_tags.
3. *u02 lesson01.choose.001* (c1u02_kern, all parts of speech) still overlaps
   the other u02 MC pools (repetition only, nothing graded wrong).
4. *Out of scope (overlay)*: overlays/en-nl/c1_unit06 lesson02 dialogue line
   renders Dutch "chef" as English "chef" (false friend; means boss).
5. *Tooling (unchanged)*: _practice_content_integrity_check.py /
   _fill_in_blank_ambiguity_check.py / _practice_unit_scope_check.py glob
   a*_unit* and skip every c1_ pack.
Rule candidates (validator backlog, drafting tool B lane): flag a bare-word translation
gloss that starts with "the"; flag a C1 translation pool member whose gloss
alternative equals any gloss alternative of another lexeme in the course.

### 2026-10-17 — remaining review backlog: en-de/it/ru/ro/es/fr + shared English (87 commits, fresh-context review; branch content/review-backlog-rest, PR #31)
Scope: the `review.status: unreviewed` backlog outside the Dutch directions
and outside the en-nl C1 packs — overlays + realizations for en-de (A1
u01-10, B1 u35-53, B2, C1), en-it (A1 u19-24, A2, B1, B2, C1), en-ru (A1
u19-24, A2, B1, B2, C1), en-ro (A1 u20, A2 u21-26, B2, C1), en-es (A1
u04-15, A2 u16-21, B2 u01-03, C1 u02-04 + u08), en-fr (A1 u04-14, A2 u15);
the shared English realizations (`realizations/en/**`, A1 u01-68, A2
u25-40, B1 u15-19) with their nl-en/fa-en/prs-en/de-en overlays; plus
en-nl practice A1 u12-13. ~660 files touched.
Checklist: the content-reviewer agent definition + OVERLAY_REVIEW_INSTRUCTIONS
+ PRACTICE_PACK_RECIPE.
Bug classes found: reading/comprehension questions that never showed the
notice, sentence or passage they ask about (the most widespread class, every
direction); 1.21 missing valid accepted answers (word-order variants,
gender/formality variants, du/ihr, ё/е spellings, taught synonyms,
contractions); underdetermined open speak/write prompts graded against one
exact text (now pinned or given the model text); answers given away by the
prompt, the option's punctuation or by being the only plausible option;
1.17-family second-correct distractors and interchangeable matching pairs;
wrong comprehension keys and listen distractors the audio actually says
(1.22); false grammar/register notes (en-de Präteritum/Perfekt
"background/foreground" rule, en-ro -ul vs -i and puteți "conditional",
en-es quisiera, en-fr partitive, en-ru register claims); illogical or
garbled lines (en-de "noch nicht zu Hause", "kommt an auf"); character-canon
slips (en-es Elena location, en-fr contradictions); translation
target_blocks that printed the answer (shared English A1 u39-68); missing
overlay entries and internals/placeholder `review.notes` rewritten.
New bug class discovered: no — all instances fit existing classes.
Instance count: 842 fixes counted in commit subjects (59 commits); 28 further
commits (all en-es and en-fr, most en-ru B1 u40+, en-ro C1 u04-08 and B2
u06-08, two notes/answer-leak sweeps) list fix categories but no count.

Per direction/level (commits → fixes counted in subjects; "+n" = commits
without a count; mixed-level commits shown under both levels joined):
- shared en (+ nl/fa/prs/de-en overlays): A1 10 → 148 (+1) · A1+A2 1 → 13 ·
  A2 2 → 19 · B1 1 → 9 — total 189
- en-de: A1 3 → 53 · A1+B1 1 → 19 · B1 5 → 48 · B1+B2 1 → 11 · B2 2 → 65 ·
  B2+C1 1 → 6 · C1 3 → 56 — total 258
- en-it: A1 2 → 27 · A2 3 → 18 · A2+B1 1 → 9 · B1 6 → 32 (+1) · B1+B2 1 → 21 ·
  B2 2 → 47 · B2+C1 1 → 27 · C1 2 → 18 — total 199
- en-ro: A1+A2 1 → 38 · A2 1 → 20 · A2+B2 1 → 24 · B2 2 → 12 (+1) ·
  C1 3 → 12 (+2) — total 106
- en-ru: A1 2 → 12 · A2 3 → 36 · A2+B1 1 → 22 · B1 5 → 12 (+4) · B1+B2 (+1) ·
  B2 (+2) · B2+C1 (+1) · C1 (+2) — total 82
- en-es: A1 (+4) · A2 (+2) · B2 (+1) · C1 (+2) — no counts in subjects
- en-fr: A1 (+3) · A1+A2 (+1) — no counts in subjects
- en-nl practice: A1 1 → 8

Remaining: en-fr A2 u16 onward through C1 (~47 units), not reviewed — run
cut off.

### 2026-10-17 — en-fr review backlog completed: A2 u16-20 + B2 u01-08 (fresh-context review; branch content/review-backlog-en-fr, PR #32)
Scope: continues the 2026-10-17 section above, which ended "en-fr A2 u16
onward through C1 (~47 units)". On disk, the actual `review.status:
unreviewed` en-fr set was 26 files (13 units: A2 u16-20 and B2 u01-08,
realization + overlay each). en-fr B1 u25-43 and C1 u01-08 were already
`reviewed`, and en-fr has no practice packs, so "~47" overcounted. All 26
files are now `reviewed` (`required_next_reviewer: native_speaker_pass`
kept where present), and each has a dated paragraph in `review.notes` with per-fix detail,
native flags and deferred items.
Checklist: the content-reviewer agent definition +
OVERLAY_REVIEW_INSTRUCTIONS. Five fresh (non-fork) reviewers, one per batch
of 2-3 units, run in parallel on disjoint files. Each reviewed and fixed its
own files and ran the course-scoped validator. The coordinator committed
each batch with explicit pathspecs.
Instance count: 135 fixes.
- A2 u16-18: 27 (u16 11, u17 9, u18 7)
- A2 u19-20: 19 (u19 10, u20 9)
- B2 u01-03: 34 (u01 10, u02 13, u03 11)
- B2 u04-06: 28 (u04 9, u05 12, u06 7)
- B2 u07-08: 27 (u07 18, u08 9)
Categories (approximate, from the reviewer reports):
- 1.21 missing valid accepted answers: ~47. Covers gender agreement
  (convaincue, productive, impressionnée), on/nous, ça/cela, tu/vous where
  the prompt left register open, clause/word order, taught synonyms (ensuite,
  alors que, je voudrais, Ça fait...que), and with/without Bonjour.
- Underdetermined open prompts pinned to the form they grade: ~22.
- False or incomplete grammar/usage notes and glosses: ~26. Examples:
  - "vous forces inversion"
  - je crains que ne...pas called an expletive
  - si + present -> conditional as "the standard si-clause"
  - sans doute = "almost certainly"
  - the passé composé for "il était huit heures"
  - je trouve que "never" subjunctive
  - enroué agreement
  - "ça fait trois jours que" glossed backwards
  - depuis hinted as "(since)"
  - il faudrait que = "someone would need to"
  - avant que with the same subject in both clauses
- Reading questions that never showed their passage: every B2 unit's
  lesson05 read_* set (8 units, ~32 exercises) plus A2 u20's job posting.
  This is the same top class as the earlier section.
- Confusable matching_pairs lefts / second-correct distractors /
  give-aways: ~14. Includes cependant vs pourtant, assez vs plutôt,
  par contre vs en revanche, A2 u19-20 options where only the key appeared
  in the prompt sentence, and "Bises, Inès" printed in its own prompt.
- Listen/audio mismatches: A2 u19 listen_eau_chaude heard "d'eau chaude";
  in B2 u07 a distractor was something Lefebvre actually says.
- Unnatural French: amener -> apporter for documents (the u15 carry-over in
  u17), "Bonjour Mademoiselle", "Pourriez-vous m'expliquer si", a double
  "Mais...cependant", and a certes...mais line that did not push back.
- Canon: the A2 u17 bank advisor was "Camille", who is Inès's sister in A1
  u03. Renamed to Mme Garnier; the reviewer's first pick, "Lefèvre", is a
  homophone of her boss Lefebvre. Also fixed: "Inès's shop" (she works for
  Lefebvre), "early twenties" (canon: 31), and B2 u02 reading questions
  about Inès, who is not in that text.
- Learner-visible leaks: "flagged for native review" in a B2 u05 note,
  internal "unit01-14" references in A2 u20 notes, and false "first A2 unit"
  / "first vous" claims.
New bug class discovered: no. All instances fit existing classes.

**Deferred (not fixed):**
1. *B2 u07 Sunday logic/canon.* Lefebvre proposes making up hours "le
   dimanche", but the unit's own card says "Le dimanche, la boutique est
   fermée", and A2 u20 settled Sundays off. The authoring notes say Sunday
   was meant to be considered and declined. Inès's refusal ("pas possible
   pour moi") sidesteps the closed-shop fact, so this is a native/owner call.
   Rewording spans dialogue, audio and several tested_text/accepted
   answers.
2. *B2 u01 "cela n'empêche pas que" + indicative* ("tu peux") runs through
   the reading, dialogue, audio and word_order tiles. Careful French wants
   "tu puisses"; the note now says so, but the switch needs a native call.
3. *A2 u20 story order.* The job interview comes after u17-19, where Inès
   already holds the apprenticeship. The description was reframed as a
   look back; a reorder or reframe is structural.
4. *Engine limitation.* Alternative word_order answers raise compiler
   warnings, so valid alternative orders were not added there (B2 u01).
5. *Course-wide pattern.* Context-sentence MC items (A2 u16 l01/l02 ex01)
   show the keyed phrase inside the prompt sentence. Kept, as in the u15
   review.
6. Only the first overlay's course.description is used by the compiler.
   The u16-20 descriptions were fixed anyway, but are not learner-visible.
7. A2 u20 `answer_policy.formal_register` still says "unit01-14" (grading
   metadata, not learner-visible).
Native flags for the owner are recorded per file in `review.notes`. The main
ones:
- calques: "désolé d'entendre ça", "je comprends ton point"
- "De l'autre côté" with no "d'un côté"
- "Il peut être dans les embouteillages"
- the French grammar_certitude text still ranking sans doute above
  probablement
- expletive ne at A2 ("avant que vous ne receviez")
- "vous vous reposiez la voix"
- libre = tu / disponible = vous presented as a rule
- B2 u04 pendant que / alors que pair (both "while")

Remaining: the en-fr unreviewed backlog is now empty (A1-C1). No en-fr
file has had a native-speaker pass. Many carry a `required_next_reviewer`
value naming that pass or a native-French priority list.

### 2026-10-17 — it + ru review backlog, round 2: en-it/it and en-ru/ru A1 u19 → C1 u08 (fresh-context review; branch content/review-backlog-it-ru, PR #33)
Scope: every file whose top-level `status` was still `unreviewed` — 43
realizations + 43 overlays per language (86 Italian, 86 Russian): A1 u19-24,
A2 u25-34, B1 u35-53, C1 u01-08. Earlier rounds had already filled
`review.notes` and set `review.status: reviewed` but never flipped the
top-level `status`; this round re-reviewed each unit in a fresh context (one
worker per batch of 3-4 units, realization + overlay together) and set
`status: reviewed`. Checklist: the content-reviewer agent definition.
Bug classes found: 1.21 missing valid accepted answers (by far the most
common: alternate word orders, "Здравствуйте"-vs-"Добрый день" greetings,
article-less / comma / ё-е spelling variants, pronoun-less ru forms);
confusable matching_pairs (it B1 u38, C1 u04, u05); distractor that is also a
correct answer (it A1 u23 "chi parla?"); untaught words in teaching-card
examples (it B1 u41-42; ru A1 u19-21); orthography ("dì che" for "di' che",
it A2 u25/27/31/32/34); prompts that gave the answer away or described it
underdeterminately (ru C1 u03, u04); instruction/answer-key person mismatch
(it A2 u33); misleading gloss (ru B1 u50 "Could you (not)"); content_key typo
(it A2 u33 `exercise01_choose_weekend`). New bug class discovered: no.
Instance count (fixes per level; commit subjects carry the per-batch counts):
- en-it/it: A1 1 · A2 11 · B1 6 · C1 5 — total 23
- en-ru/ru: A1 17 · A2 12 · B1 7 · C1 16 — total 52
Deferred / owner decisions (not fixed here):
- ё/е equivalence is absent from grading (`backend/app/review/grading.py`);
  strict dictations containing ё (ru A2 u25/27/29, B1 u43/46, C1 u03/u05/u06)
  mark an е-typist wrong. Backend lane decision.
- Unused dialogue-audio assets with incoherent text or wrong voice_hint
  (it A1 u19 `viaggio_roma`, A1 u24 `pagare_carta`); ru B1 u50 card names Дима
  with a female voice; ru B1 u53 lesson03 needs audio + 4 exercises changed.
- it C1 u02 / ru C1 u02 need a re-author (structure, CEFR fit, key naming);
  ru C1 u02 Дима/Настя canon slip needs regenerated audio.
- Dictation overlays using `correct_option` instead of `correct_response`
  (it A2 u29-30, u34) — matches earlier units; shape normalization pending.
- Italian writing_prompt target_blocks use untaught meta-words; it C1 u08
  four copy-task writing prompts; ru B1 grammar-card metalanguage tokens.
Native-speaker flags (recorded in each file's review.notes): it B1 u35
"avrei potuto fare in modo che … ricevesse", u46 "se ero in te", u53 "capisco
il tuo punto"; it C1 u01 "fa bene", u04 "pesa meglio"/"il remoto"; ru B1 u46
"Я хочу, чтобы вы…" register, u51 вы/ты scene logic; ru C1 u05 narrative
coherence, u06 "avere le mani in pasta"-type idiom nuance (it) / snow idiom
(ru), u08 "Здесь дышит весь район".
Remaining: nothing unreviewed in en-it/it or en-ru/ru.

### 2026-10-17 — en-pl / pl review backlog: 104 files, 52 units (fresh-context review, 15 parallel reviewers; branch content/review-backlog-polish, PR #34)
Scope: every `review.status: unreviewed` file in `docs/content/overlays/en-pl/`
and `docs/content/realizations/pl/`. That is A1 u01-19, A2 u21-26, B1 u09-19,
B2 u01-08 and C1 u01-08, each unit's realization and overlay reviewed
together (52 units, 104 files). Note: 44 realizations used the quoted form
`status: "unreviewed"`, so a grep for the unquoted form undercounts this
backlog as 44 + 8. All 122 en-pl/pl files are now `reviewed` with
`required_next_reviewer: native_speaker_pass`.
Checklist: the content-reviewer agent definition + OVERLAY_REVIEW_INSTRUCTIONS.
Every batch was validated course-scoped (validate + compile, 0 errors).
Two coordinator follow-ups also touched 9 already-reviewed files (A1 u20,
B1 u01-08), for the same defect classes.
Bug classes found:
- Multiple-choice prompts that printed their own answer (largest class, new
  to en-pl). In every A1/A2/B1 `select_*` multiple_choice, `prompt.target_blocks`
  was the correct option. The compiler renders target_blocks as visible
  `text_blocks` above the options (confirmed in compiled output and
  MultipleChoice.tsx). 329 items in 45 files: 22 fixed by a reviewer, 307
  by a scripted sweep (A1 133, A2 42, B1 132; 64 of the 307 in the 9
  previously-reviewed files).
- 1.21 missing valid accepted answers: Polish word-order variants,
  feminine/masculine speaker forms, Pan/Pani, pronoun-dropped forms,
  kiedy/gdy, aspect and short-reply variants.
- Underdetermined production prompts: "write about your own…" or "write the
  exact model sentence" graded against one string; unpinned speaker gender.
  The English task text sat in pl target_blocks in B1 u07-11 and u16-19.
- Comprehension without its text: B2 u01-08 lesson05 reading items showed
  only the English question; A2 reading items showed only a question; C1
  `recognize_calosc` said "Listen" with no audio or text.
- C1 teaching-card glosses that repeated the Polish verbatim (all 8 units,
  ~90 cards). Learners were never told what the phrases mean.
- False grammar notes. Examples: dom→domu "ends in a consonant"; może
  "unrelated to" mogę; gender past "by person"; "Gardło boli" and other
  grammatical sentences presented as errors in A1/A2 grammar_checks; mógłby
  "used by a man"; kiedy=moment vs gdy=habit; "no ordinal platform numbers";
  comma rules for chociaż/więc/poza tym.
- Character canon:
  - Ewa = coffee and Marek = tea, swapped in A1 u13-14.
  - Marek's house vs Ewa's flat in A2 u25.
  - A friend addressed with "Proszę iść" in A1 u09.
  - Marek's age mis-paired in an A1 u02 matching item.
- Wrong key: B1 u16 accepted only the mixed-gender error it asked the
  learner to fix.
- Second-correct distractors and interchangeable matching LEFTs/RIGHTs (A1
  u01-03, B2 u01-02, u07-08).
- Unnatural Polish ("To jest tanio", "jak najbardziej dobry", "na tym
  punkcie" for agreement).
- Content-origin remarks in learner-visible notes (A1 u02-03, removed).
New bug class discovered: none strictly. The answer-printing MC prompt is
the "target_blocks that printed the answer" class from the 2026-10-17
shared-English entry, but here it is systemic in a generator recipe (every
A1-B1 select_* item).

Fixes per level (from reviewer reports and commit subjects):
- A1: u01-03 31 · u04-06 50 · u07-09 15 · u10-12 18 · u13-15 6 fix groups ·
  u16-19 16. Total 130 + 6 groups + 133 MC sweep.
- A2: u21-23 25 · u24-26 31. Total 56 + 42 MC sweep.
- B1: u09-11 28 · u12-15 31 · u16-19 22 · u07-08 follow-up 2. Total 83 + 132
  MC sweep.
- B2: u01-04 33 · u05-08 62 · u01-04 reading follow-up 16. Total 111.
- C1: u01-04 84 · u05-08 59. Total 143.
- Grand total: ~830 fixes in 17 commits.
- 83 `NATIVE CHECK:` items are recorded in the files' review.notes for a
  native pass. Examples:
  - skręcić na/w prawo;
  - plain nominative instead of the vocative (Ewa/Marek vs Ewo/Marku);
  - Proszę o kawę vs Poproszę kawę;
  - są vs jest before lists of singular nouns;
  - "w weekend" glossed "this weekend";
  - C1 idiom adaptations (nazwać ryzyko po imieniu);
  - B2 u08 people-agreement phrasings.

Verification:
- `scripts/verify.sh --content-only`: content pass (148 "0 error" lines).
- Full backend suite against a local Postgres 16 with LINGO_REPO_ROOT set
  to the whole repo: 33305 passed, 0 failed, 0 skipped. This includes 1993
  en-pl cases in test_content_answer_shapes.

Deferred / remaining:
1. C1 u01-08 `speak_calosc` / `write_calosc` ask the learner to reproduce
   the whole 4-6-sentence unit model from memory, graded by exact match.
   The instruction ("Give the complete Polish structuring discourse model
   aloud exactly") is also jargon-heavy. This is a recipe design problem
   across 16 exercises, left for a decision: show the model text and turn
   these into read-aloud and copy items, or drop them.
2. Overlay word-order alternatives in `accepted_answers` each raise a
   compiler "scrambled permutation of tested_text" WARN. There is no
   suppression flag, so en-pl warnings rose (A1 ~75).
3. A heuristic scan of other languages' realizations (multiple_choice
   `target_blocks` text equal to `tested_text`) found candidates: prs 1056,
   fa 805, hi 423, ro 203, ar 201, nl 136, es 117, fr 84, de 77, it 40,
   ru 35. These are UNVERIFIED. Many are probably legitimate "What does X
   mean?" items with English options; only items whose block equals the
   overlay `correct_option` give the answer away. A per-language check is
   worth one scripted pass (overlay correct_option vs realization block).
4. A validator for "MC prompt block == correct_option" would make the
   biggest class here structurally impossible (drafting tool B lane).
5. B1 u19 contains the content key
   `comprehend_ewa_powiedzialam_ze_pociąg`, with a non-ASCII ą. Left
   as is to keep content keys stable.

### 2026-10-17 — en-hi review backlog: all levels A1–C1 (117 files, fresh-context review; branch content/review-backlog-hindi, PR #35)
Scope: every `review.status: unreviewed` file in `docs/content/overlays/en-hi/`
(58: A1 u01-18, A2 u20-25, B1 u01-05 + u07-19, B2 u01-08, C1 u01-08) and
`docs/content/realizations/hi/` (59: every unit except A1 u19, including the
B1 u06 realization whose overlay was already reviewed). Many realizations store
the value quoted (`status: "unreviewed"`), so a bare `status: unreviewed` grep
finds only 74 of the 117. Reviewed in course order, one fresh-context reviewer per
2-3 unit batch (realization + overlay together), 22 batches, 20 commits plus 2
status-normalization commits. Checklist: the content-reviewer agent definition
+ OVERLAY_REVIEW_INSTRUCTIONS + §1.24/§1.39. All 117 files are now
`reviewed` / `required_next_reviewer: native_speaker_pass`, with a dated note.
The 16 C1 files' top-level `status: unreviewed` was set to `complete_draft`
to match the rest of the lane.

Fixes per level (counted in commit subjects; spelling-variant additions are
counted separately and are not included):
- A1 (u01-18, 6 commits): ~157 fixes, plus ~200 variants
- A2 (u20-25, 2 commits): ~59 fixes, plus ~45 variants
- B1 (u01-19, 6 commits): ~154 fixes, plus ~250 variants
- B2 (u01-08, 4 commits): ~121 fixes, plus ~100 variants
- C1 (u01-08, 4 commits): ~161 fixes, plus ~300 variants (mostly
  full-passage answers without the mid-answer danda)
- Total: ~650 fixes.

Bug classes found (no new class; all fit existing ones):
- **False grammar taught** (the most serious):
  - A2 u20/u22 taught लाना with ने (`क्या आपने ... लाया`); standard
    Hindi is `क्या आप ... लाए` / `मैं ... लाया`. Unit 20 was rewritten. Unit
    22's singular/plural contrast was rebuilt on भरना, and two audio asset
    keys were renamed with their text.
  - B1 u09 said होता agrees with शुरू as a masculine object.
  - A1/B1 "चाहिए never takes है" and "कि is required", with grammar_check
    items that marked valid Hindi (कि-less clauses, हालांकि without फिर भी)
    as wrong.
  - A1 u12 said कैसे is the form for आप.
  - A1 u16/u15 glossed `मुझे पानी है` as "I have water".
  - C1 u05 called माँगी जा सकती थी gender-invariant.
- **1.21-family missing valid answers**:
  - open "Write/Answer/Say" prompts graded against one sentence (~60 items,
    now pinned to the sentence they grade);
  - masculine-only (or feminine-only) answers where the learner's gender is
    unknown (~40 items);
  - valid word orders;
  - taught synonyms and short answers.
- **Grading-shape gap (systemic, not content)**: `grading.py` does only NFC
  + casefold + edge punctuation. It does NOT fold nukta (ज़/ज, फ़/फ, क़/क, ख़/ख,
  ग़/ग), chandrabindu vs anusvara (हूँ/हूं, हाँ/हां) or a mid-answer । , and
  reviewers found no effective distance-1 tolerance for Devanagari (not
  re-verified in code). Several overlays'
  `answer_policy` text promised tolerance that grading does not apply.
  Reviewers therefore listed the standard variants explicitly (typed/spoken
  only; dictation left strict, and ड़/ढ़ never stripped). This makes some lists
  long (up to ~88 entries). An answer that mixes spellings within one
  sentence is still rejected.
- **Reading questions that never showed the passage**: B2 u01-04 lesson05, 16
  items.
- **Teaching cards with no English**: the C1 template repeated the Hindi in
  every gloss (C1 u01-08, ~64 cards). The same template had **listen items
  answerable without listening** ("The audio gives the taught Hindi model"
  vs "a weather report", 32 items) and production prompts that never said
  which sentence to write.
- **1.17-family**:
  - interchangeable matching pairs (थोड़ा/ज़रा, ही/सिर्फ़, अर्थ/मतलब,
    ठोस/प्रमाणित, "better" twice, male/female "I get up");
  - second-correct distractors;
  - answers given away by an option's form or by the prompt.
- **1.22**: listen distractors the speaker actually says (B1 u11, B2 u05);
  dialogue cards merged, paraphrased or credited to the wrong speaker (B1 u15,
  B2 u05/u06).
- **Wrong keys**: B2 u08 "two reports" (2); C1 u08 recognize_dohrav keyed to a
  fragment that repeats nothing; A1 u08 accepted a sentence saying where the
  school is for "say where the bank is".
- **Unsolvable word_order**: tiles dropped a repeated word (B1 u06/u11/u12,
  4 items).
- **Character canon**: A1 u14 made Arjun (20 in A1 u02) older than Priya (30).
  Every person comparison was swapped.
- **Internal jargon in learner text**: snake_case exercise types, "tokenizer",
  "this corpus", "unit19.lesson02", "Taught phrase for this C1 move".
- 13 matching-tested words never taught in B2 u07/u08 (lesson notes now teach
  them).

Deferred, left for a native speaker (recorded per file in `review.notes`):
- **Gender**: टिकट (A1 u15 grades की as wrong); प्रेज़ेंटेशन; whether the
  B1 u18 manager's `भेज सकेंगे` to Priya should be सकेंगी (audio, dictation and
  word_order left as authored).
- **Spelling to standardize**: महंगा/महँगा, फंसना/फँसना, समय-सारणी/सारिणी,
  and whether no-nukta forms should be the taught spelling.
- **Colloquial forms the course drills as errors**: `चाहिए है`, `पीना चाहिए`
  (for पीनी), `सोमवार शुरू` without को.
- **Naturalness of authored lines**: about 40 items. Examples: A1 u14's
  rewritten dialogue line, B1 u03's past counterfactual in a planning
  dialogue, C1 u01 `शांत कार्य-लय`, C1 u06 `जड़ साफ़ होगी`, B2 u07 `अगर तुम
  खरीदारी करो तो ... बनाएगा`.
- **Story points**: B1 u12 "we" (Priya/Arjun buying a house together?);
  A1 u05 Priya "from America" while her whole family lives in India; B1 u03
  reading says next week, the dialogue says tomorrow.
- C1 u06 teaches no traditional मुहावरे, which is questionable for an idiom
  unit.

Remaining:
- **A grading-side fix, so explicit variants stop being needed** (drafting tool B lane):
  fold nukta and chandrabindu/anusvara for `hi`, and drop mid-answer । in
  non-dictation free text. Without it every new Hindi item needs hand-listed
  variants.
- **Native-speaker pass** on all 117 files (the flags above).
- **Validator noise**: 7 en-hi A1 word_order items now carry a second valid
  order, which raises intended "scrambled permutation" warnings (en-hi 39 → 46
  warnings).
- §1.27 (comprehension `correct_response` = Hindi source) was not seen in
  this pass.
Verification: `scripts/verify.sh --content-only` passes (en-hi 0 errors / 46
warnings, a2 0/15, b1 0/21, b2 0/0, c1 0/0). The full backend suite was run
against local Postgres with the whole repo (`LINGO_REPO_ROOT` set): 33305
passed, 0 skipped. `test_content_answer_shapes.py` alone: 32845 passed.

### 2026-10-18 — answer-leakage fixes: en-it/ru/fr/de/hi/es/ro/pl (branch content/answer-leak-fixes-eu, PR #38)

Scope: hits from `scripts/_answer_leakage_check.py` for the eight courses above,
plus copy tasks from the same template that the lint misses (B1 lesson02
multi-sentence "Scrivi esattamente…" tasks where the answer is split up by
cue text). Other courses were handled in a separate run.

| course | lint hits before | after | items rewritten |
|---|---|---|---|
| en-it | 104 | 4 | 93 |
| en-ru | 51 | 12 | 33 |
| en-fr | 139 | 2 | 77 |
| en-de | 39 | 0 | 22 |
| en-hi | 40 | 0 | 40 |
| en-es | 21 | 0 | 16 |
| en-ro | 6 | 1 | 4 |
| en-pl | 5 | 1 | 1 |
| total | 405 | 20 | 286 |

Classes fixed:
- **Answer printed in the prompt (A2+)**:
  - "Write exactly: X" / "Answer with the exact sentence: X" writing,
    speaking and dialogue items: the instruction now gives the English
    meaning plus a structure cue (e.g. "with 'il faut que' + subjunctive",
    "using the taught 'fair objection' phrase").
  - Answer-bearing `target_blocks` were dropped (set to `[]`).
  - Fill-in-blank instructions that named the missing word now give its
    meaning or grammatical form instead.
- **Multiple choice where the prompt is the correct option** (any level):
  - fr/es/hi A1 vocab and question MCQs, fr A2 sentence MCQs: the
    answer-bearing `target_blocks` were dropped, since the English
    instruction already gives the meaning.
  - ru A1 u01 letter recognition showed the glyph it asked for. It now asks
    for the letter by its sound.
- **Either/or questions that named the answer** (fr B1 u25/u26, de B1 u42,
  hi B2 u02, fr A1 u06): reworded to "What does this sentence express?" and
  similar.
- **Inconsistent Italian imperative**: `dì` → `di'` in it A2 u28–30, matching
  the u31–34 fixes.
- **Extra accepted answers** where the new prompt allows them: it B1 u41,
  u42, u45, u48; it B2 u05.

What remains (20 lint hits, all deliberate):
- **A1 copy-task scaffolding, owner decision**:
  - en-it u15 `reply_le_mele_sono_buone_come` (the answer echoes the
    question), u22 `write_feeling_cause`, u24 `write_payment_note`;
  - en-ru u04 `complete_day` (the question itself contains сегодня), u06
    `complete_children_question` (hint `(есть)`), u17 `write_ask_job`, u20
    `write_weather_plan`, u22 `write_happy`;
  - en-pl u01 `fill_in_first_name` (the instruction names Anna).
- **Cognate recognition MCQs, owner decision**: fr B2 u03
  `recognize_excellent`, fr B2 u04 `recognize_croissants`, ro B1 u02
  `recognize_client`. The target word and its English meaning are the same
  string, so the item cannot be fixed by rewording. Replace the item or
  accept it as a free point. (ro A1 u16 `choose_doctor` was reworded to
  "the person who treats patients".)
- Not done: a full checklist re-review of every unit. Only the items above
  were touched; the units had already had two fresh-context review passes
  (PRs #31–#35).
- The lint still misses copy tasks where cue text splits up the answer.
  Widening it to match sentence by sentence is suggested.

Verification: `scripts/verify.sh --content-only` passes after every batch.

### 2026-10-18 — answer-leakage fixes: en-ar, nl-en, en-nl, fa-en, prs-en, de-en, en-prs (branch content/answer-leak-fixes-2, PR #37)
Scope: hits from `scripts/_answer_leakage_check.py` (prompt or instruction
showing the answer the learner has to produce) in seven courses. Other
courses were left to a separate run. Every hit was looked at by hand. No
fresh-context reviewer was run on the rewrites; the native fa/prs/nl audit
the owner plans should cover them.

Leak-check counts (before → after):

| course | before | after | what remains |
|---|---|---|---|
| en-ar | 99 | 3 | A1 u01/u02/u03 `speak_repeat`: repeating the shown text is the task |
| nl-en | 107 | 1 | A1 u21 cue "One way or round trip?": a choice question, not a leak |
| fa-en | 113 | 1 | same shared A1 u21 cue |
| prs-en | 100 | 1 | same shared A1 u21 cue |
| de-en | 14 | 0 | — |
| en-nl | 96 | 3 | A1 u06 `water` (cognate); A2 u78 heb/ben and niet/geen binary fill-ins |
| en-prs | 3 | 3 | A1 u01 farewell echo (به امید دیدار answered with itself, which is natural); B2 u03 grammar_check (fixing the sentence is the task) |
| total | 532 | 12 | all 12 are by design |

What was fixed:
- **Shared en realization (nl/fa/prs/de-en)**: 24 A1-B1 writing_prompts showed
  an English block "Write that <answer>". Every overlay already gives the task
  in the learner's language, so these blocks are now empty. B2 u01-08: 45
  "Write exactly: <answer>" / "Reply with Mia's exact ..." items. The block is
  now empty, or the other speaker's line for `reply_as_*`. Each nl/fa/prs
  instruction now gives the meaning or the situation, and variants were added
  where the freer prompt allows them.
- **de-en A1**: goodbye_meaning / choose_later were reversed (they showed the
  answer). be_question_order (also fa/prs) showed the question it asked for.
  7 word_order instructions quoted the English sentence.
- **en-ar C1 u01-08**: 47 write items printed the Arabic answer in both the
  overlay and the realization. They now give the English meaning of the taught
  sentence. A1 u01 letter MCs showed the answer letter.
- **en-nl**: 53 A1 "choose the meaning" MCs (u06, u29-45) showed the English answer
  as the prompt block; it now shows the Dutch sentence. 25 C1 word_order
  instructions listed the chunks in order, and C1/B2 translations named the
  Dutch answer.

Clear defects fixed on the way:
- en-ar C1 lesson06 model glosses dropped or merged sentences of the Arabic
  model (u01, u04, u05, u08), mirrored in the matching pairs.
- prs-en A2 u27 glossed "monthly fee" as معاش (salary); now فیس.
- fa-en B1 u17 said "so late" for "so long".
- fa-en/nl-en B1 u19 said "you are under budget" for "we".
- prs-en B1 u19 used the wrong tense.
- prs-en B2 instructions used English jargon ("interrupted action", "prior
  event", "refusal", "synthesis"); now in Dari.

New bug-class note (fits §1.17 "answer given away by the prompt"): **X→en
overlays inherit the shared en realization's English prompt block**. An
English instruction block there is a leak for every X→en course at once,
even when each overlay's localized instruction is clean. For X→en
writing_prompts, prefer an empty block (the overlay carries the task) or the
interlocutor's line.

Left for the owner:
- A1 copy tasks: none were flagged in these seven courses. (The de-en A1
  word_order quotes were rewritten, since nl/fa/prs-en already gave the
  meaning there.)
- en-nl A1 u34 "stuurt een bericht naar de app" was already flagged in the
  file's review notes as unidiomatic. It is not changed here because audio
  exists.
- The rewritten fa/prs/nl instructions should get the planned native audit.
  Wording follows each course's existing terms (e.g. prs چوکی, سروی, پالیسی,
  "گزارش operator"; fa تجهیزات, نظرسنجی).

Verification: `scripts/verify.sh --content-only` passes. Per-course
validate warning counts are identical to the base branch for all seven
courses.

### 2026-10-18 — en-ru + en-it second pass, A1 → C1 (fresh-context review; branch content/second-pass-it-ru, PR #39)
Scope: every en-ru and en-it unit, realization + overlay (68 units per
language, 272 files). Why: the earlier passes (PRs #31, #33, #38) were run by
a weaker reviewer. A spot-check of 4 units it had marked clean found 7
serious defects, so all earlier "reviewed" status was treated as
unverified. One fresh-context worker per batch of 3-4 units fixed what it
found, then `verify.sh --content-only` ran and the batch was committed.
Checklist: grammar notes, glosses, idiom/accents/case/ё, dialogue
coherence and canon, answer leakage at A2+, distractors, sequencing,
course-wide consistency of each fix. Accepted answers were only added,
never removed.

Fix counts (commit subjects carry the per-batch counts):
- en-ru/ru: A1 104 · A2 22 · B1 41 · B2 30 · C1 22 — total 219, plus one
  course-wide consistency commit ("Тем не менее," comma in 65 places,
  2 forward-referenced distractors).
- en-it/it: A1 115 · A2 24 · B1 49 · B2 30 · C1 16 — total 234.
- Yield: about 3.3 fixes per unit on units marked clean twice before. A1
  had the most (4-5 per unit). The first passes missed whole classes, not
  stray items.

Defect classes found (all passed a green compile; most were missed by
both earlier passes):
- **False grammar/usage notes** (§1 grammar-note class): it "può = formal
  can" (it is 3rd person), "vorrei (che) = formal request" (A2 u25/27, B1
  u46), spiego called a "you" form, noi "informal", subjunctive never
  named while fill exercises asked for it (B1 u35-38), "A me no" vs "Io
  no", bare "vale la pena" with a noun subject; ru conditional described
  as past/present, если бы = "if only", instrumental "required" after не
  будет, сесть for садиться, д "loop", day names "lowercase even at the
  start of a sentence", Будьте добры "only for institutions", разве что
  "negative conditional", доказана "short adjective".
- **Wrong-sense glosses**: уже "already / for", нам "they", вроде бы
  "kind of", però "still", "Ne vorrei tre, grazie" with grazie glossed
  "please", per decidere "in order to decide", Prima "First".
- **Collocation/grammar errors in target text**: ru "пересказ в порядке"
  (→ по порядку), "болит горло и температура", «Зёрна» нравится,
  dangling verbal adverb (Взвесив всё, Дима…), "Тем не менее," comma; it
  "il biglietto è già comprato, il volo è fisso", "Che ora arrivi?",
  "Quale giorno è di weekend?".
- **Answer leakage at A2+**: C1 ru prompts printing the full Russian
  answer (u02-06, 12 items); B1 ru u37-39/u46 instructions; it A2 Italian
  task cards on the final writing prompts of u25-u34 (10 items, the
  learner only had to change tu to io), B1 u36, C1 u08 "using proprio".
- **Sequencing**: words tested or used as distractors before they are
  taught (ru A1 u08 Двести, A2 u29 кран, A2 u30 "Спасибо за", B1 u45-49
  distractors from later units; it A1 u16-17, u23, B1 u39-40); audio turns
  with no teaching card (ru A1 u07-10, u14, u08 lesson03 had none).
- **Underdetermined production prompts**: "your own name", "two or three
  sentences", "four family members", item counts in the prompt that did
  not match the answer key ("due o tre" for four sentences, "tre" for four
  items).
- **Dialogue/canon**: incoherent turns (it A1 u19 "Hai il biglietto?" →
  "Sì, vorrei un biglietto"; it A2 u31; it B2 u06 reading); ru C1 u02
  "Наш коллега" between Дима and Настя; voice_hint gender not matching the
  speaker (ru B1 u50, u53); questions contradicting the audio.
- **Distractor is also correct**: it "se sapevo" (colloquial "if I had
  known"); ru "Да, конечно" as ironic; ru вас as a formal pronoun;
  indistinguishable matching pairs (it A1 u01 "formale", B2 u08
  afferma/sostiene).
- **Missing valid accepted answers**: by count the most common class
  (word order, pronoun drop, feminine forms, ё/е, formal/informal).
New bug class: no. The new finding is the miss rate: classes the earlier
passes logged as checked (notes, glosses, sequencing) were checked
shallowly.

Owner decisions / native-speaker flags (details in each file's
review.notes, "Second-pass review 2026-10-18"):
- **it character canon**: A1 u01/u02, B1 u39/u43 and C1 u03/u04 make Elena
  Sam's office colleague ("workplace peers" in register_policy). A1 u17,
  B2 u05 and the later units make her a teacher. Pick one.
- it "capisco il tuo punto" (anglicism; "punto di vista") is taught in B1
  u53 and B2 u06. If it changes, change it course-wide.
- ru "Тем не менее" now has no comma in B1 u53, B2 u01 and C1 u04. Other
  connectors ("Вместе с тем,", "В итоге,") still have one and need a native
  check.
- ru: Нужен + list of nouns (A2 u25/u27); рейс for a train (A2 u31);
  "как снег на голову" with пришла (C1 u06); Дима's "conditional
  concession" in B2 u07 is really conditional agreement (needs a
  dialogue rewrite; audio still pending_generation).
- it: nervoso vs agitato (A1 u22); visitare un ristorante (B1 u51);
  delizioso intensified (B2 u03); avere le mani in pasta (C1 u06).
- Word-order alternates: several workers left valid alternate orders
  unaccepted, because `validate` warns on any order that differs from
  tested_text. Suggest the validator stop warning when an accepted order is
  a known valid permutation, or let authors mark one as intentional.
- Unchanged from earlier: ё/е equivalence in strict dictations (backend);
  it A2 dictations using correct_option.

Remaining: nothing unreviewed in en-ru/ru or en-it/it. The ru/it A1
untaught-distractor pattern (A1 u02/04/06, one lesson ahead) was left
where the word is taught in the same unit.

Verification: `scripts/verify.sh --content-only` passes (all courses);
course-scoped validate + compile was run before every commit.

### 2026-10-19 — en-ar A1→C1 full pass, de-en A1+B1, en-fa/en-prs leftovers (fresh-context review; branch content/review-ar-leftovers, PR #40)
Scope: 97 units. en-ar every unit A1–C1 (69 units, realization + overlay).
B2 u01-08 and C1 u01-08 had never been reviewed. The rest had had one pass,
which was treated as unverified. de-en: all 17 overlays (A1 u01-14, B1
u01-03; none had been reviewed). Leftovers: en-fa A1 u20 + A2 u19, en-prs A2
u15-19 + B1 u02-05. en-it A1 u07-09 needed nothing: PR #39 had already
second-passed them. Method as in PR #39: one fresh-context worker per batch
of 3-5 units fixed what it found. Each batch was validated course-scoped and
committed separately; commit subjects carry the per-batch counts. Accepted
answers were only added, with one exception: two result-first word_order
answers in ar B1 u41 could no longer be built from the corrected فـ tiles.

Fix counts: en-ar 490 (A1 208 · A2 46 · B1 116 · B2 63 · C1 57) · de-en
189 (A1 164 · B1 25) · en-prs 46 (A2 23 · B1 23) · en-fa 8. Total 733,
about 7.6 per unit, more than double PR #39's 3.3. de-en (never reviewed)
had about 11 per unit. The ar units with one earlier pass still had 6-9 per
unit, so that earlier pass caught little.

Defect classes (all passed a green compile):
- **listen_select / MC distractors** (the dominant de-en class, about 40% of
  de-en fixes). Distractors were untaught at that point, were heard in the
  same audio (often the tested speaker's own line), were statements under a
  "which question" prompt, or were the only option without a "?". Some items
  had several valid options, and some instructions said "noch einmal" for a
  different audio. The validator's heard-in-audio check matches substrings,
  so it caught one attempted fix ("How are you?" inside "How are you feeling
  today?").
- **Character canon**: en-ar cast Yusuf (an engineer and Layla's colleague)
  as waiter, fruit seller, ticket clerk, shirt seller and cashier (A1 u07,
  u08, u16, u21, u24). These roles are now an unnamed النادل / البائع /
  الموظف. Yusuf's own sister Nour asked where his house is (A1 u19). In
  de-en, Daniel and Leila were treated as strangers after meeting in u02.
  English name spellings were split (Layla/Laila/Leila, Nour/Noor) and are
  now standardised to Layla and Nour.
- **False grammar notes**: ar لم said to take the subjunctive (it takes the
  jussive); أحضر called past; سيكون described as "+ present verb"; غير أن
  "stronger than" لكن; لو + past with no result taught as a "softened
  suggestion" (it is a wish); يمكنني as a concession marker; "Arabic has no
  compound past". prs: باید "never changes form"; subjunctive glossed as
  future; "always two clauses" contradicted by the unit's own dialogue. fa:
  ان→ون compared with the "is" contraction. de-en: thirteen = "base +
  -teen"; "one" required before hundred.
- **Target-language grammar/idiom errors**: ar result clauses after إذا
  lacking فـ before سـ (B1 u37, u41; now canonical فسنبقى); accusative after
  أنّ (كريم → كريما); لكان with no لو clause; لكن + bare adjective; calqued
  idioms (يسير على خيط رفيع → معلق بخيط رفيع); hamza-less الى/ان across the
  C1 template; collocation errors. prs: مسافران ... صبر کنین (2pl ending on a
  3pl subject). German in de-en: the non-word "Besitzten", Könnte for "can",
  "Zum Hier-Essen", aufgeregt for "excited", "Lass uns im Café treffen",
  lowercase after colons, a comma before "und".
- **Glosses**: C1 discourse-move label cards were glossed with their example
  sentence instead of the label's meaning (36 cards per unit, all 8 C1
  units). Card glosses carried words not on the card ("about", "but",
  "please"). example_gloss dropped the "Layla said:" frame present in the
  Arabic (systemic in ar A1). A stray quoted "Yes," artifact appeared across
  ar A2/A1. Wrong senses: أرى أن "I see that", لكل مقام مقال, تذاكر "study a
  lot".
- **Gender**: Arabic second-person and first-person forms were given in one
  gender only (تفضلي, امش, تفعل, مهندس, سعيد, متاحة). Both are now taught and
  accepted. voice_hint "female+male" was set on same-gender dialogues, and a
  female voice on Yusuf's lines (about 10 instances).
- **Audio vs teaching**: a listen item whose answer did not match its audio
  (ar B2 u05); tested audio lines with no teaching card; cards in reverse
  turn order; dialogue_response prompts that were the learner's own line (ar
  B1 u49, prs A2 u16).
- **Underdetermined prompts / missing accepted answers**: by count the most
  common class again (word order, verb-first, لدي/عندي, في-less times,
  pronoun drop, I'm/I am).
- **Internal jargon** in learner notes: "culminating location pattern", "The
  spine outcome requires…", "unit model", an internal file name.
- **Manifest gaps**: fa/prs A2 u19 and de-en A1 u14 were on disk but missing
  from content_manifest.txt, so verify.sh never validated them. de-en B1
  u01-03 were missing too, and failed validation because their pairs were
  oriented the old way (before the 2026-08-04 transpose). All are now in the
  manifest (new group de-en-b1).
- **prs dialect**: simple-past 2pl had been kept at Iranian -ید (گفتید,
  پرسیدید) on the claim that "no -ین counterpart exists in the corpus".
  a2_unit19 teaches رفتین, so the claim was false. It is now -ین
  course-wide (b1_unit05, b1_unit11, the backfill glosses), and a1_unit01's
  "چطور استید" is now استین. The backfill script's gloss table must follow
  any introduced_token rename. CI pytest caught this once.
New bug class: no new class. Two systemic template defects are new:
C1 label cards glossed by their example sentence, and ar service roles given
to main characters.

Owner decisions / native-speaker flags (details in each file's review.notes,
"Review 2026-10-19 … NATIVE FLAGS"):
- **prs**: confirm Afghan -ین for simple-past 2pl. prs B2 (b2_unit01/03/05/07/08)
  still has 2pl -ید (بیندازید، بنویسید، بگویید، بدهید، بیایید), possibly
  deliberate formal register. Many Dari-vs-Iranian lexical calls are listed
  per file (کی/چه وقت, ایستگاه/اډه, اطلاعیه/اعلان, کاربر, بازپرداخت,
  گارانتی/گرنتی, صبحانه vs ناشتا, شاید + indicative).
- **fa**: u19 Thursday/Friday weekend; پنجشنبه vs STT "پنج شنبه" spacing in
  speak_thursday_summary; u20 price unrealistic.
- **ar**: A2 u27 gives Yusuf the same address as Layla's new address (u25);
  A2 u34 الحجم غير صحيح وممزق قليلا makes "size" the subject of "torn" (an
  audio rewrite is needed); B1 u53 Yusuf's reply has an unrelated
  sentence; B2 u04 story incoherence; several MSA-purism calls (المواضيع,
  في نفس الوقت, سأل + إذا, ذاكرت).
- **de-en**: day-part boundaries (evening from 5 PM) vs German Abend; Handy vs
  Telefon.
- **Shared English realization (affects nl-en/fa-en/prs-en/de-en, not fixed
  here)**: matching exercises testing lesson02 words in lesson01 (A1 u06,
  u08, u09, u10, u12, u13); Daniel (librarian) asking the library's hours (u04,
  u05); u11 forecast contradicting the dialogue; B1 u03 write_if_rains "you"
  vs tested "we"; B1 writing target_blocks that print the whole English
  answer. The nl-en/fa-en/prs-en overlays very likely share the de-en
  distractor defects in A1 u03-u14 and should get the same pass.
- **Tooling (drafting tool B lane)**: grading does not forgive a detached و (وقهوة vs و
  قهوة); check_dari_register.py lacks a past-2pl -ید rule; `validate` warns
  on every valid alternative word order, so workers drop valid orders.

Verification: `scripts/verify.sh --content-only` passes (all courses) and
`pytest scripts/tests` passes (73). Course-scoped validate + compile was run
before every commit.

### 2026-10-19 — en-fr + en-es + en-de second pass, A1 → C1 (fresh-context review; branch content/second-pass-fr-es-de, PR #41)
Scope: every en-fr, en-es and en-de unit, realization + overlay: fr 59 units,
es 60, de 69, plus the orphan pilot `de/b2_unit54_argumentation` (not in the
manifest). That is 377 files in 50 batches of 3-4 units. The earlier
"reviewed" status was treated as unverified. This pass also covered the
files still marked `unreviewed`: en-es B2 u04-08 and C1 u01/u05-07, en-de B1
u35 → C1 u08, and u54. Their `status` fields were left unchanged, so the
owner can now flip them. Method is the same as the 2026-10-18 it/ru pass: one
fresh-context worker per batch fixed what it found, and the coordinator ran
course-scoped validate + compile for all 15 fr/es/de groups before every
commit. The full `scripts/verify.sh --content-only` ran at intervals. The
checklist and the "only add accepted answers" rule were unchanged (removals
listed below).

Fix counts (commit subjects carry the per-batch counts):
- en-fr/fr: A1 66 · A2 34 · B1 86 · B2 22 · C1 33. Total 241, 4.1 per unit.
- en-es/es: A1 86 · A2 69 · B1 108 · B2 57 · C1 58. Total 378, 6.3 per unit.
- en-de/de: A1 187 · A2 35 · B1 94 · B2 57 (incl. 10 in u54) · C1 38. Total
  411, 6.0 per unit.
- Overall: 1030 fixes, about 5.5 per unit. That is well above the it/ru
  second pass (3.3). en-de A1 (7.8 per unit) and the en-es B2/C1 files that
  were never reviewed had the most. en-fr B2 had the fewest (2.75 per unit;
  fr B2 u03 and u08 had 0 defects).

Defect classes (all passed a green compile; most were missed by the earlier
passes):
- **Reading questions that never showed their text** (new to this registry):
  reading_comprehension / multiple_choice items with `prompt.target_blocks`
  empty, or holding only the English question. The compiler renders only
  instruction + target_blocks, so the learner never saw the menu, sign, email
  or passage. Affected about 100 items: de A1 u02/07-09/12-16/21/24, B2
  u01-08 (all four per unit), C1 u01-02/06-08; es A1 u13-15, A2 u16-18 and
  u22-25, B1 u40, B2 u04-08, C1 u01/u05-08; fr B1 u38-43. **Validator
  candidate**: warn when a reading_comprehension item has no target-language
  block.
- **Answer leakage at A2+** (the largest class in fr): prompts printing the
  French answer ("Réponds avec cette phrase exacte : …", "Dis : …",
  "Écris : …") in every fr A2 u19-24 and B1 u25-43 speak / dialogue_response
  item. Also es B1 u36-44 and B2/C1 culminating writing prompts ("using
  '<answer>'"), de B1 u39 and C1 u01-02, and fr B2/C1 instructions quoting
  the French. Fixed by giving an in-character cue (or nothing) and an English
  instruction that names content and form.
- **Sequencing**: distractors and match pairs used before they were taught.
  This is the most common recognition-item defect in every course, often a
  lesson02 sentence used as a lesson01 distractor. Examples: de wir/tausend/
  Onkel/abends/damit/sollten; es paraguas/caro/necesitamos/opinas; fr
  se coucher/quiche/fermer/payée. Some match-pair infinitives were tested but
  never taught (de Kollegin, klingen, passen, bestellen, funktionieren,
  vorbeikommen). One question was never taught: de "Was nehmen Sie?".
- **en-de A1 structural** (new): the dialogue cards in u11-24 had German
  titles and German "glosses", so learners got no translation (~60 cards).
  matching_pairs clues were built from untaught German (Körperteil,
  Übelkeit, Etikett…); A1 was converted to English clues. "Im Dialog:"
  example sentences often were not in the dialogue, or their gloss
  translated a different sentence.
- **False grammar/usage notes**: fr douze–quinze "unrelated" to deux–cinq,
  enchanté "silent consonant", aimer mieux "used the same way" as préférer,
  pour/pour que "person acting vs goal", reported-tense rule, probablement =
  certainty, une expérience / embauche / manquer bans, pendant que +
  passé composé, plus-que-parfait ignoring être verbs. es once–catorce,
  el primero "only exception", recomendar + infinitive "only with one
  person", para "always" + infinitive, que "for things", si + indicative =
  "real, decided" condition, a Dutch verb-second rule copied from the source
  unit, Querido "neutral", backshift. de ich "always lowercase", war "past of
  ist", vom "colloquial", Sie/sie "identical in every form", hätte + participle
  + sollen, jedoch word order, Perfekt as a "foreground tense", einen Termin
  machen "a calque", capitalised Sie.
- **Wrong-sense glosses**: es proceso "progress", puede "could", ayuda "for
  help", Le "to him/her"; fr en "increasingly", je vous propose de "I suggest
  that you", ligne "online"; de deutlich "direct", Pfund.
- **Target-text errors**: es "treinta y uno años", "costar de + inf.", "dicha
  zona" after a plural, a mixed-mood propongo que; fr "Après la liste, je
  l'envoie"; de comma after "Mit freundlichen Grüßen" / "Liebe Grüße",
  "Ein Plan beim Wetter".
- **Dialogue coherence / canon**: lines in the wrong speaker's mouth (es A1
  u03/u06; fr A1 u03/u05); turns that do not answer the previous one (fr B1
  u40, de A1 u23-24, B1 u37, C1 u02-03, es B2 u02, A2 u20); Inès addressing
  Mathieu in the third person (fr B1 u28); a counterfactual contradicting how
  Inès met Mathieu (fr C1 u05); audio missing a claim its question relies on
  (fr C1 u07). All edited audio scripts are still `pending_generation`; no
  fr/es/de audio has been generated, so nothing needs re-recording.
- **Underdetermined prompts / distractors also correct**: "your own name",
  "three numbers between 70 and 100", "the positive reply", "agree"; es tu
  accepted while also an on-screen distractor; de "Ich bin ein Ingenieur" as a
  distractor; fr toi.
- **Missing valid accepted answers**: by count the most common class again
  (word order, especially de main-clause-first wenn/als; es pronoun use and
  -se subjunctive; feminine forms; article forms; Café; taught synonyms).
New bug class: yes. Reading items without their text and the en-de A1
German-gloss cards had not been logged before. The miss rate on classes
logged as checked (notes, sequencing, leakage) matches the it/ru finding.

Accepted answers removed (each because it was wrong for the prompt as shown):
es A1 u01 `tu` (also an on-screen distractor; the grader is accent-sensitive);
es A1 u08 "No está cerca" (the grader turns internal commas into spaces, so
it also accepted the wrong "No, está cerca"; instruction reworded); half-answers
missing a required part (es A1 u14-15); answers that no longer fit a
rewritten open prompt (fr A1 u03, es A1 u02-03, de A2 u26, de A1 u24 where
Felix answered his own question).

Validator warnings rose by design: en-de 6/0/9/13/7 → 6/3/12/14/14 and
en-es C1 0 → 1. Every new one is "order-answer tokens are a scrambled
permutation", caused by a valid alternate word order added on purpose (same
request as the it/ru section: let the validator skip known-valid
permutations, or let authors mark them).

Owner decisions / native-speaker flags (details in each file's review.notes,
"Second-pass review 2026-10-19"; full list in the PR #41 body):
- **Priority native calls**: fr B2 u01 "cela n'empêche pas que tu peux"
  (indicative; standard is *puisses*), flagged by three reviews; es C1 u06
  "Me costó un ojo de la cara" used for effort (the idiom is about price).
- **Canon**: es — where the story is set (Mateo/Elena London vs "aquí en
  España"), Elena's London trip "a Londres" (A2 u22), Elena's old
  neighbourhood (A2 u17). fr — Mathieu in Paris (A1/A2) vs Lyon (B2+), a
  workshop "dernière séance" (A1 u08). de — Anna "learning German" (B1 u44);
  Anna waitress vs café owner and Felix the engineer co-running it (A1 u24,
  B1 u48-53, B2 u54); Frau Vogel colleague vs manager (B2 u07); B2 u04 train
  timeline.
- **Course-wide decisions**: de Cafe vs Café (typed answers now accept
  both where touched); de "Im Dialog:" prefix read aloud as part of example
  sentences; de A2+ matching clues as untaught German definitions (A1 was
  switched to English); es Spanish instruction copies with untaught words in
  A1 speak prompts; fr 8-digit phone numbers (A1 u02).
- **Orphan `de/b2_unit54`**: reviewed and fixed, but it should not be wired
  in. It duplicates b2_unit01's outcome and conflicts with Felix's canon.
  Delete it or leave it out of the manifest.
- **Backend (not content)**: non-dictation grading ignores internal commas,
  so answers that differ only by a comma ("No está cerca" / "No, está
  cerca") are indistinguishable. Worth a corpus-wide check.

Verification: course-scoped validate + compile for all 15 fr/es/de groups
(0 errors) before every commit; full `scripts/verify.sh --content-only`
passed at eea26820, ccc03781 and 6d61655c, and again on the final head.

### 2026-10-19 — en-hi + en-pl + en-ro second pass, A1 → C1 (fresh-context review; branch content/second-pass-hi-pl-ro, PR #42)
Scope: every en-hi, en-pl and en-ro unit, realization + overlay (en-hi 60 units,
en-pl 61, en-ro 61; 364 files). Why: the same second pass on en-it/en-ru (PR #39)
found ~3.3 real defects per unit in units already marked reviewed, so all
earlier "reviewed" status here was treated as unverified. 48 batches of 3-4 units,
each given to a fresh-context worker that fixed what it found. Each batch was then
validated course-scoped (validate + compile, 0 errors) and committed. The
checklist was the 10-point one from the run prompt: grammar notes, glosses, target
text, dialogue/canon, A2+ leakage, distractors, sequencing, underdetermined
prompts, missing answers, and course-wide consistency. Accepted answers were added,
not removed; the exceptions are listed below.

Fix counts (per-batch counts are in the commit subjects):
- en-hi/hi: A1 51 · A2 33 · B1 126 · B2 32 · C1 17 — 259, plus consistency commits:
  - 18 A2/B1 instructions that printed the answer;
  - 24 C1 u01-04 forward-referenced distractors;
  - 71 speak prompts that printed the Hindi answer (21 of them gained variants or a pinned instruction).
- en-pl/pl: A1 56 · A2 20 · B1 158 · B2 33 · C1 19 — 286, plus consistency commits:
  - 11 B1 fix-the-mistake instructions that printed the corrected form;
  - 7 B1 "spine outcome" notes;
  - 19 C1 u01-04 distractors;
  - 10 A1/A2 internal-reference notes.
- en-ro/ro: A1 128 · A2 50 · B1 116 · B2 42 · C1 22 — 358, plus 4 B1 Romanian
  prompts that contradicted their pinned English instruction, and 1 restored answer.
- Yield: about 5 fixes per unit (903 over 182 units), higher than it/ru's 3.3. B1
  was densest in en-pl (8.3 per unit) and A1 in en-ro (6.4 per unit).

Defect classes found (all passed a green compile):
- **Grammatical sentences drilled as errors (largest new class in en-pl).**
  - Nearly every pl B1 grammar_check (about 40 items across u01-19) presented a
    grammatical, merely stressed word order as "the error". Their feedback taught
    invented rules ("X opens this sentence", "the verb comes right after the
    subject"). All were rebuilt around a real error the unit teaches.
  - Same class, smaller numbers: pl A1/A2 ("Marek dom ma.", "Konto mam.", a
    topic-first sentence, "Nie trzeba palić", "będziemy padać", "w czas"); hi
    ("बैंक सीधे जाओ", "टिकट … की है", "Mogę powiedzieć, czy…"-type items).
  - A validator cannot catch this; it is a review-only class.
- **Answer leakage at A2+:**
  - "Correct the sentence — needs 'X', not 'Y'" instructions (hi ~45, pl ~25);
  - hi writing prompts that printed the romanized answer;
  - 71 hi A2/B1 speak items showing "बोलो: <answer>" under an English
    "Say: …" (the PR #38 lint missed the prefix);
  - a pl dialogue_response that showed its own answer; a ro role prompt printing
    the line it asked about.
- **False grammar/usage notes:**
  - ro: neuter nouns called masculine (tren, bilet, cap, birou, număr…); "un is
    masculine-only"; doi with neuter nouns; the conditional as "aș + past
    participle"; "a spus că era keeps her tense" (Romanian has no obligatory
    backshift); completați called an imperative; "only the 3rd person changes in
    the subjunctive" (a fi); "conditionalul".
  - pl: "-szy is the general comparative"; boleć "only two forms"; było "no
    person"; padać "never with będziemy"; spróbujesz called present; chciałbym "to
    a man"; gdyby mixing if- and result-clause forms; których called genitive.
  - hi: ज़्यादा = "even more"; था/थी "agree exactly like है"; ने "on the verb";
    बल्कि "always" after negation; मुझे+infinitive+है "always"; the apna example
    using emphatic मेरी अपनी; आप agreement "though the manager is one person".
- **False grading promise (ro):** every A1/A2 overlay's `answer_policy` said
  diacritic-less and cedilla ş/ţ answers were accepted. The grader does neither,
  so the text was rewritten. No cedilla occurs in learner-facing ro text; the 112
  cedilla characters are all in provenance notes.
- **Target-text errors:**
  - ro: "Cine ajută Ana" → "Cine o ajută pe Ana"; "despre echipa" → "despre
    echipă"; "coletul lui Ana" → "coletul Anei"; clock-hour "doisprezece" →
    "douăsprezece" (old form kept as accepted); "Cartofi costă"; "totuși cumpăr".
  - pl: "Mógł zaspać, ale to musiał przegapić pociąg".
  - hi: "मुझे भी!" answering a मैं-sentence; the non-word "कार्य-लय"; the non-terms
    "दातिव-कर्ता"/"दात-रूप".
- **Dialogue coherence:**
  - hi B2 u02: "didn't come at all" answered with "I was late".
  - hi B1 u10: a question about this weekend answered with next week's plans.
  - ro B2 u08: the summariser speaking as "we".
  - ro B2 u07: one speaker both refusing and accepting a task.
  - hi B2 u07/u08: audio turns with no teaching cards (8 cards added).
- **Sequencing:**
  - About 30 untaught distractors in ro A2 alone.
  - The C1 template (all three languages) put later-lesson phrases into lesson
    1-3 recognize distractors (about 80 items fixed).
  - pl Polish task text on A1 prompts; ro crede tested before it was taught.
- **Underdetermined prompts:** "Respond as Diana." / "write about your home /
  job / plans / colleague" graded against one sentence; fill-ins that fit several
  taught words.
- **Wrong-sense glosses:** पसंद "favorite", पसंद करता "prefers", कैसी "what kind",
  "(that) I can" for pot/poți, atunci "by then", puțin "less", "Trebuie = we
  must", nevoie "needs".
- **False "first taught in unit N" / "genuinely new" notes:** dozens in hi B1
  and ro B1. hi B1 cited A1/A2 or later-B1 unit numbers.
- **Internal jargon in learner notes:** "spine outcome", "lesson02's",
  "unit07's", an authoring note shown as feedback (pl C1 u03), Dutch
  comparisons in an English-speaker course (pl B2 u05).
- **Missing valid answers** (by count the largest class): word order, speaker
  gender, kiedy/gdy, să-forms, pronoun drop, nukta/anusvara spellings.
- **Canon fixes made:**
  - pl Marek's surname Kowalski → Wójcik (B2 u05).
  - hi Priya moved from the office to school (B1 u13), plus several "colleague"
    notes.
  - ro Ana not going to the mountains (B1 u13).
  - pl Ewa's flat vs "dom" (B1 u04).
  - Voice hints matched to the speaker (pl C1 u05, ro C1 u08).

New bug class: **compiler fact.** `canonical_response()` returns `correct_response`
whenever it is present and silently ignores `accepted_answers` on the same exercise.
Variants added next to a `correct_response` never reach the grader. Workers moved
the value into `accepted_answers` wherever they added variants. Remaining both-key
cases: en-hi B2 dictations (harmless, strict anyway) and 8 en-ar exercises (out of
scope, not checked). **Validator suggestion (drafting tool B lane):** error on an exercise
that has both keys.

Removed accepted answers (exceptions to add-only, all misspellings or now
unbuildable):
- hi B2 u08: 29 variants that dropped the ड़/ढ़ dot (misspellings graded correct).
- hi B2 u03: 2 "थोडा" variants.
- hi B2 u06: 1 no-nukta variant in a strict dictation (the compiler ignored it).
- ro B1 u04: the word_order answer "…despre echipa" (ungrammatical; the corrected
  tile can't build it; still accepted on the speak item).
- ro B2 u08: synthesis answers moved to third person with the corrected prompt.
- One reviewer-removed diacritic-less ro A2 u21 answer was restored.

Owner decisions (details in each file's review.notes, "Second-pass review 2026-10-19"):
- **Character canon (biggest open item):**
  - **hi:** Priya is a school teacher (A1 u17), but the B2 storyline (u02-u05)
    and B1 u18 make her Arjun's office colleague with a manager. Options: recast
    the addressee as a प्रधानाचार्य, or move her lines to Arjun.
  - **ro:** Ana is a school teacher (A1 u17, A2 u26) but works in Mihai's office
    in B1 u02/05/06/14/19. Mihai is an engineer but plays a shop clerk and market
    seller (A1 u07, u20). A1 u12's dialogue contradicts u11.
  - **pl:** Marek is from Canada but shows a dowód osobisty (A2 u23). He has a
    house (A1 u18) but lives in a block of flats (B1 u12). Ewa is a teacher but
    argues office vs remote work (B1 u02).
- **Colloquial forms drilled as errors** (prescriptively right, common in
  speech): hi "चाहिए है", "पीना चाहिए", "किताबें पसंद है", "सोमवार शुरू"; pl "Pan
  czy mógłby…"; several pl marked word orders still graded wrong in word_order
  items.
- **Audio-bound wording left as authored:**
  - pl B2 u08 "Są sprzeczni co do ceny" (said of people);
  - ro B1 u19 "Și eu, a cărei carte preferată…";
  - ro B1 u04 "Nu sunt de acord complet";
  - hi B1 u18 manager "भेज सकेंगे" to Priya;
  - pl C1 lesson 2/3 listening plays the whole-unit audio, so later-lesson
    sentences are heard first (needs per-lesson audio).
- **Spelling standardisation:**
  - hi: महंगा/महँगा, खराब/ख़राब, तेज/तेज़, फंसना/फँसना, आमतौर पर/आम तौर पर;
  - pl: Ewa/Ewo vocative across the course;
  - ro: "Stimate domn" vs "domnule".
- About 120 naturalness flags; see each file's NATIVE FLAGS.

Remaining:
- Native-speaker pass on all three lanes.
- Grading-side: hi nukta/chandrabindu folding (from the 2026-10-17 entry, still
  open); ro has no cedilla→comma-below fold, which only matters for learners on
  legacy keyboards.
- The validator still warns on every intended alternative word order (en-hi
  A1 46, B1 60; en-pl A1 94).

Verification: `scripts/verify.sh --content-only` passes (all courses). A
course-scoped validate + compile ran before every commit.

### 2026-10-19 — prs-en A1/A2 review
Scope: every prs-en overlay at A1/A2 without `review.status: reviewed` (76
units: A1 u01-24, u30-58, u62-68; A2 u25-40). All the shared en A1/A2
realizations were already marked reviewed, so only overlays were in scope.
Method: as in PRs #39/#40. Eight fresh-context workers took 9-10 units each
in separate worktrees, then merged into content/review-prs-en-a (PR #45).
Each batch was validated and compiled course-scoped before it was committed.
Accepted answers were only added. No shared `realizations/en` file was
edited, by coordination rule (fa-en, nl-en and prs-en reviews ran in
parallel). Every unit is now `reviewed`, next reviewer `native_speaker_pass`.

Fix count: about 645. A1 about 550 (5-14 per unit), A2 about 96 (2-8 per
unit). On top of that, two course-wide consistency commits: Daniel spelled
دنیل everywhere in A1/A2 (152 spots in 15 files, including reviewed u60/61),
and two `check_dari_register.py` findings.

Defect classes:
- **Missing accepted answers** (most common by count, nearly every unit):
  contractions, "a/one kilo", Can/Could, polite variants, and Dari او being
  genderless ("What's she/he like?").
- **Underdetermined reply/speak prompts**: reply_as_* and speak_response
  instructions did not say what to answer. A2 u25-30 now give a labelled
  transcript with the move for each turn, and an unguessable "next Monday"
  is now in the prompt.
- **Distractors**: untaught at that point, heard in the same audio
  (listen_select total bill or price), or also correct. This is the same
  class as de-en in PR #40.
- **Non-Afghan or wrong Dari**: Iranian می‌خواهد/بدهد/چیست/توی/ماشین/لباس,
  formal written endings inside colloquial glosses, informal تو/-ت in a
  polite course, and "کدام مشکل نیست" for "No problem". There were also
  garbled words (آواز‌دار, توضیف ×10, بطری for باتری), ZWNJ and spacing errors,
  and Arabic ؟ after Latin text. No Arabic ي/ك was found in any learner text.
- **Wrong-sense glosses**: sink = نل (tap) ×12 (A2 u29); load = نوبت;
  coffee = چای; house number = street number; "behind" given as "across
  from"; "ریزش" for a cold; هراسان for nervous; ملاقات for meeting.
- **False notes**: "goes" called an auxiliary (u30); "loves to play" called
  love + -ing (u32); a false past/"to" rule (u05); weekday clues wrong for an
  Afghan Saturday-start week (u04); the claim that Dari lacks compound verbs
  (u43, u45).
- **Dialogue glosses as narration**: u58 glossed all 9 dialogue lines as
  third-person narration instead of translating them. In u62 the
  reading gloss reversed who asked whom.
- **Character canon**: Daniel was spelled three ways (دنیل/دانیل/دانیال).
  It is now دنیل in all of A1/A2. B1/B2 still use دانیال (other agent's
  scope).

Not fixed: shared en realization ("shared-en realization fixes", for the
agent that applies them; details in .local/logs/session9-prs-en-a.md):
- lesson01 matching tests later-lesson words: A1 u06, u08 (fresh), u09,
  u10, u12, u13, u15 (tax, pay), u16, u18, u19 (think/strong/calmer), u20
  (nicer), u21 (one way, leaves from), A2 u26 (What about you?), u30
  (resume, deadline), u32, u33.
- Canon: Daniel the librarian asks the library's hours (u04, u05), is a café
  server (u07) and an engineer (u23). The u02 "woman ... engineer" and the
  u23 "Leila is a teacher" contradict Leila the student.
- English: u65 dialogue_line4, where the clerk says "Can I exchange it for a
  larger size?" (should be an offer); u63 "Yes. Put the bag on the shelf?";
  u41 "This soup needs you to add some salt"; u64 "Your photo is nice" has no
  set-up; u11 forecast says sunny while the dialogue says rain; u08 l03
  label is missing Water/Tomatoes/total; u12 match_label_fields mixes kinds.
- Leak-check: A1 u08 write_kilo, u09 write_in_front_of and u11
  write_weather now hit, because new valid accepted answers match the
  realization's English prompt block ("Write how you ask for one kilo of
  tomatoes."). These are A1, so owner decision applies. Under the
  PR #37 rule these blocks should be emptied in the shared realization.

Native flags (about 55, listed per file in review.notes as "NATIVE FLAGS"):
- دادن forms are mixed course-wide (می‌ته 146 / می‌ده 63; بتین 66 / بدین 61;
  می‌تم / می‌دم). وقت and وخت are also mixed (395 / 177). Pick one register.
- تشناب for "bathroom" (u24, u29, u38): it may mean only the toilet.
- Lexical calls: پتلون/تنبان, بکس (wallet/backpack/takeaway), سلمانی vs
  آرایشگر, اطفائیه, پایپ‌کار, فرمایش vs سفارش, بادنجان رومی, بوجی, درجن,
  بی‌بی/بابه, مقبول (lovely), سلاته/سلاد, وظیفه (job), دلخواه (favorite).
- Idioms: quarter-to/ten-to times (u05), به دیدن رفتن for visit (u67), خوش
  for happy and شوق‌مند for excited (u13), "خیلی خوش می‌شم" for I'd love to
  (u17), زیادتر تیز vs تیزتر (u33).
New bug class: no. A process note: workers disagreed on the Daniel spelling
and on دادن/وقت forms. A course-wide register glossary for prs (one
spelling per name, one form per verb) would stop this. The 2pl -ین check
was clean: no simple-past -ید in prs-en A1/A2.

Verification: `scripts/verify.sh --content-only` passes. Course-scoped
validate + compile (prs-en, and fa-en/nl-en/de-en on merges) was run before
every commit.

### 2026-10-19 — fa-en review: the 53 unreviewed overlays, A1 → B1 (fresh-context review; branch content/review-fa-en, PR #43)
Scope: every fa-en overlay without `review.status: reviewed`: A1 u01-02,
u22-24, u30-58; A2 u25-29, u35-40; B1 u12-19 (53 overlays). The shared en
realizations for these units were already marked reviewed; they were read
with each overlay. Ten workers (drafting tool A) took 4-6 units each in separate
worktrees, and the coordinator merged them. Checklist as in PRs #39/#40:
grammar notes, glosses, target text, natural Iranian Persian (ZWNJ, no
Arabic ي/ك), leakage at A2+, untaught and also-correct distractors,
missing accepted answers, underdetermined prompts, canon, sequencing.
A1 "Write exactly: X" copy tasks were left as they are (owner decision).
Accepted answers were only added, never removed.

Fix counts: 574 in total, about 11 per unit. A1 u01-58 (34 units) 386 ·
A2 (11 units) 110 · B1 (8 units) 78.

Defect classes found:
- **Untaught distractors** (about 140, the largest class, mostly A1):
  options built from words no unit had taught yet ("both/neither of them",
  gray, "no hair", key card, token, "teach students", "drive a taxi",
  savings account, passport). Replaced with taught words.
- **Missing accepted answers** (about 120): contractions (I'm/I'd/That's),
  word-order and punctuation variants, he/she for the gender-neutral
  Persian اون, short answers to "which/what" questions, coworker/colleague.
- **Wrong-sense glosses** (about 75): office as اتاق کار (home study) in a
  home-vs-office debate (B1 u12/u13); refund as بازپرداخت (loan
  repayment); nervous as عصبی (angry); "I was wondering if" as داشتم فکر
  می‌کردم; confident as مطمئن, so the B1 u18 reading said "he is sure but
  not completely sure"; "fair regret" as پشیمانی منصفانه; whose/where as
  «که ... اونه / که ... اونجاست»; delivery ارسال → تحویل; showtime, evening.
- **False grammar notes** (about 70): "the question starts with do/does",
  "take/drive/ride are auxiliaries", "take is never used with a car",
  seasons always take "the", "on" always required before a weekday,
  "instead of" only before a noun, Persian has no present-perfect
  equivalent (it has ماضی نقلی), Persian has no make + adjective pattern,
  past formed by changing the whole root, wish/if + participle with no
  "had" (B1 u17), "always in this order" where English says "usually".
- **Persian style, ZWNJ** (about 90): formal را/کدام/است mixed into the
  colloquial register; calques (دارم می‌نویسم که...، جلسه رو از دست دادم،
  این رو دوست دارم); میره/میرن → می‌ره/می‌رن (35+ places), بلیط → بلیت,
  حیوان → حیوون, آشپزخانه → آشپزخونه, آواز‌دار for "aloud".
- **Underdetermined prompts** (about 40): almost every B1 and A2
  `reply_as_*` / `speak_*` item quoted only the other speaker's line, so
  any sensible reply was "wrong". Each now gives a short Persian cue for
  what to say. B1 u15 "refund or replacement?" accepted only one.
- **Distractor also correct** (about 8): u45 "a firefighter", u49
  "Daniel", u39 "start of the contract", B1 u17 "talked to his manager in
  week one".
- **Answer leakage at A2+** (17 shared-en prompt blocks): English blocks
  of the "Write a polite request ..., starting with 'X'" or "Write that you
  ..." kind printed the whole answer (A2 u25, u26, u28, u29; B1 u14-18).
  They are now empty. The nl-en and prs-en overlays already carry the task
  in their own instruction; de-en has no overlays for these units.

New bug class: no. Two patterns stand out. Untaught distractors are this
course's most common A1 defect. In X→en dialogue items, a quoted
interlocutor line with no cue is underdetermined.

Shared en realization edits (made before the coordinator's
no-shared-edit rule, kept): the 17 emptied prompt blocks above, plus the
A1 u50/u51/u52 lesson03.exercise04 speak_response keys, which held the
lesson04 writing key. nl-en/prs-en/de-en validate with unchanged warning
counts.

Shared-en defects proposed, not edited (details in .local/logs/session9-fa-en.md):
- Canon: Leila is an engineer in A1 u02 lesson02, a student in lesson03 and
  a teacher in the u23 example. In u58 the reading says Mia asked about the
  guide, but in the dialogue it is Daniel. In u51 "their trip" has no
  antecedent, and the reading has Leila paying where the dialogue has Daniel.
  In u30 Leila "rarely" plays video games, but the reading says "they both
  like video games".
- Target text: u41 "This soup needs you to add some salt."; u50 "borrowed at
  the library"; u58 "They saw ... That's twelve dollars." (tense); u39
  "waters my plants" against "her" in the question.
- Sequencing: u38 asks for "I have to" (not taught at A1); u32 "gray";
  u37 "nobody"/"cannot"; "hungry" never introduced.
- Answer keys: u49 lesson03.exercise04 and lesson04.exercise04 keys do not
  match their prompts; the u49 word_bank lacks "?".
- Leakage left in place: B1 u16 lesson02.exercise04 ("Give Daniel advice to
  talk to his manager ..."), because the prs-en instruction relies on it.
- A2 u28 "something a doctor gives you" also fits the "prescription"
  distractor.

Native-speaker flags: 52, listed in .local/logs/session9-fa-en.md. Main
ones: دفتر vs محل کار for office; می‌خواستم ببینم for "I was wondering
if"; خوش‌بین for confident; حساب جاری for checking account; یوگا کار
کردن vs یوگا کردن; کلاس رفتن/برداشتن for "take a class"; evening as شب;
showtime as سانس.

Validator note (again): a valid alternate word order (A2 u35 "Take one
tablet with food twice a day") is still not accepted, because adding it
raises a `validate` warning.

Verification: course-scoped validate + compile was run before every
commit. Warning counts: fa-en 18, fa-en-b1 2 and fa-en-b2 5 are
unchanged; fa-en-a2 fell from 26 to 5, because the missing example_gloss
entries were added in A2 u25-29. nl/prs/de-en counts are unchanged.
`scripts/verify.sh --content-only` passes.

### 2026-10-19 — prs-en B1/B2 review (fresh-context review; branch content/review-prs-en-b, PR #44)
Scope: all prs-en (Dari → English) overlays at B1 (u01-19) and B2 (u01-08),
27 units. None had `review.status: reviewed`: every B1/B2 overlay carried
the "SUPERSEDED 2026-07-22 by the Dari register repair" note, so the
earlier pass was treated as void. The shared English realizations were
read for alignment but not edited (they are shared with fa-en and nl-en;
see "Shared English realization" below). Checklist as in PRs #39/#40. One
reviewer, unit by unit; course-scoped validate + compile before every
commit. Accepted answers were only added, never removed.

Fix counts (commit subjects carry per-batch counts): B1 324 (about 17 per
unit) · B2 191 (about 24 per unit, much of it register normalisation) ·
total about 515. A1/A2, fa-en, en-fa and en-prs were out of scope.

Defect classes (all passed a green compile):
- **Tense collapsed in Dari glosses, erasing the unit's own contrast**
  (new pattern for this lane). B1 u03, u11 and u17 teach present unreal
  vs past counterfactual, but both were glossed with the same Dari
  (اگه … می‌داشتم، … می‌کدم). Past counterfactuals and wish + past perfect
  now use the Dari past perfect (خبر شده بودم … کده بودم), about 30
  places. The opposite error in B1 u09: every reported-speech gloss was
  back-shifted (میا گفت که وقت داشت = "she had time [then]"). Dari does not
  backshift. 26 glosses fixed, and the grammar note now says so.
- **Wrong-sense glosses**: in order to = به‌خاطر این‌که ("because"); unless =
  اگه نه ("otherwise"); already = حالی ("now"); also = همرایش ("with him");
  manage to glossed exactly like be able to; Perfect = کامل استه ("it is
  complete"); 'That sounds nice' = خوب شد; 'I'm writing to complain' =
  می‌خواهم شکایت کنم; respect = "accept the opinion"; if I were = "if I
  had"; expects = امید داره; 'let you know' garbled.
- **Calques and non-Dari forms**: وقت نجات دادن (save time), آواز دادن
  (seem/sound), صنف/کورس گرفتن (take a class), کمتر از بودجه استیم (under
  budget), چانس گرفتن, بی‌از این‌که, نام گرفتن for نام بردن, همینه used as
  "this", sentence-initial مگر این‌که, where-clauses with no resumptive
  در آن, ungrammatical با لیلا می‌بینم, X را دلتنگ می‌شین.
- **Iranian Persian / register** (the prs-en lane is colloquial Dari):
  بروزرسانی (→ اپدیت, 13x), مبل (→ فرنیچر), ناهار (→ نان چاشت), معلم (→
  استاد), دیر کدی (→ ناوقت, the corpus norm), اسپنیایی (→ هسپانوی),
  Tehrani بخوام, کرد/کرده/کردن in a کد/کدن file, اگر/چیست/شود/دیگر
  forms, formal 3pl endings (استند، می‌کنند، بودند …, about 90 in B2),
  2sg بته in learner-facing instructions (B1 u01-u11 speak items), mixed
  گزارش/ریپورت and توانست/تانست within one unit, ZWNJ وظیفهٔ‌تان, typos
  (بشگاه x6, می‌خانه).
- **Underdetermined prompts** (by count the largest class). Almost every
  B1 reply/speak item showed only the other speaker's line, or a bare
  question ("What will you do if…?"), and keyed one exact dialogue turn.
  All now carry a Dari content cue. Writing prompts asking for "you (pl)"
  while keying "we" (B1 u03 write_if_rains, the PR #40 flag; u07 ×2), or
  keying I/he with genderless Dari او. B2 speak items (u01, u04-u08)
  accepted only an exact multi-sentence paragraph while the prompt gave
  only role names. B2 order instructions were English jargon only ("make
  the prior event sentence"); they now carry the Dari sentence.
- **Answer given away by option shape**: listen/MC items whose correct
  option was the only question, the only first-person sentence, or the
  only full sentence among noun phrases, or whose distractors were the
  other speaker's questions (B1 u15-u19, B2 u02/u08). Rewritten to the
  same shape.
- **Distractors that are also correct**: B1 u04 (two things Leila also
  disagrees with), u08 (two actions that also happen after checking the
  mail). Untaught or idiomatic distractors: 'ran out of gas', 'family
  emergency'. Ungrammatical distractor: 'help me finish the deadline'.
- **English left untranslated inside Dari glosses**: looking back, in
  hindsight, procrastinate (B1 u17); scope, deadline, appendix, operator,
  demand, account (B2 u07/u08 dialogue and reading glosses).
- **Missing accepted answers**: Yes-prefixed replies, result-first clause
  orders, contractions, that-less reported speech, he/she for او, I am vs
  I'm.
New bug class: no new class. The new pattern is that Dari glosses
collapse or shift tense distinctions that the English unit teaches.
Nothing in the toolchain checks gloss tense against the English.
Character canon: Daniel is now spelled دنیل in all B1/B2 overlays (290
occurrences of دانیال), matching the prs-en A1/A2 pass (PR #45).

Native-speaker flags (`required_next_reviewer: native_speaker_pass` on
those files; details in each file's review.notes):
- وعده for "appointment" (vs نوبت / وقت ملاقات), used course-wide.
- ناوقت vs دیر for "late" (changed to ناوقت, the corpus norm).
- صنف شام vs صنف شبانه / کورس شبانه for "evening class".
- هسپانوی vs اسپانیایی for "Spanish".
- مدیر vs آمر for "manager"; ممنون می‌شم اگه as "I would appreciate it if".
- تعویض vs تبدیل / عوض کدن for "replacement"; پول برگشت (بازپرداخت) for
  "refund" (also flagged in PR #40).

Shared English realization (affects fa-en/nl-en/prs-en; not edited here,
listed for the shared-en pass):
- B1 "Write that …" writing prompts print the English answer in
  target_blocks (u09 write_short_summary flagged by
  `_answer_leakage_check.py`; same pattern in u01, u03, u11).
- B1 u03 write_if_rains still says "you" while tested_text is "we".
- B1 u06 "before he arrived" is ambiguous (stranger or mechanic); B1 u13
  "Daniel, who joined the team in March" conflicts with his A1 engineer
  backstory; B1 u08 Leila asks Daniel to call when he gets home, then
  both prepare dinner at the same home.
- B2 u01 mini-argument says "That is a fair concern" without stating the
  concern; B2 u03 Leila answers "Exactly." to a statement.

Verification: `scripts/verify.sh --content-only` passes (all courses).
Course-scoped validate + compile ran before every commit. Note:
`check_dari_register.py` reports 8 2pl -ید findings, all in
realizations/prs B2 (the en-prs lane, out of scope here).

### 2026-10-19 — en-fa/en-prs practice packs
Scope: the 34 practice packs still marked `unreviewed`. That is 15 en-fa
packs (A1 u04, u30, u37-43, u49, u50, u53; A2 u11; B1 u07, u09) and 19 en-prs
packs (A1 u21, u23, u30-33, u35, u38, u41, u42, u58; A2 u10-15, u17, u18).
Branch content/review-practice-en-fa-prs, PR #47. The packs are
template-generated, so every template was reviewed against its real slot
pools. A dump script listed each slot's unit-scoped candidates (token and
gloss), its course-scope extras for word_order/render_frame frames, gloss
collisions, and every rendered frame/answer. One fresh-context worker per
batch of 2-9 packs fixed what it found and committed. Only pack files were
touched; gloss and realization problems are flagged, not fixed. All 34 packs
are now `reviewed` with `required_next_reviewer: native_speaker_review`, and
each pack's review.notes has a "Review 2026-10-19 … NATIVE FLAGS" paragraph.

Fix counts: en-fa 59 (A1 33 · A2 4 · B1 22) and en-prs 70 (A1 31 · A2 39).
Total 129, about 3.8 per pack. a1_unit49 (en-fa) and
a1_unit31 (en-prs) needed nothing. Commit subjects carry per-batch counts.

Defect classes (all passed a green practice-validate):
- **Answer leakage through backfill glosses.** Glosses that embed the target
  token ("loan (in امانت گرفتن…)", "(ezafe form of خونه)", "(in باغ وحش: zoo)",
  "my sleep (in 'اتاق خوابم')") put the answer inside translation prompts
  and MC options. This was systemic at fa B1 u07/u09 and A2 u11, and present
  in fa A1 u42/u43/u50 and prs A1 u35/u41/u58 and A2 u13. The fix is to
  re-pool onto lesson tags or tag unions that leave those lexemes out.
- **Slot pools with no semantic tag, or with `reviewed_phrase`.** These
  pools were safe at checkpoint scope but in Endless Practice pulled every
  word or sentence in the level, so the feedback ("introduced in this unit")
  became false. Found in fa A1 u39-41 and u53 and fa B1. 17 such templates
  in prs A2 u10-13. They are now `en_{fa,prs}_<unit>_lessonNN_words` tags or
  unions of them.
- **word_order / render_frame pools that render wrong Persian/Dari**:
  - من یک مادر داری, چند تا مامانم دارم (fa u04)
  - موز صورتی, and "summer is cold and snowy" contradicting the reading
    (fa u37/u38)
  - این آتش هست (fa u39)
  - لطفاً یک سفارش می‌خوام (fa u50)
  - bound forms such as خونه‌ی / ملیم as list items (fa A2 u11)
  - این خارج است, این مدت است, این تعویض است, این هفته است (prs A2)
  - the fragment نقد بپردازم (prs u23)
  - a wrong character, رضا for نیما (fa B1 u07)
- **Underdetermined typed answers.** A pool holds two tokens with one gloss
  (برادرم/داداشم "my brother"), or a gloss also covers a word taught
  elsewhere: "but" اما/ولی, "family" فامیل/خانواده, "ready" آماده/تیار, "if"
  اگر/اگه. Construct forms (هفتهٔ, برنامهٔ) and clitic forms are not typeable
  from their gloss. A fill_in_blank with two correct fills (نامه/پارسل) now
  has `interchangeable`.
- **Wrong-sense glosses in pools**: می‌دید "you give" (here "would see"),
  پس "so / then" (u18 means "back"), روی in a colour pool. Lesson04 dialogue
  lines glossed as third-person narration with Dari names in the English
  are now kept out of MC/matching/translation pools (prs A2 u10-18, fa A2
  u11).
- **matching_pairs with a pool equal to the slot count** (every exercise
  the same six cards: fa B1 u09, prs A1 u21/u23), and pools under the
  6-pair floor (prs u30/u32/u33). These were widened with the unit's own
  tags.
- **Feedback text**: it named one word of a multi-word pool, called
  mother/father "extended family", leaked internal tag names, or gave a
  wrong grammar label (لازمه/اورژانسه called imperatives; the double copula
  "اورژانسه هست").
New bug class: no. Systemic finding: practice packs inherit backfill gloss
defects directly, and no validator looks at gloss text.

Native-speaker flags (40; details in each pack's review.notes):
- **Backfill gloss data (backfill_lexemes*.py; owner: drafting tool B lane)**:
  - Strip embedded target tokens from glosses (fa A1/A2/B1, prs A1/A2).
  - Re-gloss lesson04 dialogue phrases in the speaker's own person.
  - Fix the senses of می‌دید, پس (u18), شرکت (u09 = "took part"),
    می‌خونم ("I study", u30), کمکی, می‌شوم, and وظیفه/بست, which are both
    "position".
  - رسیدم ("my receipt") is a homograph of "I arrived".
  - طب/دوا are both "medicine".
  - "exchange" maps to both تعویض and تبدیل.
- **fa**:
  - a1_unit04 L6 "این باباهم" looks like a typo for بابامه.
  - من عمو دارم without یک.
  - رنگش چیه؟ قرمزه.
  - اورژانس vs اورژانسه in the cry for help.
  - u40 کیف رو ___؟ also takes دیدی.
  - یه چلوکباب لطفاً is more natural than لطفاً یک چلوکباب می‌خوام.
  - B1 نتونستم/نمی‌تونستم share one gloss.
- **prs**:
  - u42 قرار vs وقت/نوبت for a dentist appointment.
  - The spelling قهوه‌یی.
  - The spelling متأسفم/متاسفم (grading).
  - u18 اینه in a written-register line.
  - "یک کفش" vs یک جوره بوت.
  - تاییدی as "confirmation".
  - Several "این … است" frames (این تجربه/موجودی/هزینه است) are grammatical
    but stiff.
- **Engine/tooling**: slot_text translation has no accepted-answers list,
  so true synonyms (برادرم/داداشم) cannot both be accepted. The integrity
  scripts still skip b1_ packs (self-reference was checked by hand).

Remaining: no en-fa or en-prs practice pack is `unreviewed`. prs A1 u42 has
2 live recognition templates (floor 3); the unit has only 3 words. fa
a1_unit04 side_pair stays at 4 pairs (the side-relative set has 4 words).

Verification: `scripts/verify.sh --content-only` passes. Per-direction
practice-validate + practice-compile and `_practice_unit_scope_check.py`
were run before every commit.

### 2026-10-19 — prs-en practice packs
Scope: the 81 prs-en practice packs under docs/content/practice/prs-en that had
not been reviewed (A1 52, A2 9, B1 12, B2 8). The 25 packs that were already
reviewed were not touched. Method: eight fresh-context workers took 10-11
packs each in separate worktrees (branch content/review-practice-prs-en, PR
#48), and a shared audit script dumped every slot pool with its Dari glosses.
The coordinator then made a cross-pack pass. prs-en practice-validate and
practice-compile were run before every push. Every pack is now `reviewed`,
next reviewer `native_speaker_review`.

Fix count: 314 by the workers and 174 slot narrowings by the coordinator,
plus one revert (a1_unit12 جامه back to لباس, which matches the reviewed
overlay).

Defect classes:
- **Level-wide slot pools** (dominant). Many multiple_choice, listen_select and
  translation slots were filtered by part of speech only. At course scope
  they pooled the whole level: about 1290 A1, 480 A2, 560 B1 and 580 B2
  words. Some Dari prompts then had several right English answers
  (film/movie, stay/staying, pick/take/make/taking, باید = must/should, هم =
  also/too), and options were never taught in the unit. These slots now use
  the unit or lesson `prs_en_*_words` tags (about 250 slots).
- **Answer leakage at A2 and above** (the leak lint skips practice packs).
  Some backfill glosses contain the English word, such as "رفت (زمان گذشتهٔ
  go)", "گرفتن (در pick up: ...)" and "(شکل ing فعل keep)". In translation
  prompts and word_order hints they give the answer away. Pools were
  narrowed by part of speech or lesson tag. Two templates were removed
  (a2_unit27 adj_translate.003, a2_unit35 lesson01.translate.005). As a
  result, B1/B2 translation drills now mostly skip verbs.
- **Also-correct pairs** in matching and multiple_choice: lend/lending,
  broken/damaged, might/maybe, coworker/colleague, mistake/mistakes. These
  were narrowed out where a tag allowed it.
- **Dari text**: informal تو هم ... استی in a1_unit13 is now شما هم ...
  استین. English feedback strings (a1 u15, u16, u20, u46-49) are now Dari.
  Matching feedback that said "two words" for 4-5 pairs was corrected. No
  Arabic ي/ك, and no simple-past -ید in prs-en practice.
- **Not pack-fixable (engine)**: `feedback_frame` is stored but never shown by
  backend/app/practice/service.py. Practice translation has no
  accepted-answers list and no I'm/I am folding.

Not fixed: backfill glosses in scripts/backfill_lexemes_prs_en.py are outside
this lane. About 260 BACKFILL GLOSS FLAGS are listed in each pack's
review.notes. Worst: fee=معاش, next=پهلوی, strong=تُند, sink=نل,
job=وظیفه, chance=ریسک, expensive=قیمتی, evening=شام, party=میلاد,
course=کورس for "of course". There are typos (ترمیم کدن, تمرکز کدن), Iranian
glosses (wants=می‌خواهد, what's=چیست), informal تو glosses (you're, its,
you'd, آزاد استی؟), and identical glosses (refill/refills, swim/swimming,
sad/worried both خفه). About 30 glosses carry English words. Some lessons
have no lesson or unit tag (b1_unit01 lesson01, a1_unit14 lesson04,
a2_unit38 lesson04). Those slots still draw from the whole level, and a
backfill tag would fix them.

Native flags (about 36, listed per pack as "NATIVE FLAGS"):
- لباس vs Afghan کالا/رخت for "clothes" (a1 u12, u38 لباس‌شویی), and تشناب
  for "bathroom" (a1 u24).
- Kin and meal terms: بی‌بی/بابه/کاکا/ماما (u06); شب چاشت, صبح‌چاشت and
  کالا پوشیدن (u16); "خیلی خوش شدن" (u17).
- Gloss doubts: sound=آواز, juice=شربت میوه, buildings=تعمیرها,
  Spanish=هسپانوی, "نشان می‌ته" (b2 u03), first-person past glosses (کوچ
  کدم, داشتم).
New bug class: yes. "Level-wide practice slot". A slot with no semantic tag
pools the whole CEFR level in Endless Practice. Nothing lints for it. A check
in _practice_content_integrity_check.py that flags slots without a semantic
tag would prevent it. That script's a*_unit* glob still skips B1/B2.

Verification: `scripts/verify.sh --content-only` passes. prs-en
practice-validate and practice-compile ran before every push. Details are in
.local/logs/session9-practice-prs-en.md.

### 2026-10-19 — fa-en practice packs
Scope: the 71 fa-en Endless Practice packs under docs/content/practice/fa-en
that were not reviewed: A1 u04-16, u18-23, u33, u35-36, u39, u42-45, u47-56,
u64-65; A2 u27, u30-32, u35-40; B1 u01-06, u09, u12-15, u17-19; B2 u01-08.
Branch content/review-practice-fa-en (stacked on PR #43). Eight workers took
7-10 packs each in separate worktrees, and the coordinator merged them. Each
template was checked against its real lexeme pool (unit and course scope,
from scripts/backfill_lexemes_fa_en.py iter_specs) and sample renders,
plus the shared en realization and the fa-en overlay of the unit. Checklist
as in the fa-en overlay review above. All 71 packs are now `reviewed` with
`required_next_reviewer: native_speaker_review`.

Edits: pack templates, plus `UNIT_SENSE_OVERRIDES` entries in
scripts/backfill_lexemes_fa_en.py (about 215 entries, all keyed by unit stem
with the part of speech unchanged, so they do not affect other units or slot
matching). The global gloss tables were not edited.

Fix counts: 304. A1 u04-23 45 · A1 u33-48 36 · A1 u49-65 14 · A2 35 ·
B1 u01-09 54 · B1 u12-19 37 · B2 68 · coordinator 15 (12 B2 blanks, 3 glosses).

Defect classes found:
- **Wrong-sense glosses** (about 95): the gloss table keys a token once, so
  the unit's sense was often lost: bill as قبض (utility) in the restaurant
  unit, deposit as a bank deposit in bike rental, over in "pull over" as
  تمام‌شده, course as دوره for "Of course", miss/take/make/fee/long/next/
  full/way in the wrong sense, checking as جاری, had/moved in the wrong
  person.
- **Answer leakage through Latin text in Persian glosses** (about 60): glosses
  like «(در moving forward)», «(زمان گذشتهٔ go)», "social media",
  "pick up", "should not" printed the English answer in translation prompts,
  word_order hints and options. The leak lint skips practice packs, so these
  were found by hand.
- **Underdetermined prompts and also-correct distractors** (about 45):
  translation pools where one Persian gloss maps to several taught tokens
  (shop/store, hour/o'clock, must/should = باید, like/want, seems/sounds,
  tentative/cautious, calm/relaxed = آرام); translation slots drawing on the
  whole level (A1 u23 had 169 extra words, A2 u38 about 90 function words);
  multiple-choice pools that included also/too.
- **Unanswerable fill_in_blank** (24 templates, B1 u15/u17-19 and B2 u01-07):
  the frame "Please remember this word: ___" showed only a blank over a
  one-candidate pool. A `hint` slot now renders the Persian gloss.
- **False feedback** (about 20): "two words" for 5- and 6-pair matching,
  "food" for water and tea, a feedback naming every pool item a preference
  verb, a ticket that does not show the item.
- **English-only or mixed Persian-facing text** (about 20): English feedback
  on volume_* templates, English tokens inside Persian sentences («هوا sunny
  است»), English text_blocks.
- **English target errors** (about 10): missing "?" on question frames,
  "a bread", "I'd don't to open", "I'll pay with my cash".
- **Over-wide slots** (about 25): all-POS slots in A1 u43-48 reached numbers,
  proper nouns, pronouns and particles; auxiliaries in a verb MC (A1 u10).
- **Consistency** (1): A1 u65 frame used Leila, who is not in that unit.

New bug class: yes, two for this course. Latin inside a Persian gloss works
as answer leakage in generated items. Cue-less single-candidate
fill_in_blank frames are unanswerable.

Left in place (proposals in .local/logs/session9-practice-fa-en.md):
- Global gloss table: Latin remains in by, i'd, you'll, it's, that's, up,
  out, down, through, can't (A1 u10). looks/seems/sounds all به‌نظر می‌رسد;
  third/3rd both سوم; got/took/caught all گرفت; past verbs are glossed in the
  third person (رفت) in "I ..." frames.
- Generator: render_frame translations (I'm, It's) accept only the
  contracted form; there is no accepted-answers list for generated items.
- b1_unit16 (already reviewed) still has three cue-less "Please remember
  this word" blanks.
- Matching frames list only 2 slots in their text for 5-6 pairs (cosmetic).

Native-speaker flags: 55, listed in .local/logs/session9-practice-fa-en.md.
Main ones: light/bright/fun as کم‌رنگ؛ روشن / پررنگ؛ درخشان / شاد؛
سرگرم‌کننده; hardworking as زحمت‌کش; course as البته; take a class as
شرکت کردن در؛ گذراندن; refund as بازپرداخت; refills as تکرارهای نسخه; the
unit64 phrase glosses (that is nice = اون خوبه).

Verification: fa-en validate and compile before every commit. Warning counts
are unchanged: fa-en 18, fa-en-a2 5, fa-en-b1 2, fa-en-b2 5; practice
fa-en 0/0. The unit-scope check is unchanged (0 DEAD, 3 tier-short, 110
below-floor); the self-reference check finds 0 hits. `scripts/verify.sh
--content-only` passes.

### 2026-10-19 — backfill gloss leakage

Lane: lexeme backfill data (`scripts/backfill_lexemes.py` for en-fa,
`backfill_lexemes_en_prs.py`, `backfill_lexemes_prs_en.py`). Source: the
session9 practice reviews of en-fa/en-prs and prs-en. Branch
content/fix-backfill-glosses. No practice packs, overlays or fa-en data were
edited; no `required_next_reviewer` was touched.

New bug class: **answer leakage through lexeme glosses.** Practice pools
show `english_gloss` as the prompt or option, and no validator reads gloss
text. A gloss that embeds the target word ("loan (in امانت گرفتن…)",
"went = رفت (زمان گذشتهٔ go)") gives the answer away.

Fixes:
- en-fa: 190 unique glosses (about 250 lexemes) had Persian script removed,
  e.g. "(possessive form of کار)" became "(possessive form)" and "(in X,
  'to borrow')" became "(as in 'to borrow')". 38 A2 lesson04 dialogue lines
  were re-glossed as direct speech through `PHRASE_GLOSS_OVERRIDES`. Wrong
  B1 senses fixed: می‌دید → "would see / would have seen" (u07), شرکت →
  "participation" (u09).
- en-prs: 37 glosses had Persian script removed. 42 A2 lesson04 dialogue
  lines and one reading passage were re-glossed. پس in A2 u18 is now "back".
  The noun رسیدم ("my receipt") no longer carries the B1 past-verb tag.
- prs-en: 127 glosses had English text removed, e.g. "(زمان گذشتهٔ go)" →
  "(زمان گذشته)" and "(شکل ing فعل stay)" → "(شکل استمراری)". 19 sense,
  typo and register fixes (fee, sink, wants, chance, expensive, party,
  sound, managed, offered, fix, focus, saved, prioritize, joined, moved,
  had, found, you're, you'd). 11 per-unit sense overrides (next, strong,
  much, all, and "course" in "of course"). A new
  `prs_en_<unit>_lessonNN_function_words` tag gives the three lessons with
  no tag (a1 u14 l04, a2 u38 l04, b1 u01 l01) something to pool on.

Left open: 4 en-fa grammar-note pseudo-lexemes (A1 u06/u08/u09) whose
"gloss" is an explanatory note. About 60 en-nl glosses embed Dutch words
("past tense of zijn", "in 'de moeite waard'"); these need manual
rewrites. No other en-X course has backfill gloss data. Not mechanical in
prs-en: informal phrase glosses that come from overlays, and the
native-judgement flags (job=وظیفه, evening=شام, bathroom=تشناب). The
fa-en flags were not touched because PR #49 owns that file.
Verification: `scripts/verify.sh --content-only` passes. Self-reference,
integrity and fill-in-blank ambiguity results match the base branch.

### 2026-10-19 — shared en realization fixes
Scope: the "shared-en" lists that the fa-en (PR #43), prs-en A1/A2 (#45)
and prs-en B1/B2 (#44) reviews logged without applying, plus the PR #40
note that the de-en distractor and sequencing defects probably also affect
the other X-en courses. `docs/content/realizations/en/*` feeds fa-en,
prs-en, nl-en and de-en, so every change was mirrored in the overlays that
override the same field (pairs, answers, glosses, instructions, feedback).
Branch content/shared-en-fixes, draft PR #51 into
fix/wsl-handover-followups, 6 commits. Validate + compile for all 14 X-en
groups (fa/prs/nl/de-en, every level) ran after each batch: 0 errors.

**Character canon (decision).** Daniel is an engineer at a small company
downtown. That is his own A1 u23 self-description and what every A2/B1/B2
unit assumes (team, manager, projects, reports, the evening class "for
work"). Changes: A1 u02 l03 "I work at the library." -> "I'm an engineer."
(he is now a library member who greets the new member Leila, so u04/u05,
where he asks about library hours, are no longer contradictory); A1 u07
the cafe server is "Server", not Daniel; A1 u23 example "Leila is a
teacher." -> "My sister is a teacher." (Daniel's sister is the teacher of
u06); A1 u02 l02 "Leila is a woman. _ is an engineer." -> Sara (Leila is a
student). B1 u13 "Daniel, who joined the team in March" stays: it is Mia's
team, a move inside his engineering job. Leila: a student in A1 who works
in an office later; no other change needed.

Fixes (about 160 items in the realization, plus the mirrored overlay
fields):
- **Matching tests later-lesson words** (17 exercises, 16 units): A1 u06,
  u08 (fresh; l03 "the total price = eight dollars" -> "per pound"), u09,
  u10, u12, u13, u15, u16, u18, u19, u20, u21; A2 u26, u30, u32, u33. The
  forward pairs are removed from the realization and the four overlays'
  pairs, accepted answers and feedback. u09/u10/u12 got one review pair
  from an earlier unit (library, bank, cold) to stay at 6. u19 prefer clue
  "a stronger preference" -> "liking one thing more than another".
- **Answer leakage**: 29 English "Write that ..." / "Give Daniel advice
  ..., starting with 'If I were you'" blocks are now empty: B1 u01-u11
  (16), B1 u16 reply_advise_daniel (the prs-en instruction now carries the
  task), A2 u30-u40 (10), and the A1 lint hits u08 write_kilo, u09
  write_in_front_of, u11 write_weather. Every overlay already gave the task.
- **B1 u03 you/we**: the "you" prompt is gone; nl/fa instructions now say
  we/(ما) like the key (prs/de already did). The same mismatch was fixed in
  B1 u07 write_if_not_ready/write_backup_plan. B1 u08 write_before_upstairs:
  nl/fa asked "someone should check", but the key is a request.
- **Dialogue logic**: A1 u65 clerk "Can I exchange it for a larger size?"
  -> "We can exchange it for a larger size."; B1 u06 "before he arrived" ->
  "before the stranger arrived"; B1 u08 "when she gets here" (Daniel is not
  home yet) -> "when she arrives"; B2 u01 the mini-argument now states the
  concern before "That is a fair concern" ("Some managers say collaboration
  is weaker."); B2 u03 Leila's second "Exactly." (to a statement) -> "That's
  fair."
- **Answer keys**: A1 u49 respond_own_sorting_statement held the lesson04
  writing key (now trash/sort answers); write_own_sorting_message dropped
  the two "trash goes out on Fridays" variants; fa-en dropped its
  off-prompt "recycling bins" answer and feedback mention. A1 u58 "They saw
  ... That's twelve dollars." -> "The tickets were twelve dollars."
- **Other English/canon/sequencing**: A1 u11 dialogue rain "tomorrow" (the
  forecast says tomorrow is sunny) -> "on Saturday"; u30 "only play
  together sometimes" -> "rarely play together"; u32 gray -> black; u38 the
  prompt no longer asks for untaught "I have to", and need_to is no longer
  matched by the chore distractors; u39 fa/prs "her" distractors gave the
  "my" answer away; u41 "This soup needs you to add some salt." -> "Please
  add some salt to the soup."; u49/u50 "borrowed at" -> "from"; u51 "their
  trip" -> "her trip ... with Mia", and Leila (not Daniel) pays, as the
  reading and key say; u58 the reading's guide question is Daniel's, as in
  the dialogue; u63 "Put the bag on the shelf?" -> "Can I put ..."; u64 Mia
  now shows her photo before Leila praises it; A2 u25 "Since when have you
  lived ...?" -> "How long have you lived ...?"; A2 u28 medicine prompt no
  longer fits "prescription"; A2 u37 untaught nobody/cannot -> the
  others/can't.
- **PR #40 carry-over (overlays)**: every de-en distractor that PR #40
  removed was checked against nl/fa/prs-en, then English distractors in A1
  u03-u14 got a token-sequencing scan and all listen_select items a
  heard-in-audio scan. Fixed: untaught (u04 opens, also de-en; u05 quarter
  in lesson01; u06 cousin(s)/grandparents; u09 very; u11 closed/busy, also
  de-en), the tested speaker's own line (u10, u12, u14), also-correct (B1 u03
  weekend), "choose the sentence you hear" with heard distractors (u21
  nl/fa instruction now targets Daniel's request), and u30 fa "reading".
  Most other heard-in-audio hits are content questions ("how much is the
  popcorn?") where the heard option is a fair listening distractor. Those
  were left.

Left as is, with reasons:
- A1 u12 l03 match_label_fields mixes field/value pairs with definitions
  (Large, Black). That is a format choice, not a wrong key. Dropping them
  gives 3 pairs.
- A1 u08 l03 match_labels Water/Tomatoes are not on the label, but they are
  lesson01 review pairs ("sold by the bottle/kilo"), so they are kept.
- A1 u49 word_bank "trash" without "?": deliberately punctuation-neutral
  (10-11 review). Not changed.
- A2 u25 notice_text ("You have lived at your new address since last month,
  so ...") is still odd for a generic notice. Fixing it means rewriting
  lesson03.exercise03 in three courses.
- A1 "Write that you ..." pronoun-swap prompts (u09-u23, about 15): not
  flagged by the lint. A1 scaffolding was left for the owner, as in PR #37.
- A1 u21 "One way or round trip?": a choice question, not a leak (PR #37).
- Forward-reference script: still lists u20 right "big" (the base form of
  "bigger") and u44 rights "flowers bloom"/"the leaves change color". All
  four overlays override those rights in the learner's language.

Warnings: A1/A2 groups +4 each (fa-en 18->22, prs-en 19->23, nl-en 57->61,
fa-en-a2 5->9, nl-en-a2 25->29, prs-en-a2 33->37). The cause is matching
exercises now at 5 pairs (below the 6 aim; u18-u21, A2 u26/u30/u32/u33),
the same warning that u22-u24/u30-u33/u44-u49 already carry. B1/B2/de-en
counts are unchanged. Leak lint: 43 -> 36 hits; X-en 10 -> 3 (the u21
choice question). `required_next_reviewer` was not changed anywhere.
Native flags (new learner-language text): nl/de/fa/prs clues for "per
pound" and "library" (u08/u09); fa مهندس / prs انجنیر glosses (u02); fa
گارسون / prs پیشخدمت for the cafe server (u07); prs "درست می‌گین" for
"That's fair" (B2 u03); fa "چند وقته" / prs "چند وقت استه که" for "How
long" (A2 u25).

Verification: `scripts/verify.sh --content-only` passes.

### 2026-10-19 — fa-en/en-nl gloss cleanup

Scope: the backfill gloss tables (lexeme `english_gloss`, used by generated
practice items) for fa-en and en-nl, plus four prs-en B1 review fields.
Branch content/gloss-cleanup-fa-en-nl. Lists come from
.local/logs/session9-backfill.md and .local/logs/session9-practice-fa-en.md.

- **fa-en answer leakage** (scripts/backfill_lexemes_fa_en.py): 101 Persian
  glosses carried Latin text, which shows the English answer inside the
  prompt: "(مخفف it is)", "(زمان گذشتهٔ go)", "(در social media)",
  "(منفیِ فعل کمکی do)". Rewritten in Persian, e.g. "(شکل کوتاه‌شده)",
  "(گذشتهٔ «رفتن»)", "(مثلاً «شبکه‌های اجتماعی»)". The fixes cover
  EN_TARGET_TO_FA_GLOSS, FA_EN_EXTRA_LEXEMES and LEVEL_SENSE_OVERRIDES. The
  PR #49 UNIT_SENSE_OVERRIDES had no Latin and were not changed. Resolved
  glosses with Latin: 88 before, 0 after.
- **fa-en near-duplicates** (practice-review proposals): looks, seems and
  sounds were all به‌نظر می‌رسد; third and 3rd were both سوم; got, took and
  caught were all گرفت; seeing equalled see. Each now has a distinct gloss.
  you'd lost the informal تو. said and appreciate were made clearer.
- **en-nl target-word leakage** (scripts/backfill_lexemes_en_nl.py): 92
  distinct English glosses (96 occurrences in NL_GLOSSES, the C1 table and
  NL_UNIT_GLOSS_OVERRIDES) contained Dutch. Examples: "past participle of
  zijn", "part of voorstellen", "separable: komt ... aan", "in 'de moeite
  waard'", "(van toepassing, applicable)", "idiomatic 'zit vol'". Fixes
  either strip the Dutch ("past participle", "separable verb") or re-gloss
  in English ("as in 'worth the effort'"). Left in place: subject-agreement
  notes such as "(with hij/zij)", proper-noun self-glosses, and English
  homographs (help, pet, ten, mail).
- **prs-en review routing**: b1_unit06, b1_unit16, b1_unit17 and b1_unit19
  had `required_next_reviewer: null` after PR #44, even though their notes
  raise Dari-register questions (ناوقت, آواز دادن, the would/if past
  counterfactual, under budget). All four are now `native_speaker_pass`. No
  `native_speaker_review` value was changed.

New bug class: no. This is the gloss-leak class already logged for
prs-en and fa-en practice. The en-nl leak is the same class in English
glosses.

Verification: validate and compile for every fa-en, en-nl and prs-en
manifest entry (0 errors, warning counts unchanged).
`scripts/verify.sh --content-only` passes. Self-reference check: 0 hits.
Integrity check: 5 class-B, 0 class-A (unchanged). Fill-in-blank ambiguity:
0.

### 2026-10-19 — checkpoint gaps
Scope: unit-checkpoint coverage for en-fa B2 u01-08 and en-prs B2 u01-08
(branch content/checkpoint-gaps). en-nl C1 u01-08 was already closed
(104/104 before this pass). Baseline from `app.scripts.checkpoint_coverage
--all`: en-fa 83/91, en-prs 82/90, every missing unit at 0 items.

Root cause: no lexemes and no practice packs for either B2 course.
`scripts/backfill_lexemes.py` and `scripts/backfill_lexemes_en_prs.py` only
wired A1-B1, so the "Farsi B2" / "Dari B2" courses had nothing for
`generate_checkpoint()` to draw on. Same shape as the en-nl C1 fix (13725f06,
09bbac62).

Fix:
- Backfill extended to B2 in both scripts (UNIT_FILES_B2, B2 course loop, no
  phrase derivation). New glosses + POS for 364 fa and 332 prs tokens; B2-only
  gloss/POS overrides where an earlier-level gloss is the wrong sense (e.g. fa
  شیر lion -> tap, خواننده singer -> reader, نه nine -> negation; prs باشیم,
  نه, بست, خواننده). A1-B1 dry-run output byte-identical.
- B2-prefixed practice tags: curated per-unit pools, per-lesson translation
  pools and single-member anchors (48 fa, 54 prs).
- 16 new packs, docs/content/practice/en-{fa,prs}/b2_unit01-08.yaml, 14-16
  templates each, all three tiers over every lesson, no listen_select, no
  fill_in_blank. Sentence frames are the unit's own sentences with one
  single-candidate slot; no candidate appears in its own frame. prs frames
  contain no 2pl verb forms. Review: unreviewed, required_next_reviewer:
  native_speaker_review.

Result: en-fa 91/91, en-prs 90/90, en-nl 104/104. Offline port of
generate_checkpoint gives 15/15 for every new unit on 5 seeds.

Open (not fixed here; details in .local/logs/session9-checkpoints*.md):
- All new glosses are drafts for native review.
- prs B2 realizations: Iranian -ید in examples (u01, u03, u05, u07, u08),
  ungrammatical "هستند" exercise targets (u03, u06, u07), three
  mismatched example glosses in en-prs b2_unit05 lesson02, and an open
  decision on -ید vs -ین in the formal-register lesson (u05).
- Earlier-level mis-glosses seen but left alone (overridden for B2 only):
  prs باشیم "(if) we have", several A1-B1 glosses that quote Dari script.
- One sense per token within B2: fa قطعی / تازه lose their u08 sense.
- fa B2 checkpoints lean on matching_pairs (5-8 of 15 items); typed answers
  grade strictly, so colloquial variants (بارون for باران) are marked wrong.

### 2026-10-19 — en-prs B2 register fixes

Scope: `realizations/prs/b2_unit01..08` and `overlays/en-prs/b2_unit01..08`
(Dari for English speakers). 22 fixes. `native_speaker_review` untouched;
backfill scripts and practice packs untouched (PRs #50/#54).

Register (class 1.28, the 8 `check_dari_register.py` findings, now 0):
- Iranian 2pl -ید to Afghan -ین (PR #40 convention): u01 card بگویید to
  بگویین; u03 card بدهید to بدهین; u07 card بیایید to بیایین; u08 grammar
  card بگویید/کنید to بگویین/کنین. `introduced_tokens` updated to match.
- Ungrammatical grammar_check prompts used the Iranian copula هستند; the
  agreement error now uses Dari استند (u03 L3 ex08, u06 L2/L3 ex08, u07 L2
  ex08). Answers unchanged.
- u05 formal lesson (lesson03) is deliberately formal written register
  (institutional letter with خواهشمندم / لطف نموده), so its -ید forms stay
  (به تعویق بیندازید, امضا کنید, روان کنید). Flag for native review. The one
  gated hit, بنویسید in card06, became the impersonal formal passive
  درخواست رسمی باید کوتاه و روشن نوشته شود.

Checklist pass:
- Wrong-sense or mismatched example glosses: u01 L2 بیشتر شاگردان ("most",
  not "more"); u05 L2 card01/06/07 glosses described other sentences; u05
  L2 card09 همکاری ("cooperation"); u05 L3 card01 روان کنید ("send", not
  "email"); u08 L3 card02 بی‌طرف ("impartial").
- Naturalness: u02 L1 card07 adds the missing اگر; u03 L2 card09 now
  تب نشانه بیماری جدی است، اما نه همیشه; u06 L3 card08 now
  هر خانواده رسم جداگانه خود را دارد.
- Missing accepted answers: u02 L1 ex05-07 adds ممکن است ...; u08 L2 ex05-07
  adds the مستقیم variant (the prompt says "directly").
- ZWNJ and Arabic ي/ك: clean. No answer leakage, no untaught or also-correct
  distractors found.

Left for native review: the u05 lesson03 -ید decision; audit-tier هستم in
u05 L2 card09 and u07 L2 card01 (formal written, not gated). New tokens
(بگویین, بدهین, بیایین, کنین, اگر, اما, نوشته, شود, خود, دارد) need glosses
in the B2 lexeme backfill (PR #50/#54).

Verification: en-prs-b2 validate and compile 0 errors, 0 warnings;
`check_dari_register.py` 0 findings; `scripts/verify.sh --content-only`
passes.

### 2026-10-20 — en-fa A2 u09-18, B1 u01-16, B2 u01-08 language review (fresh-context review; branch content/review-en-fa-upper, PR #57)
Scope: overlays/en-fa + realizations/fa for 34 units (68 files); practice
packs, backfill scripts and realizations/en untouched. Seven parallel
reviewers on disjoint files; the coordinator committed in chunks.

Fix count: 184 (A2 49 · B1 92 · B2 43), plus a follow-up that replaced 216
template teaching-card notes in B2 u01-08 and the *آب قطع بماند* →
*آب قطع باشد* change in B2 u02.

Defect classes (all had passed a green compile):
- **Template learner-facing notes.** Every B2 vocabulary card note was the
  same "Farsi form: X. Watch ezafe links…" boilerplate. All are now
  card-specific, and the ezafe claims were hand-checked: three draft
  rewrites wrongly said *به جای*, *در صورت* and *قابل دفاع* take no ezafe.
- **Wrong or unanswerable keys.** A2 u12 ex06 asked for what Nima tells
  the doctor, but the key was the doctor's advice. B1 u08 L05 ex01.
- **Meaning-changing accepted answers.** B2 u02 accepted "probably" for
  "must have". B2 u03 dropped a hedge. B2 u05 accepted imperatives for a
  question.
- **Missing natural variants.** Pro-drop, که-less clauses, comma joins,
  and two-word *است*: grading folds ZWNJ but not a space.
- **Wrong English glosses.** B1 u07 wish forms ("you wish you were" for
  *کاش اونجا بودی*). *البته* glossed "however". *پیش‌پرداخت* glossed
  "deposit".
- **False grammar and register notes.** Mandatory resumptive clitic (B1
  u10). Copula endings called pronoun suffixes (B1 u04). Colloquial notices
  called "written register" (A2).
- **Persian naturalness and ZWNJ.** *میاید* → *می‌آیید*, *همینطور* →
  *همین‌طور*, *نگفت هیچی* → *هیچی نگفت*, *کمک نیما رو می‌کرد* →
  *به نیما کمک می‌کرد*.
- **Validator interaction.** Wrapping a lone Persian quote in *asterisks*
  inside single-answer dialogue_response feedback fails the compiler. This
  is now an exception in AUTHORING_GUIDE §15.

Native flags are recorded in each file's review.notes. Examples: register
mixing in A2 notices, *اعلامیه* vs *اطلاعیه*, Thursday/Friday weekend,
*برابر* vs *مساوی تقسیم*, spoken -ین/-ید.

### 2026-10-20 — en-nl overlay + nl realization language review (A1-C1)

Scope: all 105 en-nl units (overlays/en-nl + realizations/nl, A1 67, A2 11,
B1 11, B2 8, C1 8). Practice and realizations/en untouched. About 406 fixes,
most of them missing accepted-answer variants (je/jij, me/mij, er/daar,
equally natural V2/fronted orders, digit forms, synonyms). Each file's
`review.notes` has a "Language review 2026-10-20 (session 9, en-nl)" paragraph
with the per-key list and native flags; `required_next_reviewer` unchanged.

Substantive classes:
- Dutch grammar/idiom: C1 u06 `iemand aan het hart gaan` (= grieve) taught as
  "close to my heart" -> `na aan het hart liggen`; C1 u07 `het gemeentelijke
  rapport/plan`; A1 u62/63 `een rondvaart maken` (not doen); A1 u36 `laten we
  het vieren`; A1 u33 fietsen word order and `naar mijn werk`; A1 u34 `via de
  app`; A1 u58 pleonastic `heel geweldig`; A1 u56 `hoe laat wilt u de
  voorstelling`; A1 u35 `Ik studeer graag nieuwe dingen`; B2 u01 initial Echter.
- Wrong grammar notes: hardlopen separability (A1 u32/u34), waarover, vroeg of,
  moet niet, ondanks dat (B1 u02-u06), A1 u14 -er/-st.
- Logic/canon: A1 u22 callee/caller swapped in the phone dialogue; B1 u08
  reading contradicted its own counterfactual; B1 u01 "first" question; A1
  u31 pet canon; A1 u38 `Leuk je te zien` at a first meeting.
- Answer-key integrity: valid-Dutch distractors (A1 u10, u20, u23, u37);
  interchangeable matching rights (A1 u11, B2 u01/u03/u08); listen tasks that
  graded one line against whole-dialogue audio (A1 u46-u48, new pending
  single-line assets); A1 u45 tested_text vs audio; underdetermined blanks.
- English: volksuniversiteit "community college" -> "adult education centre";
  parasol "umbrella" -> "beach umbrella"; English lesson titles in nl
  realizations A1 u70-u72.

Follow-up outside scope: practice/en-nl/b1_unit08.yaml feedback frame still
says "Nu heeft Lotte meer tijd" (reading now says geen tijd).

Verification: `scripts/verify.sh --content-only` passes; answer-leakage check
unchanged from baseline (36 hits, none new).

### 2026-10-21 — en-fa A1 u15-28 language review (fresh-context review; branch content/review-en-fa-a1-r2)
Scope: overlays/en-fa + realizations/fa for 14 units (28 files). Four
parallel reviewers on disjoint files. realizations/fa is used only by en-fa.

Fix count: 152 (variants 98 · English 38 · script 7 · consistency 5 ·
mismatch 3 · Persian 1 · giveaway 0).

Defect classes (all had passed a green compile):
- **Missing natural variants.** Pro-drop with/without *من*, comma joins,
  *نگران هستی* vs *نگرانی*, *توی/تو* beside *در*, *به سگم غذا می‌دم*.
- **Scrambled word_order variants.** Reviewers added alternative orders to
  word_order exercises; the compiler warns on these, so they were dropped.
- **Facts contradicting the unit's dialogue.** A1 u25 summary said brown
  hair (dialogue: black); A1 u28 option said Sara and Nima agree on the
  bicycle (only Sara does).
- **False notes.** *منم* explained as *هم/است* (it is *من* + *-م*);
  *گشنه‌ام* claimed to appear earlier in the course; untaught *مجموع* in a
  matching exercise.
- **ZWNJ.** *میشه/میرن* → *می‌شه/می‌رن* (A1 u22); meaningless ZWNJ after
  *د* in *بلند‌تره/بد‌تره* removed (A1 u15; practice pack and
  backfill_lexemes.py updated to match).

Native flags: 14, recorded in each file's review.notes (e.g. *در* vs
*تو* for in/at, *خسته‌ام* vs *خسته‌م*, *آشپزخانه* vs *آشپزخونه*, *رو* with
*غذا دادن*, *او* vs *اون*, 30 toman per dollar).

Verification: `scripts/verify.sh --content-only` passes with warnings
identical to baseline; answer-leakage 36 (unchanged); practice
self-reference 0.

### 2026-10-24 — en-de/en-es/en-fr residual realization language review (fresh-context review; branch content/review-real-en-de-es-fr)
Scope: 49 files with no session-9 pass (de 14, es 13, fr 22), plus their paired overlays.
Fix count: about 113 (de 53, es about 19, fr about 41).

Defect classes (all had passed a green compile):
- **False grammar notes.** de *den* glossed "accusative/dative"; de *dennoch*
  called "stronger than allerdings"; de *kein* rule too narrow; fr *vraiment* note.
- **Ungrammatical or unidiomatic target text.** fr *se reposer la voix*;
  de *beiseitewischen*; es *un buen desarrollo* and *muy delicioso*.
- **Mood.** es *eso no quita que* and fr *cela n'empêche pas que* were
  followed by the indicative; both now take the subjunctive.
- **Broken English.** "the disadvantages outweigh for me"; "He is maybe
  late"; "I wear medium size"; "has hurt since yesterday".
- **Answer giveaway.** fr A1 u02 prompt "soixante plus dix" revealed the blank.
- **Audio script out of sync.** A worker changed a dialogue line but not
  its audio script (fr B2 u01); the drafting tool A spot-check caught it.
- **Missing variants.** Digits, punctuation and short answers.

Native flags: about 20, recorded in review.notes and in
.local/logs/session10-review-en-defr*.md.

Verification: verify.sh --content-only passes with WARN 2651 (the same set
as the baseline); answer-leakage 36 (unchanged); practice self-reference 0.

Owner decisions applied (same PR, follow-up commit). No item was re-keyed and
`required_next_reviewer` is unchanged:
- **de B1 u38:** the weil-clause hung on a dass-clause, so the reason was
  ambiguous. The disagreement now gives its reason with *denn*: "Ich stimme
  nicht zu, dass Homeoffice besser ist, denn Teamarbeit ist im Büro einfacher."
- **de B1 u50:** "Trotzdem sollten wir ..." came right after agreeing, which
  broke the discourse logic. It is now "Deshalb sollten wir ...".
- **de C1 u07:** "sicher übertragen" is now "zuverlässig übertragen"
  (reliability is meant), with the English changed to "reliably".
- **es A2 u21:** "de ocho a tres de la tarde" is now "de ocho de la mañana a
  tres de la tarde". "Me interesa porque está más cerca" (the job as the
  subject) is now "porque la escuela está más cerca".
- **es B1 u27:** past regret is now the personal "Tendría que haber entregado
  el formulario ayer". The impersonal "Habría sido necesario que entregara..."
  stays accepted.
- **fr A1 u02:** the phone numbers had 8 digits. They now have 10 (06 15 02 97 43
  and 07 20 41 89 36).
- **fr B2 u08:** "Les deux avis aiment les croissants" personified the reviews.
  It is now "vantent", and *vanter* is taught.
- **fr A2 u16 and B2 u02:** two non sequiturs were rewritten:
  - A2 u16: "C'est pour ça que c'est ton choix" is now "C'est ta passion,
    c'est pour ça que tu préfères la pâtisserie".
  - B2 u02: "raté le bus à cause de la circulation" is now "Son bus a
    peut-être pris du retard à cause de la circulation".

Defect class: **discourse-logic / connector misuse.** Each text compiled and
was grammatical, but its connector (weil, trotzdem, c'est pour ça que,
à cause de) did not match the logic of the sentence or dialogue. Changed audio
scripts stay pending_generation.

### 2026-12-05 — en-nl A2 u86/u94 & en-fa A2 u20/21/25/26 review (fresh-context review; branch content/review-launch-a2-nl-fa-20261205)
Scope: 6 launch-gate A2 units (14 content files) — `en-nl` u86 and u94 (realization,
overlay, practice × 2), `en-fa` u20 and u21 (practice packs only; realizations and
overlays already reviewed), and `en-fa` u25 and u26 (realization, overlay, practice × 2).
Strictly disjoint from all existing `content/review-*` branches, with zero `fa`/`prs`
mixing. No `backfill_lexemes*.py` edits and no `content_key` re-keying; all existing
`review.notes`, numbered native questions, and `required_next_reviewer` fields
preserved.

Fix count: 63 across 14 files (`en-nl` u86: 10 [realization 2, overlay 6, practice 2];
`en-nl` u94: 5 [realization 0, overlay 4, practice 1]; `en-fa` u20 practice: 6;
`en-fa` u21 practice: 6; `en-fa` u25: 16 [realization 4, overlay 7, practice 5];
`en-fa` u26: 20 [realization 0, overlay 8, practice 12]).

Defect classes caught:
- **Dead practice templates (0 unit-scoped candidates -> fixed to 0 DEAD):**
  - `nl` u86 `lesson01.order.003` referenced semantic tag `weather_adj_pure` (zero
    A2 u86 candidates); re-pointed to `nl.a2.unit86.lesson03.zullen_of_gaan` with
    `frame: 'De wolken zijn {item}.'` and `zullen_vs_gaan_contrast` adjective
    (`donker`).
  - `fa` u26 `lesson01.match.006` (`&id001`) restricted POS to `[noun]` (5 distinct
    fills < 6-slot minimum); expanded `part_of_speech` to `[noun, adverb]` on
    `choose.001`, `match.006`, and `translate.012` so `تازه` enters the pool (6
    distinct fills, 26/26 unit lexemes hosted).
- **Answer-leaking / wrong-sense / case-pair practice pools:** dropped `verb` from
  `&unit_word` in `nl` u86 (removing answer-leaking `zult`, `beloof`/`Beloof`, wrong-sense
  `zijn`, and context-bound verbs) and `nl` u94 (removing wrong-sense `opnemen`
  'to pick up the phone; to record' and context-bound verbs while keeping `preposition`
  so `match.002` retains 6 fills).
- **Drifted / inaccurate practice feedback frames:** fixed `choose.004` and
  `choose.006` in `fa` u21, `choose.003` and `match.009` in `fa` u25 (zero ending
  for he/she), and seven frames in `fa` u26 (`choose.001`/`002`/`003`/`005`,
  `match.006`/`007`/`008`) after backfill POS/gloss updates.
- **Ambiguous bare `fill_in_blank` cues:** added `({hint})` with
  `slot_rendering: {hint: english_gloss}` on `fa` u20 `lesson03.order.016`, `fa` u21
  `lesson03.order.014`, `fa` u25 `lesson03.fill.013`, and `fa` u26 `lesson05.fill.011`.
  (`fa` u25 `fill.014` kept as open recall because its backfill gloss contains nested
  parentheses.)
- **Wrong demonstrative in practice variant:** removed `"اون فیلم رو {item}."` ("that
  film" for English "this film") on `fa` u25 `sentence.022` and added `او` /
  `این فیلمو` variants.
- **Duplicate matching clues, bare negative clue, and morphology notes:** disambiguated
  duplicate `finished time` clues in `fa` u25 `lesson03.exercise03` and bare `هنوز`
  clue in `lesson06.exercise03`; aligned spoken `*-یم*` (written `*-ایم*`) notes and
  added `دیده‌یم` in `fa` u25 `lesson02`.
- **Missing accepted-answer variants & strict comma-less dictations:** migrated
  `nl` u94 `dictation_lotte` and `fa` u26 `dictation_train` from `correct_response` to
  `accepted_answers` (keeping `orthography_strict: true`); added taught `jou`,
  `te laat`, `fiets`, `یک`, `متاسفانه`, explicit `من`/`او`/`اون`, and word-order
  variants across `nl` u86/u94 and `fa` u20/u21/u25/u26 overlays/practice packs;
  replaced redundant period-less `fa` u26 `sentence.017` variant with
  `نیما خونه {item} بود.`.
- **Phantom `introduced_tokens` & misplaced token provenance:** removed phantom
  `ze`/`Fijn` in `nl` u86; moved `خوبه` to `lesson02.teach.verbs` in `fa` u25
  (keeping intentional backfill-referenced `نه` on `negative_shape`). Kept `fa` u26
  `word_bank` arrays in sentence order (client shuffles dynamically).

Backfill & native flags: preserved in each file's `review.notes` (incl. `nl` u86
`bus`/case pairs/`zult`, `nl` u94 `waarvoor`/`Waarvoor` & `opnemen`, `fa` u20 39
`source_gloss` rows, `fa` u21 18 `source_gloss` rows, and existing native questions).

Verification:
- `compile_content.py validate` + `compile`: `en-nl` 0 error(s), 28 warning(s)
  (pre-existing A1 only); `en-fa` 0 error(s), 2 warning(s) (pre-existing A1 only);
  sibling `es-fa` `validate` 0 error(s), 2 warning(s) (pre-existing A1 only).
- `compile_content.py practice-validate`: all `en-nl` packs 0 error(s), 0 warning(s);
  all `en-fa` packs 0 error(s), 0 warning(s).
- Targeted `_practice_unit_scope_check`, `_practice_slot_check`,
  `_fill_in_blank_ambiguity_check`, and `_practice_content_integrity_check` (Bug
  Classes A & B) across all 6 target packs: 0 DEAD templates, 0 errors, 0 ambiguity
  hits, 0 Bug Class A/B hits.
- Targeted phantom `introduced_tokens` check across `nl` u86/u94 and `fa` u25/u26:
  0 phantoms in `nl` u86, `nl` u94, and `fa` u26; only intentional `نه` on
  `fa.a2.unit25.lesson01.teach.negative_shape`.
- Mechanical YAML & Persian-script hygiene sweep across all 14 touched files: 0 issues.

Remaining unreviewed launch-gate units: `en-prs` A2 units 31, 32, 33, 39 (separate Dari
lane, untouched).
### 2026-12-05 — en-prs A2 u31, u32, u33, u39 review (fresh-context review; branch content/review-prs-a2-31-33-39-20261205)
Scope: `docs/content/realizations/prs/a2_unit{31,32,33,39}_*.yaml`,
`docs/content/overlays/en-prs/a2_unit{31,32,33,39}.yaml`, and
`docs/content/practice/en-prs/a2_unit{31,32,33,39}.yaml` (12 files; final 4
unreviewed launch-gate A2 units). `realizations/prs` files are shared across
`{de,es,fa,fr,nl,ru}-prs`, so no `target.text`, `content_key`, or template ID
was altered or re-keyed.

Defect classes (all had passed a green baseline compile):
- **Canonical Dari register & metalanguage.** Placed canonical `-ین`
  *بیاورین* ahead of contracted *بیارین* in u31 (`lesson02.exercise06`,
  `lesson06.exercise07`); replaced *پاسخ* with Afghan Dari *جواب* in u32
  `lesson04` realization title.
- **Broken `word_order` phrase templates.** u32 `lesson01.order.003` (drew
  a colon-paradigm list and multi-sentence phrase), `lesson04.order.002`, and
  `lesson06.order.002` (multi-sentence duplicate-tile dialogue turns) were
  converted to single-clause `w_نخوابی`, `w_پیشنهادت`, and `w_بخری` frames,
  and the unused lesson phrase tags were pruned from `tag_schema`.
- **Missing accepted variants & post-*که* pronoun drops.**
  - u31: hamza-less *متاسفم* and *نمی‌تانم* extras in `lesson06.exercise06`;
    taught *ممکن است* / *می‌توانین* / *می‌تانین* / *به من* variants in
    `lesson01.exercise06`; *لطفاً*-final forms in `lesson04.exercise07`,
    `lesson06.exercise07`, and practice `lesson02/04.translate.002`.
  - u32: *پیش داکتر*, *زیاد آب*, and *که*-less *پیشنهاد می‌کنم دیر نخوابی.*
    in `lesson04.exercise05`; *تشکر. همین کار را می‌کنم.* joins in
    `lesson04.exercise06`; *هر روز باید* and *پیشنهاد می‌کنم (که) دیر نخوابی.*
    in `lesson06.exercise05`; *که*-less/*تو*/word-order variants in practice
    `lesson01/02/03.translate.002`.
  - u33: 4 *صبح*-omitted reply variants (`و`/`.`) in `lesson06.exercise05`;
    24 deduplicated period-joined *شیرینی دیگر نمی‌خورم* and *سعی می‌کنم*
    variants in `lesson06.exercise06`; *که*-less/*سعی می‌کنم*/*آیا*/*تو*
    variants in practice `lesson02/04/05.translate.002`.
  - u39: 8 explicit post-*که* *او* variants in `lesson04.exercise06`; 54
    omitted post-*که* *تو* combinations plus 6 *آیا*/*یا نه*/*که*-dropped
    variants in `lesson06.exercise06` (`grading.py` strips clause-initial
    pronouns after `.`, `،`, `و`, not across *که*); *آیا*/*یا نه* variants in
    `lesson02.exercise06` and `lesson05.exercise06`.
- **Underdetermined informal-2sg cues.** Added `(to a friend)` /
  `talking to a friend` labels to u31 practice `lesson02.translate.002`, u32
  practice `lesson01/02/03.translate.002`, u33 practice `lesson05.translate.002`,
  and u39 overlay `lesson02/03/05/06.exercise06`.
- **False lesson attribution & overlay/practice polish.** Removed false
  `from the lesson on ...` attribution on 25 unit-wide `choose.001` /
  `translate.001` templates (u31 ×4, u32 ×5, u33 ×4, u39 ×12); italicized 3
  Dari feedback spans (`lesson03.exercise06`, `lesson06.exercise05`,
  `lesson06.exercise06`), replaced a heard-time distractor in `lesson06.exercise02`,
  standardized `Masood` spelling in `lesson05.order.002`, and clarified the
  *نگذارین* gloss in u31.
- **Phantom `introduced_tokens`.** Moved u31 *بگذارم* from
  `lesson04.teach.leave` to `lesson05.teach.may_i` (syncing L04/L05 broad
  practice pools) and u39 *می‌نویسم* from `lesson04.teach.writes` to
  `lesson04.teach.i_write`.

Out-of-scope backfill & native flags (kept unchanged on this branch; preserved
with existing native-reviewer questions and `required_next_reviewer` fields):
- `scripts/backfill_lexemes_en_prs.py` glosses *شیر* as `"lion"` instead of
  `"milk"` (u31) and *امتحان* as `"trial; try (as in 'let us try')"` instead of
  `"exam"` (u32); both remain excluded from practice pools.
- u39 L06 backfill gloss spells `Rahila` vs `Rahela` in the unit's list.
- u33 L06 introduces 0 new backfill lexemes so practice drills span lessons 1–5.

Verification: `compile_content.py validate` and `compile` (`en-prs-a2`: 0
errors, 14 pre-existing u09/u10 warnings) plus `validate` on `{de,es,fr,nl,ru}-prs-a2`,
`practice-validate`, `check_dari_register.py`, phantom/forward-ref/scope/slot/ambiguity/integrity/self-ref/CI
checks, live `grading.py` check on u39, and `scripts/tests` suite pass.
### 2026-12-06 — en-prs A2 u22-30 and u34-38 fresh-context review (branch content/review-prs-a2-22-30-34-38-20261206)
Scope: 14 A2 units (42 files: `realizations/prs`, `overlays/en-prs`, and `practice/en-prs` for units 22–30 and 34–38), continuing the `en-prs` A2 review alongside u31–u33 and u39. Realization metadata fixed *Wahida* vs *Leylma* in u30 `review.notes`; dialogue transcripts, character names, `introduced_tokens`, `required_next_reviewer`, and native-review open questions were preserved intact.

Defect classes (all 14 units had compiled cleanly):
- **False or inaccurate grammar notes and cross-references.** u24 `teach.wait` reversed the position of objects relative to *منتظر* (*before* instead of *after* *منتظر*, before *بودم*); u25 L05 profile note and matching feedback counted 4/6 instead of 5 affirmative + 2 negative pairs; u26 L01 note referred to u25 in the future tense (*will meet* -> *met*); u29 `teach.no_need` glossed 1sg *بیایم* as *We*; u34 `teach.did_not_come` gave an inaccurate two-alef explanation and 2pl label; u38 `polite_request` described 2pl subjunctive *بگویین* after *می‌توانین* as an imperative.
- **Unwrapped Dari, punctuation, and Persian commas in English copy.** Across u22–u30 and u34–u38 overlays and practice feedback frames, bare Dari tokens and sentences inside English prose were wrapped in `*...*`, Persian commas (`،`) in English prose were replaced with ASCII commas, and double periods / trailing periods after `*...*` (`.*. `, `!*.`, `؟*.`) were removed (plus missing copula *است* restored in u37 `lesson03.order.001`).
- **Premature forward-lesson tokens and misleading pool items.** u28 L04 pools included untaught L05 tags (*خواهد*, *نخواهد*, *بارید*); u30 L02/L03/L05 pools included later-lesson tags up to L06; u22 light-verb stems, u23 dual-tense *می‌خورد*, u26 split-compound pieces (*میدان*, *هوایی*) and *پیدا*, u28 *نبارد* (misleading indicative English gloss), and u30 *بمانیم* (misleading *let's stay* gloss) were pruned from bare-word/matching pools or given accurate subjunctive English cues.
- **Multi-sentence phrase-slot items and false lesson attributions.** u23 L06, u25 L06, and u34–u36 Q&A phrase-slot items were replaced with single-sentence anchored frames; unit-wide and multi-lesson pools claiming *from the lesson on ...* were corrected to neutral unit-wide attribution.
- **Under-specified English cues and missing accepted answers.** Unlabelled 2sg templates in u23, u25, u29, u30, and u38 received `(informal)` cues; u23 removed unprompted *قبلاً* from primary frames; u22–u30 and u34–u38 overlays and practice `accepted_variants` were expanded with natural pro-drop, word-order, no-comma, *ناشتا* (u35), *آن را* (u37), and written+spoken Kabuli perfect (u25) variants.

Verification: `compile_content.py validate` (cumulative A2) and `compile_content.py compile` on all 31 paired `prs`/`en-prs` A2 files (0 errors), `compile_content.py practice-validate` (0 errors/warnings per unit), `_practice_unit_scope_check`, `_practice_slot_check`, `_fill_in_blank_ambiguity_check` (0 ambiguous), `_practice_content_integrity_check` Bug Class A (0 findings), and `check_dari_register.py --known-good` (526 files, 0 findings).
### 2026-12-06 — `en-nl` A2 units 81–85 and 87–93 fresh-context review (branch `content/review-nl-a2-81-85-87-93-20261206`)

Reviewed 12 grammar-led `en-nl` A2 units (36 files across `realizations/nl/a2_unit{81..85,87..93}_*.yaml`, `overlays/en-nl/a2_unit{81..85,87..93}.yaml`, and `practice/en-nl/a2_unit{81..85,87..93}.yaml`; units 86 and 94 were skipped because already covered on Draft PR #388). `de-nl` overlays, `introduced_tokens`, `pairs[].left`, and backfill scripts were left untouched, and `required_next_reviewer` fields plus prior review notes were preserved verbatim across all 36 files.

Defects found and fixed:

- **Practice pack dead/floor slots & POS mismatches (`u81`, `u84`, `u85`, `u87–93`):**
  - **u81:** `lesson01.order.004` was dead at unit scope (re-pointed to lesson 06 `'Lotte stelt een vraag.'`); narrowed `&broad_word` / `&match_word` to `[noun, verb, adverb]` to drop the duplicate `Scheidbaar`/`scheidbaar` and particle meta-tokens; fixed broken `listen_select` feedback printing Dutch after English framing.
  - **u84:** fixed 2 `DEAD` and 2 `FLOOR` failures via a clean 6-token `&unit_word` pool (dropping wrong-sense `eens` and `was`), switched `lesson03.order.002` to `experience_ooit_nooit`, and replaced ungrammatical `Ik spreek Belgisch` frame with `Het eten is {item}`.
  - **u85:** replaced dead adjective slot in `lesson03.order.003` with `earlier_event_vocabulary` adverb (`*al*` / `*eerder*`); dropped unbacked `particle` from `&unit_word` POS.
  - **u87–93:** narrowed `&unit_word` `part_of_speech` lists to match actually backfilled POS (`[noun, verb]` in `u90` and `u93`, `[noun, verb, adjective]` in `u88`, `[noun, verb, adjective, adverb]` in `u87`, `u89`, `u91`, `u92`), dropping unbacked `preposition`, `adjective`, or `adverb` filters.
- **Un-disambiguated practice `fill_in_blank` slots (`u81–84`):** added explicit `({hint})` `english_gloss` cues (for example on `lesson02.fill.003` in `u82`, `lesson05.fill.002` in `u83`, and `lesson04.fill.002` in `u84`) so free-text slots cannot accept un-cued ambiguous targets.
- **Instructional / malformed practice `feedback_frame` text (`u81–85`, `u87–93`):** replaced pre-answer instructional phrasing (such as `'Choose the English meaning of {item}.'` and `'Choose the meaning of the Dutch word you heard.'`) and unwrapped `{item}` placeholders across `choose.001`, `listen.001`, and `&translation_feedback` templates with post-answer feedback wrapping Dutch targets in `*{item}*`, and corrected `u82` `lesson03.match.002` verb-pool description where `logeren` appears alongside past forms.
- **Duplicate matching labels & wrong/incomplete notes or glosses (`u81–84`, `u90`):**
  - **u81:** fixed `pakken` `'grab'` gloss in `lesson01.teach.verbindingswoorden` and noted both participle word orders in `order_dat` feedback.
  - **u82:** removed premature *'t kofschip* forward reference in `lesson01.exercise05.choose_ending`.
  - **u83:** added missing *gebeurde* in `match_past` feedback.
  - **u84:** disambiguated 6 duplicate right-hand labels in `lesson03.exercise02.match_contrast` in the realization and mirrored them in the overlay.
  - **u90:** fixed `lesson02.exercise05.vul_moeten` feedback from `*Je zou water moeten drinken.*` to `*Je zou meer water moeten drinken.*`.
- **Positional distractor references (`u93`):** replaced all 5 positional distractor references (`"The last option..."`, `"The second option..."`) in `kies_werk`, `kies_douche`, `kies_ruim_op`, `kies_nadat_reis`, and `kies_regent` with the exact Dutch distractor clauses in `*...*`.
- **Comma-containing dictation orthography (`u83`, `u85`, `u89`, `u92`, `u93`):** migrated comma-containing `correct_response` dictations (`u83` lesson 05, `u85` `dictation_train`, `u89` `dictee_nee`, `u92` `dictation_tonight` / `dictation_tomorrow`, `u93` `dict_vertrekt` / `dict_ontbijt`) to `accepted_answers` accepting both comma and comma-free variants while preserving `orthography_strict: true`.
- **Missing accepted-answer variants (`u81–85`, `u87–93`):** expanded missing trailing periods matching `correct_option` and missing punctuation-free variants (notably `u90` L01–L06 and `schrijf_twee` 32 variants), comma-free subordinate and yes-no variants (`u85`, `u89`, `u91`, `u93` `write_twee` 32 variants), alternative pronoun/possessive forms (`zij`, `jou`, `jouw`, `jij`), fronted `alstublieft` word order (`u89`), fronted `In bed ligt Noor te lezen` (`u91`), and fronted `Vanavond werk ik...` (`u92`).
- **Inline Dutch `*...*` spans & writing instruction wording (`u81–85`, `u87–93`):** wrapped unwrapped inline Dutch words, conjunctions, verbs, and suffixes (`*-t*`, `*-en*`, `*u*`, `*omdat*`, `*want*`, `*dus*`, `*voordat*`, `*nadat*`, etc.) in `*...*` across teaching notes, exercise instructions, and feedback (while preserving lone-quote exceptions on L05–L06 reading/listening comprehension feedback and keeping `*dus ik ...*` free of trailing `*.` punctuation in `u92` `gn_dus`), and replaced meta wording (`numbered requirements`) in L04/L06 multi-sentence writing instructions across `u83` and `u87–93`.
- **Open native-review flag added (`u88`):** flagged `"Zondag weet ik het."` in lesson 05 reading for native pass alongside existing open native questions; all audio assets keep `status: pending_generation`.
### 2026-12-06 — `en-nl` A2 units 95–101 fresh-context review (branch `content/review-nl-a2-95-101-20261206`)

Reviewed 7 grammar-led `en-nl` A2 units (21 files across `realizations/nl/a2_unit{95..101}_*.yaml`, `overlays/en-nl/a2_unit{95..101}.yaml`, and `practice/en-nl/a2_unit{95..101}.yaml`). `de-nl` overlays, `introduced_tokens`, `pairs[].left`, `content_key`s, and backfill scripts were left untouched, and `required_next_reviewer` fields plus prior review notes were preserved verbatim across all 21 files.

Defects found and fixed:

- **Practice-pack wrong-sense homonyms, cross-unit tag bleed & unbacked POS filters (`u95–101`):**
  - Narrowed `&unit_word` `part_of_speech` lists to match backed unit lexemes (`[noun, verb, adjective]` in `u95` and `u101`; `[noun, verb, adverb]` in `u96`; `[noun, verb]` in `u97` and `u98`; `[noun, verb, adjective]` in `u99`; `[noun, adjective]` in `u100`).
  - **u99:** dropped unbacked `preposition` and excluded the mis-glossed grammar-card header adverb *Kort* (`'in short; briefly'`) from the 29-item clean pool; noted duplicate gloss `'most expensive'` on *duurst* and *duurste* for backfill follow-up.
  - **u100:** narrowed `&unit_word` and `tag_schema.agreement_tags.semantic` to `[clothes_colours_vocabulary]` (30 clean items at both unit and course scope, zero duplicates), excluding backfill homonyms/idioms (*Haar* `'Hair'` vs possessive `'Her'`, *leer* verb `'learn'` vs noun `'leather'`, *zit* idiomatic `'is full'`, *zacht* `'to put it mildly'`, duplicate *Is*/*is*, and 10 bare-vs-inflected duplicate-gloss adjective pairs).
  - **u98 & u101:** trimmed cross-unit `busy_morning_reading` / `past_habits_dialogue` tag bleed out of `tag_schema` and `&unit_word` (`u98`: 14 clean items; `u101`: 50 clean items, also dropping wrong-mood verb *kijk* `'look (with ik)'` used as an imperative in the dialogue); recorded backfill gloss mismatches for *vond* (`u98` `'thought; found (with je)'`), *vragen* (`u97` `'to ask for'`), *bakker* (`u101` `'the bakery'`), and *bloemetje* (`u101` `'the little flower'`).
  - Confirmed genuinely thin grammar-unit practice status on `u95` (6 lexeme templates -> 2/2/2 per tier) and `u97` (4 templates, 3 hostable lexemes -> 2/0/2; zero `DEAD`/`FLOOR`).
- **Wrong or overstated grammar notes, feedback, glosses & typos (`u96`, `u100`, `u101`):**
  - **u96:** fixed inverted word-order claim in `lesson01.teach.weten` note (`*Weet* is the form after u, je and jij` -> `*Weet* is the form used with *u*, *je* and *jij*`); fixed inaccurate `"same place"` claim in `lesson04.exercise03.koppel_beleefd` feedback (`"same topic"`).
  - **u100:** aligned `lesson04.teach.bezit` gloss count (`4` -> all `5` Dutch pronouns `my / your (stressed) / your / his / her`), replaced `"bag of leather"` and `"Greetings, Noor"` calques with natural English (`leather bag`, `Best wishes, Noor`), and fixed overstated zero-ending rule in `lesson03.exercise03.contrast` feedback to include singular *het*-words with no article.
  - **u101:** removed stray space before period (`cake .` -> `cake.`) in `lesson06.exercise05.antwoord_taart`.
- **Comma-containing dictation orthography (`u95`, `u99`, `u101`):** migrated comma-containing `correct_response` dictations (`u95` `dictation_regent`, `u99` `dictation_duurst` / `dictation_kiest`, `u101` `dictee_appels`) to `accepted_answers` accepting both comma and comma-free variants while preserving `orthography_strict: true`.
- **Missing accepted-answer variants (`u95`, `u97–101`):** expanded `u95` `write_plannen` from 25 to 50 unique entries plus missing no-period / `jij` variants; added numeric `om 9 uur` fronted-time variants on `u97` `respond_wat_zegt`; added no-period PP-extraposed variants (`translate_vrouw`, `translate_man_jas`) and lowercase *me* (`write_vrouw_belde`) on `u98`; completed `{comma, no-comma} x {period, no-period}` matrices and added `het meest interessante`/`interessantste`/`Die heeft de beste camera` variants on `u99` (`translate_meest_interessant` 10, `write_hotel_kiezen` 16, `antwoord_camera` 20, `translate_niet_zo_mooi` 20, `write_vergelijken` 8); added missing no-period (`rode_schoenen`, `tas_kwijt`) and comma-adjective variants (`tas_kwijt` 8) on `u100`; added no-period `Deze rozen neem ik` on `u101` `schrijf_drie`.
- **Practice feedback frames, inline Dutch `*...*` spans & writing cue wording (`u95–101`):** switched pre-answer `choose.001` / `listen.001` / `&translation_feedback` templates to post-answer phrasing wrapping `{item}` in `*{item}*`; wrapped bare Dutch words, articles (`*de*`-word / `*het*`-word), suffixes (`*-er*`, `*-st*`, `*-e*`), and example clauses in `*...*` (keeping sentence-final punctuation inside `*...*`); replaced meta wording in L04/L06 multi-sentence writing cues (`u95` `write_plannen`, `u96` `schrijf_twee`, `u97` `write_bericht`/`write_twee`, `u98` `write_telefoon`, `u99` `write_vergelijken`, `u100` `tas_kwijt`, `u101` `schrijf_drie`).
- **Open native-review flags recorded (`u98`, `u99`):** flagged `u98` lesson 05 reading opening `"ik ben mijn tas kwijt."` before `"Nu heb ik de tas weer."` alongside `de-nl` for tense review, and flagged `u99` `meer + long adjective` vs everyday NL synthetic `-er`/`-st` preference; all audio assets keep `status: pending_generation`.

### 2026-12-06 — `en-nl` A2 units 102–108 fresh-context review (branch `content/review-nl-a2-102-108-20261206`)

Scope: grammar-led `en-nl` A2 units 102–108 (21 files: 7 `realizations/nl`,
7 `overlays/en-nl`, 7 `practice/en-nl`, covering A2 units 102 through the A2
capstone unit 108). Realization text was verified for canon (Lotte/Omar/Noor,
informal *jij/je*, Omar's family facts in u105/u108), dialogue audio turn
alignment, and `introduced_tokens` with zero breaking target-text edits;
all 14 open native questions across units 102–108 were confirmed and recorded
in each unit's `review.notes`.

Defect classes fixed across the 7 units:
- **False or overstated teaching rules.** Unit 107 `gn_voltooid` falsely claimed
  *heb* + past participle is "(reading only)" and "you do not need to write it
  yet", contradicting `lesson05.exercise07.dictee_afslaan` where learners type
  it directly. Unit 108 `gn_regelmatig` falsely claimed regular *-de(n)* comes
  later (u108 is the A2 capstone; *-de(n)* was covered in u83), and
  `gn_deelwoorden` overstated that regular participles end in *-t* without
  noting *-d*.
- **English calque and meta-instruction phrasing.** Unit 103 used the Dutch
  calque `in the weekend` -> `at the weekend` in two places. Units 102, 103,
  104, and 106 tightened meta-instruction wording referencing "numbered
  requirements/items".
- **Untranslated inline target italics and punctuation.** Wrapped bare inline
  Dutch tokens (`*het*-word(s)`, `*de*-words`, `*niet*`, `*omdat*`, `*helaas*`,
  `*eten*`, `*kopen*`, `*heb ... gemaakt*`, etc.) across overlays u102–108, and
  removed stray trailing periods after italicized sentences (u102 `respond_booked`,
  u107 L41).
- **Missing accepted-answer variants and strict-comma dictations.** Added stressed
  pronoun variants (*jij* in u107 `schrijf_mee`, *zij* in u108 `schrijf_twee`),
  period-after-*graag* variants in u107 `vertaal_graag`, period variants in u107
  `vertaal_bedankt` and u104 `vertaal_boek`, *Morgen ga ik ze terugbrengen* in
  u104 `schrijf_twee`, and 6 question-mark-without-period variants in u105
  `write_two`. Migrated comma-containing dictations (`dictee_boek` u104,
  `dictee_ziek` u106, `dictee_afslaan` u107, `dictee_twee` u108) from
  `correct_response` to `accepted_answers` (accepting comma and comma-free
  forms with `orthography_strict: true`).
- **Practice-pack backfill bleed, wrong-sense glosses, and capitalized
  duplicates.** Narrowed `&unit_word` (`part_of_speech` + `include_tags`) in all
  7 `practice/en-nl` packs and aligned feedback frames (`*{item}*`):
  - u102: `[noun, adjective]` over 5 tags (24 unit / 31 course items), excluding
    wrong-person `ken`, wrong-sense `toch`, duplicate `heb/Heb`, and cross-unit
    bleed nouns/verbs.
  - u103: dropped `busy_morning_reading` (60+ bleed tokens); `[adjective, adverb]`
    over 4 tags (19 / 23 items), excluding `was`, `vervelen`, `hand`, `haast`.
  - u104: `[noun]` over 4 tags (13 / 24 items), dropping `er_plus_preposition`
    and `stressed_unstressed_object_pronouns` (wrong-sense `schrijven/schrijf`,
    `kijken`, `over`, duplicate `Bloemen`/`Heb`).
  - u105: dropped `posture_verbs_progressive`; `[noun, adjective, adverb]` over 3
    tags (9 / 13 items), excluding `bank` ("the bank"), `was` ("do the dishes"),
    `bent`, `doe`, `eten` ("to eat" vs noun), `zit`.
  - u106: `[noun, adjective]` over 3 tags (14 / 24 items), excluding `was`,
    `schrijven`, `kijken`, `bezoek`, `zal`, `blijven`, and capitalized duplicates.
  - u107: dropped `holiday_dialogue` (56 A2 bleed tokens) and `invitation_reading`
    (A1 `unit01–11` bleed + duplicates); `[noun]` over 4 tags (12 / 23 items).
  - u108: `[verb, adjective]` over 4 tags (12 / 24 items), excluding receptive
    pluperfect `hadden`, wrong-sense `bus`/`was`/`nam`, and duplicate `Daarna`.
  All underlying lexeme backfill defects were documented in `practice`
  `review.notes` (backfill scripts left untouched).
### 2026-12-06 — `en-nl` A2 units 78–80 fresh-context review (branch `content/review-nl-a2-78-80-20261206`)
Scope: `docs/content/realizations/nl/a2_unit{79_vakantieplannen,80_afspraak_verzetten}.yaml` (review metadata + native-pass question on u80 only; u78 realization was already `reviewed`, and no target text was edited because `de-nl` overlays depend on existing tokens), `docs/content/overlays/en-nl/a2_unit{78,79,80}.yaml`, and `docs/content/practice/en-nl/a2_unit{78,79,80}.yaml` (final 3 units completing 100% of `en-nl` A2).

Defect classes fixed (all had passed a green compile):
- **Wrong `course.description` metadata (overlays u79, u80).** Both overlays carried an A2 unit 78 boilerplate description claiming a "grammar-led block on talking about the past" instead of holiday plans (u79) and rearranging an appointment (u80).
- **Missing or wrong end punctuation and accepted variants (overlays u78–u80).** Added missing period variants for comma-free answers in u78 (`respond_didnt_work`, `respond_no_sport`); fixed `.` → `?` on Dutch questions and added stressed `jij`, *om*-less, and non-fronted clause variants in u79 (`translate_how_long`, `respond_later`, `write_plans`); fixed `.` → `?` on `translate_cancel`, `translate_tuesday`, and `write_move` (plus *mijn afspraak* and mixed-comma variants in `respond_friday_no`), added *mij*/*me* variants in `respond_suits`, *Ik zie u dan maandag* in `translate_see_you`, explicit `Use *want*.` constraint in `translate_other_appointment`, and migrated u80 `dictation_sorry` from a single comma-only `correct_response` to comma + comma-free `accepted_answers` with `orthography_strict: true`.
- **Under-qualified or misleading learner notes and bare inline tokens (overlays u78–u80).** Clarified Belgian *het kapsalon* vs standard Netherlandic *de kapsalon* in u80 `teach.kapsalon` (and flagged *het kapsalon* in u80 realization `review.notes` for the native-speaker pass without altering target text); wrapped bare inline Dutch tokens and grammar affixes (`*het*`, `*de*-word(s)`, `*het*-word`, `*-e*`, `*heb*/*ben*`, `*naar*`, `*Eerst*`, `*Volgende week*`, `*gaan*`, `*van plan zijn*`, `*Misschien*`, `*niet*`, `*Ik*`, `*u*`, `*kan*`) in asterisks across teach notes and exercise instructions.
- **Pre-answer imperative feedback and false practice grammar notes (overlays + practice u78–u80).** Converted "Match each item to its meaning." pre-answer imperatives on all 14 `matching_pairs` overlays (`u78` ×4, `u79` ×5, `u80` ×5) and on practice `matching_pairs` templates to post-answer confirmations; fixed false u78 `lesson02.choose.001` feedback (`*-t* or *-d*`, which omitted irregular strong participles in the pool) and aligned all practice `feedback_frame` strings to post-answer `*{item}*` phrasing.
- **Practice pool cross-unit leakage, overwritten tokens, and dead single-anchors (practice u78–u80: u78 `41` → `29`, u79 `37` → `22`, u80 `28` → `18`).** Narrowed recognition, matching, and bare-word production onto clean unit-scoped `&unit_word` / `&participle` / `&unit_match` pools hosted across all 6 lessons and all 3 tiers (`u78`: `&unit_word` 12 unit / 26 course + `&participle` 10 unit / 18 course; `u79`: `&unit_word` 7 unit / 18 course; `u80`: `&unit_word` 5 unit / 17 course + `&unit_match` 6 unit / 13 course); dropped `u79` `plan_infinitives` (leaked wrong-person *blijven*), re-anchored `u80` `lesson01.order.001` onto `verzet_single_annuleren` (`"Ik moet mijn afspraak {item}."`), and removed dead single-anchor templates whose shared tokens were claimed by later units.

Backfill follow-up (recorded in practice `review.notes`, `scripts/backfill_lexemes_en_nl.py` left untouched):
- **`UNIT_FILES_A2` lexicographical sort order bug.** `sorted(glob("a2_unit*_*.yaml"))` processes `a2_unit100..108` *before* `a2_unit78..80`, so shared tokens (*gegaan*, *gewandeld*, *gezien*, *gegeten*, *gedronken*, *geweest*, *gewerkt*, *brood*, *ouders*, *boeken*, *reizen*, *ga*, *afspraak*, *komen*, *maandag*, *om*, *uit*, *vrijdag*, *werken*, *ziek*, etc.) get stamped with later units' `lesson_content_key`s and glosses/POS (`boeken` = noun `'books'`, `blijven` = `'stay (with we)'`), zeroing unit-scoped candidates on single-anchor slots across `u78–u80`.

Native flags: 1 new (`het kapsalon` vs Netherlandic `de kapsalon` in u80, recorded in realization `review.notes`); existing `required_next_reviewer: owner_native_pass` preserved throughout.

Verification: `verify_nl_unit.py` (units 78, 79, 80 with `--de-nl`) passed with `en-nl-a2` and `de-nl-a2` validation rc=0 (0 errors, 16 pre-existing warnings; 0 unit 78–80 warnings), `practice-validate` rc=0 (0 errors, 0 warnings), `pus=[]`, `psc=[]`, `fib_err=[]`, `fib_man=0`, `bugA=[]`, and `learner_string_checks=[]`; `compile_content.py compile` on `en-nl-a2` rc=0; `_note_language_check.py` 0 hits (0 baselined, 0 new, 0 stale); `_answer_leakage_check.py` 0 hits (172 allowlisted); `check_lexeme_lengths.py` 194 sources, 0 problems; `pytest scripts/tests` ran across three sequential batches (214 + 28 + 17 = 259 passed, 0 failed; standalone `_dutch_leftover_check.py` omitted in favor of `test_dutch_leftover_check.py`).
### 2026-12-06 — `en-fa` A2 units 19 (practice) and 22–24 fresh-context review (branch `content/review-fa-a2-19-22-24-20261206`)
Scope: 10 files (`docs/content/practice/en-fa/a2_unit19.yaml` plus full
realization, overlay, and practice sets for units 22–24). Realization edits in
`docs/content/realizations/fa/` touch `review:` metadata and notes only (`status:
reviewed`, `required_next_reviewer: native_fa` preserved, target text and
`introduced_tokens` untouched) so all five sibling `*-fa-a2` manifests
(`es-fa-a2`, `it-fa-a2`, `nl-fa-a2`, `prs-fa-a2`, `ru-fa-a2`) remain valid.
Practice template counts: `u19 35→35`, `u22 33→28` (dropped `order.021/022`,
`fill.023/024`, `translate.030`), `u23 34→34`, `u24 30→29` (dropped
`translate.026`). All reviewed practice packs set `fresh_context: 'true'` and
preserve `required_next_reviewer: native_speaker_review`.

Defect classes fixed (all compiled prior to review):
- **Meta-grammar & card-header practice templates dropped.** Removed 4 u22
  templates drilling the meta-grammar sentence *نفی به فعل سبک می‌چسبه* with
  untaught terminology (*نفی*) plus card-header phrase-group translation items
  `u22 translate.030` and `u24 translate.026`.
- **Misleading feedback & pre-answer imperatives.** Rewrote `u19 choose.006/007/009`
  (vowel-initial *اومدم → نیومدم*, question-word *چیکار*, bare stem *رفت*) and
  all 6 `matching_pairs` pre-answer imperatives; fixed `u22 listen_problem`
  (referenced internal distractors) plus `choose.004/006`, `match.010`, and
  `fill.017`; fixed `u23 recognize_nima_habit` ("distractors"), `match_dialogue`
  ("clue"), `choose.003–005`, `match.011–013`, and `translate.028`; fixed `u24
  choose.002` (combined lesson 1–2 verb pools) and removed ASCII-only `*you*`
  emphasis in `u24 recognize_you`.
- **Dictation feedback & reversed chronology.** Updated dictation feedback in
  `u22 dictation_door_car`, `u23 dictation_yard`, and `u24 dictation_power` to
  confirm what the learner heard; dropped the chronologically reversed variant on
  `u22 order_called_started`.
- **Underdetermined `fill_in_blank` & narrow matching POS.** Disambiguated 8
  open-slot blanks with `english_gloss` `({hint})` cues (`u22 fill.017/020`,
  `u23 fill.020–023`, `u24 fill.016/017`); expanded `u23 match.013` `&id005`
  `part_of_speech` to `[noun, adverb]` so all six distinct pairs resolve.
- **Missing natural Persian variants & redundant variants.** Added symmetric
  *تو/توی* and verb-before-*به* variants in `u19 sentence.029/031/032/033`; added
  colloquial *کلیدمو* variants in `u22 write_problem_sequence` and required
  *امروز صبح* ('this morning') on `u22 sentence.031`; expanded pronoun, *به*, and
  spoken-ending variants in `u23` (8 overlay exercises + `sentence.032`) and
  removed duplicate `sentence.034` variant; expanded *به خونه*, *خونه*-order,
  *یه کتاب*, and *چه کار* variants across `u24` (`01.06/02.06/03.06/04.05/06.05`,
  `sentence.027/029`) and replaced duplicate/ZWNJ-redundant `sentence.030` variants.
- **Missing gloss & inline token wrapping.** Added missing `'that / when'` gloss
  for *که* in `u24 teach.incident_words`; wrapped bare Farsi tokens and `{item}`
  placeholders in `*...*` across `u22 teach.sequence`, exercise instructions, and
  practice feedback frames (`u19`, `u22–24`).

Native flags & backfill notes (`scripts/` untouched):
- Preserved all numbered `NATIVE QUESTIONS` and `NATIVE SPEAKER CHECK` items
  (`u19` 6 practice items; `u22` 3 realization + 4 practice; `u23` 3 realization +
  4 practice; `u24` 4 realization + 4 practice).
- Flagged `u22` `lesson03.teach.negative_place` grammar-note tokens
  `[می‌چسبه, فعل, سبک]` in `introduced_tokens` (left intact for sibling
  manifests, excluded from practice production/order/fill) alongside existing
  unit practice backfill notes on `روشن`/`نزدم`/`زدم`/`یادم`/`نوشتم`, `نه`/`می‌رفتم`/
  `می‌کردیم`/`داشتیم`/`توی`/`وقتی`/`اونا`, and `درست`/`داشتم`/`داشتی`/`صبر`/`شدن`.

Verification:
- Per-unit & sibling checks (`verify_fa_unit.py 19 --practice-only` and `22, 23,
  24 --siblings`): `en-fa-a2.txt` and all five sibling `*-fa-a2.txt` manifests
  passed (`rc=0`, 0 errors, 0 unit warnings, 15 pre-existing u09/u10 warnings);
  `practice-validate` passed (`rc=0`, 0 errors, 0 warnings across all 4 packs);
  `pus`/`psc`/`fib`/`bugA` and learner-string/script hygiene reported 0 hits;
  `compile_content.py compile` on `en-fa-a2.txt` to `/dev/null` exited `0`.
- `_note_language_check.py`: `0 hit(s), 0 baselined, 0 new, 0 stale` (`rc=0`).
- `_answer_leakage_check.py` (with `CSafeLoader`): `0 hit(s) (172 allowlisted)`
  (`fa-prs 738` and `prs-fa 386` shared-language excluded; `rc=0`).
- `check_lexeme_lengths.py` (with `CSafeLoader`): `194 backfill sources, 0 problems` (`rc=0`).
- `pytest scripts/tests` across 3 sequential batches: `214 + 28 + 17 = 259 passed`, `0 failed`.

### 2026-12-06 — `en-fa` A2 units 27–30 fresh-context review (branch `content/review-fa-a2-27-30-20261206`)
Scope: 12 files across 4 units (`u27 my_plans`, `u28 predictions_promises`, `u29 rules_permission`, `u30 ability_possibility` — realizations, `en-fa` overlays, `en-fa` practice packs). Target text and `introduced_tokens` in `docs/content/realizations/fa/` are unchanged (only `review.status: reviewed` and review notes updated; `required_next_reviewer: native_fa` and all 16 existing `NATIVE QUESTIONS` preserved verbatim). `required_next_reviewer: native_speaker_review` and `fresh_context: 'true'` are set on all 4 practice files.

Defect classes fixed:
- **Teaching gloss defects.** u28 trimmed 4 bloated multi-clause glosses (`promise_words`, `promise_verbs`, `message_words`, `bulletin_words`); u29 aligned `04.teach.night` gloss with its three Farsi phrases; u30 added the missing gloss for *نیاد* in `03.teach.late_rain`.
- **Duplicate accepted answer & punctuation hygiene.** u30 `06.05 respond_tomorrow` replaced duplicate *آره می‌تونم بیام ولی ممکنه دیر برسم* with mixed-comma *آره، می‌تونم بیام ولی ممکنه دیر برسم*; u30 `04.teach.reason_for_no` replaced trailing ellipsis `*...*.` with the concrete example `*نمی‌تونم بیام، چون جلسه دارم*`.
- **Practice `fill_in_blank` disambiguation & plural/variant alignment.** Added `({hint})` (`english_gloss`) and YAML list `part_of_speech` tags to all 14 `fill_in_blank` templates across u27 (4), u28 (2), u29 (3), and u30 (5); aligned plural `boxes` on u27 `lesson01.sentence.006` and `lesson02.sentence.005`; added the `(polite / plural)` cue on u29 `lesson05.sentence.005`; expanded `accepted_variants` across practice sentence translations (including taught *می‌باره* on u28 `lesson02.sentence.005`, *نباید شب* / *تو باشگاه* on u29, and optional *من* / *که* / comma-drop on u30); clarified word-order feedback on u27 `lesson03.order.006`, u28 `lesson01.order.003`, u29 `lesson02.order.003`, and u30 `lesson03.order.006` / `lesson04.order.009`.
- **Overlay accepted-answer coverage, dictation feedback & inline target-script formatting.** Expanded natural spoken variants across u27–u30 production items (optional *به*/*یه*/*که*/*من*, clause-split punctuation, fronted adverb/modal order); updated u27 `05.06`, u28 `05.06`, u29 `05.06`, and u30 `05.06` dictation feedback to display the full heard Farsi sentence in `*...*`; wrapped bare inline Farsi tokens and `{item}` placeholders in `*...*` across overlays and practice feedback frames.
- **Backfill follow-up notes recorded (no `scripts/` edits).** u28 (*بارید* past gloss, *کمکت* tagged `noun`, *آفتابیه* tagged `verb`); u29 (*بخوری* glossed `"(that) you drink"` vs *غذا بخوری* = eat food); u30 (*زدن* glossed `"to ring / to hit (as in 'to call')"` vs *گیتار زدن* = play guitar).

Verification: `compile_content.py validate` passes with `0 error(s), 15 warning(s)` (pre-existing u09/u10 example-sentence warnings only) across `en-fa-a2` and all 5 sibling overlays (`es-fa`, `it-fa`, `nl-fa`, `prs-fa`, `ru-fa`); `compile_content.py compile` on `en-fa-a2` exits 0; `practice-validate` on u27–u30 exits 0 with `0 error(s), 0 warning(s)` and clean `learner_string_and_hygiene`; `_note_language_check.py`: `0 hit(s), 0 baselined, 0 new, 0 stale`; `_answer_leakage_check.py`: `0 hit(s) (172 allowlisted)`; `check_lexeme_lengths.py`: `194 backfill sources, 0 problems`; `pytest` suites: `214 + 28 + 17 = 259 passed`.
### 2026-12-06 — `en-fa` A2 units 31–35 fresh-context review (branch `content/review-fa-a2-31-35-20261206`)
Scope: 15 files across 5 units (`u31 polite_requests`, `u32 giving_advice`, `u33 start_stop_try`, `u34 because_so`, `u35 before_after_when` — realizations, `en-fa` overlays, `en-fa` practice packs). Target text and `introduced_tokens` in `docs/content/realizations/fa/` are unchanged (only `review.status: reviewed` and review notes updated; `required_next_reviewer: native_fa` and all 19 existing `NATIVE QUESTIONS` preserved verbatim, plus a `native_fa` note on the literary lesson04 title in u33). `required_next_reviewer: native_speaker_review` and `fresh_context: 'true'` are set on all 5 practice files.

Defect classes fixed:
- **ASCII emphasis hygiene.** u31 overlay replaced all 8 ASCII-only starred spans (`*I*`/`*you*`) across notes and feedback with plain prose so `*...*` marks target Farsi exclusively.
- **Teaching gloss, example gloss, and dialogue translation defects.** u31 fixed 3 imperative glosses; u32 aligned `01.teach.advice_verbs`, `03.teach.negative_verbs`, `03.teach.must`, `05.teach.reading` (`four pieces of advice`), and `06.teach.turn01`–`turn06` with literal translations of the Farsi script; u33 added missing verb/noun glosses in `01.teach.time_words` and `02.teach.try_forget_words`, replaced structural formula glosses in `02.teach.subjunctive_shape` and `03.teach.noun_or_subjunctive` with actual lexical translations, and aligned `05.teach.reading_note` and `06.teach.turn01`; u34 fixed past-tense `Today there was traffic.` in `01.teach.reason_words` and replaced 3 structural glosses (`03.teach.clause_vs_noun`, `03.teach.one_connector`, `04.teach.answer_chon`) with translations of the displayed Farsi examples; u35 aligned `02.teach.cook_and_day_verbs` (`I went to bed early.`), `04.teach.when_words`, and `06.teach.dialogue_words`.
- **Practice `fill_in_blank` disambiguation & variant alignment.** Added `({hint})` (`english_gloss`) and YAML list `part_of_speech` tags to all 14 `fill_in_blank` templates across u31 (3), u32 (5), u33 (3), and u34 (3) (u35 has 0 `fill_in_blank` and 0 sentence translations); added `(polite)` cue to u31 `lesson03.sentence.007`; expanded `accepted_variants` on all 14 practice sentence translations across u31–u34; clarified word-order feedback on u35 `lesson02.order.003`.
- **Overlay accepted-answer coverage, dictation feedback & inline target-script formatting.** Expanded natural spoken, punctuation, mixed-comma, and explicit-pronoun (`من`) accepted answers across u31–u35 production items; updated u31 `05.06`, u32 `05.06`, u33 `05.06`, u34 `05.06`, and u35 `05.06` dictation feedback to display the full heard Farsi sentence in `*...*`; wrapped bare inline Farsi tokens and `{item}` placeholders in `*...*` across overlays and practice feedback frames.
- **Backfill follow-up notes recorded (no `scripts/` edits).** u31 (*بدید* `"give / let know (polite imperative)"`; *کمکم*/*کمکتون* tagged `noun`); u32 (*بده*/*خوبیه* tagged `adjective`; *فکر* `"thought (as in 'I think')"` paired with *خوبیه*); u33 (*بشم* `"as in 'that I pass'"`, *خاموش* `"of a light"`, *نزدی* `"you didn't hit; call (spoken)"`); u34 (*خواب* `"sleep (as in 'bedroom')"`); u35 (*می‌رسم* `"I'll arrive"`, *سبزی* `"herbs; greens"`).

Verification: `compile_content.py validate` passes with `0 error(s), 15 warning(s)` (pre-existing u09/u10 example-sentence warnings only) across `en-fa-a2` and all 5 sibling overlays (`es-fa`, `it-fa`, `nl-fa`, `prs-fa`, `ru-fa`); `compile_content.py compile` on `en-fa-a2` exits 0; `practice-validate` on u31–u35 exits 0 with `0 error(s), 0 warning(s)` and clean `learner_string_and_hygiene`; `_note_language_check.py`: `0 hit(s), 0 baselined, 0 new, 0 stale`; `_answer_leakage_check.py`: `0 hit(s) (172 allowlisted)`; `check_lexeme_lengths.py`: `194 backfill sources, 0 problems`; `pytest` suites: `214 + 13 + 9 + 6 + 17 = 259 passed`.

### 2026-12-06 — `en-fa` A2 units 36–40 fresh-context review (branch `content/review-fa-a2-36-40-20261206`)
Scope: 15 files across 5 units (`u36 in_order_to`, `u37 if_conditions`, `u38 indirect_questions`, `u39 pass_on_message`, `u40 the_one_that` — realizations, `en-fa` overlays, `en-fa` practice packs). `units:` target text and `introduced_tokens` in `docs/content/realizations/fa/` are unchanged across all 5 units (`review.status: reviewed`, `required_next_reviewer: native_fa`, and all 20 existing `NATIVE QUESTIONS` preserved verbatim, plus `native_fa` flags on `u36 lesson01.teach.travel_items` example 3 fragment, `u38` *بلیط* vs *بلیت* spelling, and `u39` *بهش*/*بهم* vs *براش*/*برام* with *داره*); in `u40`, `media_assets[3]` (`fa.a2.audio.the_one_that.dialogue.01`) was synced verbatim with `lesson06.teach.turn01`–`turn06` and its `voice_hint` corrected to `two_adults_neutral_casual` while keeping `status: pending_generation`. `required_next_reviewer: native_speaker_review` and `fresh_context: 'true'` are set on all 5 practice files.

Defect classes fixed:
- **Audio-script & voice-hint sync.** u40 `media_assets[3]` (`fa.a2.audio.the_one_that.dialogue.01`) omitted Nima/the clerk's final sentence (*کیفی که پیدا کرده سیاهه.*), appended an unscripted *نیما: ممنون!*, and used `voice_hint: three_adults_neutral_casual` despite having only two speakers (*نیما* and *کارمند*); synced script verbatim with `lesson06.teach.turn01`–`turn06` and set `voice_hint: two_adults_neutral_casual` (`status: pending_generation` unchanged).
- **Teaching gloss, example gloss, and dialogue translation defects.** u36 aligned 7 teaching/dialogue glosses (`01.teach.purpose_conjunctions`, `02.teach.tash_variants`, `02.teach.more_examples`, `02.teach.baraye_noun`, `03.teach.because_vs_to`, `04.teach.ask_answer_why`, `06.teach.turn01`) with the Farsi sentences; u37 aligned 5 vocabulary/phrase glosses (`01.teach.if_words`, `02.teach.if_verbs`, `03.teach.when_words`, `04.teach.policy_words`, `06.teach.turn01_words`); u38 aligned `03.teach.dont_know`, `04.teach.directions`, `04.teach.times_thanks` example gloss 2, and `06.teach.turn01`–`turn06`; u39 aligned `02.teach.request_verbs` and `06.teach.turn01` (`Nima, I have a message for you.`); u40 aligned `02.teach.rel_spelling` and `06.teach.turn06`.
- **Practice `fill_in_blank` disambiguation & variant alignment.** Added `({hint})` (`english_gloss`) and YAML list `part_of_speech` tags to all 19 `fill_in_blank` templates across u36 (2), u37 (6), u38 (5), u39 (3), and u40 (3); expanded `accepted_variants` across 17 of 19 sentence translations (u36: 2, u37: 6, u38: 5, u39: 2, u40: 2) and added register/demonstrative cues (`(friendly)`/`(polite)`/`(to a friend)`/`That very bag`) across u36, u38, u39, and u40; wrapped bare `{item}` and inline Farsi tokens in `*...*`.
- **Overlay accepted-answer coverage, dictation feedback & inline target-script formatting.** Expanded natural spoken, trailing-period, comma, *که*-drop, *اون*, and explicit-*من* accepted answers across u36–u40 production items; updated dictation feedback (`u36 05.07`, `u37 05.06`, `u38 05.06` instruction + feedback, `u39 05.06`, `u40 05.07`) to show the full heard Farsi sentence in `*...*`; wrapped bare inline Farsi tokens in instructions, notes, and feedback.
- **Backfill follow-up notes recorded (no `scripts/` edits).** u37 (*سرده*/*گرمه*/*بازه* tagged `verb`; *عوضش* tagged `noun`; *بیرون* glossed `"outside; out (as in 'to eat out')"`). u38 (*کجاست*/*چنده*/*اینجاست*/*اونجاست* tagged `verb`; *هشت* tagged `adjective`; *می‌دونید* glossed `"you all know (polite/plural, spoken)"`). u39 (*ماشینه* tagged `noun`; *می‌رسه* glossed `"he/she'll arrive"`; *می‌زنه* glossed `"he/she calls; hits (spoken)"`). u40 (*کرده* glossed `"has done (past perfect)"`; *پولی* glossed `"a wallet (before 'that')"`; *کیفش* glossed `"her bag"`; *گم* tagged `adjective`; `-ه` copula POS split across `verb` vs *کوچیکه* `adjective`).

Verification: `compile_content.py validate` passes with `0 error(s), 15 warning(s)` (pre-existing u09/u10 example-sentence warnings only) across `en-fa-a2` and all 5 sibling overlays (`es-fa`, `it-fa`, `nl-fa`, `prs-fa`, `ru-fa`); `compile_content.py compile` on `en-fa-a2` (`43` realizations, `43` overlays) exits 0; `practice-validate` on u36–u40 exits 0 with `0 error(s), 0 warning(s)` and clean `learner_string_and_hygiene`; `_note_language_check.py`: `0 hit(s), 0 baselined, 0 new, 0 stale`; `_answer_leakage_check.py`: `0 hit(s) (172 allowlisted)`; `check_lexeme_lengths.py`: `194 backfill sources, 0 problems`; `pytest` suites: `214 + 13 + 9 + 6 + 17 = 259 passed`.
### 2026-12-06 — `en-fa` A2 units 41–45 fresh-context review (branch `content/review-fa-a2-41-45-20261206`)
Scope: 15 files across 5 units (`u41 the_best`, `u42 describing_things`, `u43 this_that`, `u44 not_yet`, `u45 self_care` — realizations, `en-fa` overlays, `en-fa` practice packs). `units:` target text and `introduced_tokens` in `docs/content/realizations/fa/` are unchanged across all 5 units (`review.status: reviewed`, `required_next_reviewer: native_fa`, all 21 existing `NATIVE QUESTIONS` preserved verbatim, plus `native_fa` flag on `u44` *وقت دکتر اینجاست* in `lesson02.teach.words`); `media_assets[3].voice_hint` was corrected from `three_adults_neutral_casual` to `two_adults_neutral_casual` on `u41–u44` while keeping `text` and `status: pending_generation` unchanged (`u45` already uses `two_adults_neutral_casual`). `required_next_reviewer: native_speaker_review` and `fresh_context: 'true'` are set on all 5 practice files (10 existing practice `NATIVE QUESTIONS` preserved verbatim).

Defect classes fixed:
- **Audio voice-hint mismatch.** `u41–u44` `media_assets[3]` (`dialogue.01`) used `voice_hint: three_adults_neutral_casual` despite having only two speakers; updated to `two_adults_neutral_casual` with `text` and `status: pending_generation` unchanged.
- **Ungrammatical practice frame.** `u41 lesson02.order.005` used frame *این آپارتمان از اون {item}.*, which produced ungrammatical Farsi for non-comparative slots (*نزدیکه*/*قشنگه*/*بزرگ‌ترینه*); fixed to *این آپارتمان {item}.*.
- **Teaching gloss, reading translation, and model-order defects.** `u41` aligned `lesson02` title (`apartment`) and added missing *اون* gloss on `04.teach.asas`; `u43` fixed plural reading mistranslation on `05.teach.reading` (`but that one was expensive` -> `but those flowers were expensive` for *ولی اون گل‌ها گرون بود*); `u44` added missing `, table` gloss on `03.teach.hich_words` (matching *میز*); `u45` aligned `03.teach.body` gloss (`toothbrushing` -> `toothbrush`) and reordered `01.06 answer_feeling` `accepted_answers[0]` to *امروز حالم بده* so it matches `Model: *امروز حالم بده.*`.
- **Practice `fill_in_blank` disambiguation & variant alignment.** Added `({hint})` (`english_gloss`) and YAML-list `part_of_speech` tags to all 12 `fill_in_blank` templates across `u42` (4), `u43` (2), `u44` (3), and `u45` (3) (`u41` has 0); added `accepted_variants` across 9 of 12 sentence translations (`u42`: 3, `u43`: 2, `u44`: 2, `u45`: 2) and English register/pronoun cues on 4 (`u43 lesson03.sentence.005` `(polite)`, `u44 lesson02.sentence.008` `He/She`, `u45 lesson01.sentence.011` `(to a friend)`, `u45 lesson06.sentence.005` `Look after yourself. (to a friend)`); wrapped bare `{item}` and inline Farsi tokens in `*...*`.
- **Overlay accepted-answer coverage, dictation feedback & inline target-script formatting.** Replaced 3 ASCII italic `*-e*` spans (`u42` x2, `u43` x1) with `“-e”`; removed double punctuation (`*.`) on `u41 03.05` and `u43 05.05`; wrapped bare inline Farsi tokens in `u41 06.06`, `u42 03.03`, `u43 06.06`, `u44 04.01`/`04.02`, and `u45 01.teach.time`/`06.06`; standardized `05.07` dictation feedback across all 5 units (`You heard *...* — ...`); expanded trailing-period, punctuation, explicit-*من*, spoken *-ا*, present-perfect (*سفارش نداده‌م*), and word-order accepted answers across `u41–u45` production items.
- **Backfill follow-up notes recorded (no `scripts/` edits).** `u41` (copula-cliticized adjectives/nouns split across `verb` vs *بزرگه* `adjective`; *همه* tagged `noun`; `lesson05` reading gloss truncated at `"In my."`). `u42` (copula-cliticized forms tagged `verb`; *مال* tagged `noun`; *شلوار* gloss `"pants"` vs overlay `"trousers"`). `u43` (*سیب‌ها* gloss `"the apples (plural)"`; *شیرینی‌ها* `"sweets; pastries (plural)"` vs overlay `"pastry"`; *گل‌های* `"flowers of (linked form)"`). `u44` (*آماده‌ست* tagged `verb`; *خالی* gloss `"empty"` vs overlay `"free"`; *نمی‌کنه* `"he/she doesn't do; work (spoken)"`). `u45` (feeling contractions split across `verb` *خوشحالم*/*ناراحتم* vs `adjective` *خسته‌م*/*عصبانیم*/*نگرانم*; *ناراحتم* `"I'm sad (colloquial contraction)"` vs overlay `"I am upset"`).

Verification: `compile_content.py validate` passes with `0 error(s), 15 warning(s)` (pre-existing u09/u10 example-sentence warnings only) across `en-fa-a2` and all 5 sibling overlays (`es-fa`, `it-fa`, `nl-fa`, `prs-fa`, `ru-fa`); `compile_content.py compile` on `en-fa-a2` (`43` realizations, `43` overlays) exits 0; `practice-validate` on `u41–u45` exits 0 with `0 error(s), 0 warning(s)` and clean `learner_string_and_hygiene`; `_note_language_check.py`: `0 hit(s), 0 baselined, 0 new, 0 stale`; `_answer_leakage_check.py`: `0 hit(s) (172 allowlisted)`; `check_lexeme_lengths.py`: `194 backfill sources, 0 problems`; `pytest` `scripts/tests`: `214 + 13 + 9 + 6 + 17 = 259 passed`.

### 2026-12-06 — `en-fa` A2 units 46–51 fresh-context review (branch `content/review-fa-a2-46-51-20261206`)
Scope: 18 files across the final 6 `en-fa` A2 units (`u46 refer_back`, `u47 right_now`, `u48 message_to_friend`, `u49 invitations`, `u50 changing_arrangement`, `u51 short_story` — realizations, `en-fa` overlays, `en-fa` practice packs). All 6 realizations already use `voice_hint: two_adults_neutral_casual`, `status: pending_generation`, and verbatim `lesson06` dialogue/dictation script parity, so `units:`, `introduced_tokens`, and `media_assets` are untouched across all 6 realizations (only `review:` updated: `status: reviewed`, `required_next_reviewer: native_fa`, all 30 existing `NATIVE QUESTIONS` preserved verbatim, plus `native_fa` flags on `u46` `05.teach.words` example 5 missing *بهم* and `01.teach.you` *گرفتی* outside `target.text`, `u48` expanded vocabulary and objectless *دلتنگ بودم.*, `u49` expanded vocabulary and blank-only stem `___` on `03.09`, `u50` forward-referenced *نمی‌تونی* on `01.03` and polite *وقت دارید* on `04.01`, and `u51` colloquial contraction *نشده‌م* on `04.02`). `required_next_reviewer: native_speaker_review` and `fresh_context: 'true'` are set on all 6 practice files (all 12 existing practice `NATIVE QUESTIONS` preserved verbatim).

Defect classes fixed:
- **Practice tier deficit & wrong-topic feedback.** `u48` (`5 -> 9` live templates: 3 recognition / 3 structured / 3 production) added `en_fa_a2_unit48_lesson03_words` to `tag_schema`, widened `lesson02.choose.009` to `[noun, verb, adjective]`, added `lesson02.translate.002`, `lesson03.choose.001`, `lesson03.translate.002`, and `lesson04.choose.001`, and fixed `lesson02.match.009` copy-paste feedback (`"because and so"` -> `"informal message"`). `u49` (`6 -> 9` live templates: 3 recognition / 3 structured / 3 production) added `en_fa_a2_unit49_lesson03_words` to `tag_schema`, added `lesson03.choose.001`, `lesson03.translate.002`, and `lesson04.choose.001`, and fixed `lesson01.match.009` copy-paste feedback (`"because and so"` -> `"invitations"`). `u51` fixed `lesson01.match.004` feedback grammar (`"a short story lessons"` -> `"short story lessons"`).
- **Overlay teaching titles, glosses, and example-gloss alignment.** `u46` fixed `lesson03` title (`"for them"` -> `"for her"`) and restored missing `"I gave"` on `03.teach.actions` gloss (`"I gave, back, borrowed"` -> `"I gave, I gave back, I borrowed"`); `u47` aligned `03.teach.things` gloss (`"vacuuming (broom)"` -> `"sweeping (broom)"`); `u48` aligned `03.teach.feelings_and_memories` `example_gloss[2]` (`"I was missing you."` -> `"I was feeling homesick / missing someone."`), restored missing `"I'll see"` on `03.teach.plain_present` gloss, and cleaned `06.05` note wording.
- **Practice `fill_in_blank` disambiguation & variant alignment.** Added `({hint})` (`english_gloss`) and YAML-list `part_of_speech` tags across all 14 `fill_in_blank` templates (`u46`: 5, `u47`: 3, `u48`: 1, `u49`: 1, `u50`: 1, `u51`: 3); added `accepted_variants` across all 14 sentence translation templates (`u46`: 5, `u47`: 3, `u48`: 1, `u49`: 1, `u50`: 1, `u51`: 3) plus English register/context cues on `u46 lesson06.sentence.005` `(to a friend)` and `u47 lesson04.sentence.005` `(on the phone, to a friend)`; wrapped bare `{item}` and inline Farsi tokens in `*...*`.
- **Overlay inline target-script formatting, dictation feedback & accepted-answer punctuation.** Wrapped bare inline Farsi tokens in `*...*` across teaching titles, notes, and exercise instructions in all 6 units; standardized `lesson05` dictation feedback (`05.07` in `u46–u47`, `05.06` in `u48–u51`) to quote the heard Farsi sentence (`You heard *...* — ...`); prepended punctuated Model sentences and expanded trailing-period, question-mark, and spoken *ظرفا* variants across production items in `u46–u51`.
- **Backfill follow-up notes recorded (no `scripts/` edits).** `u46` (*قرض* gloss `"loan (as in 'to borrow')"` vs `lesson03.fill.004` `"I lent"`, *دادم* `"I gave; I lent (spoken)"`). `u47` (*کجایی* tagged `adverb` despite 2sg copula *-ی*; *شبه* and *خونه‌ایم* tagged `verb`; *می‌خونی* `"you study / you read (spoken)"`). `u48` (*ناراحت* `"sad"` vs overlay `"upset"`, *فعلا* `"for now"` vs overlay `"bye for now"`, *دلتنگ* `"homesick; longing (for someone)"`). `u49` (*فرصت* `"opportunity"` vs overlay `"time"` on `03.09`). `u50` (**critical homograph:** *قطعی* carries wrong gloss `"outage (in 'power outage')"` instead of `"confirmed / definite"` as in *قرارمون قطعی شد*; *گرفتارم*, *چهار*, and *شش* tagged `adjective`; *عقب* `"behind (as in 'to be delayed')"` vs overlay `"back / later"`). `u51` (*رسیدن* tagged `noun` `"arriving (infinitive)"` alongside verb-tagged 3pl past *خریدن*/*برگشتن*; *گرفتیم* `"we took / decided (past, as in 'we decided')"` vs `"we took (photos)"`; *می‌گرفتم* `"I used to buy; take (spoken)"` vs past progressive `"I was taking (photos)"`).

Verification: `compile_content.py validate` passes with `0 error(s), 15 warning(s)` (pre-existing u09/u10 example-sentence warnings only) across `en-fa-a2` and all 5 sibling overlays (`es-fa`, `it-fa`, `nl-fa`, `prs-fa`, `ru-fa`); `compile_content.py compile` on `en-fa-a2` (`43` realizations, `43` overlays) exits 0; `practice-validate` on `u46–u51` exits 0 with `0 error(s), 0 warning(s)` and clean `learner_string_and_hygiene`; `_note_language_check.py`: `0 hit(s), 0 baselined, 0 new, 0 stale`; `_answer_leakage_check.py`: `0 hit(s) (172 allowlisted)`; `check_lexeme_lengths.py`: `194 backfill sources, 0 problems`; `pytest` `scripts/tests`: `214 + 13 + 9 + 6 + 17 = 259 passed`.
### 2026-12-06 — en-nl B1 u12-15 review (fresh-context review; branch content/review-nl-b1-12-15-20261206)
Scope: 4 units (`b1_unit12_voorwaarden`, `b1_unit13_volgorde_van_gebeurtenissen`, `b1_unit14_doelen_en_bedoelingen`, `b1_unit15_advies_geven`) — 4 overlays (`overlays/en-nl/b1_unit12..15.yaml`), 4 practice packs (`practice/en-nl/b1_unit12..15.yaml`), and 1 realization (`realizations/nl/b1_unit13_volgorde_van_gebeurtenissen.yaml`, English comprehension questions only; all Dutch target text, tokens, and audio unchanged).

Defect classes fixed (all had passed a green compile):
- **Story / narrator contradiction (u13):** `lesson05` reading (`reading_mijn_dag_lezen`) is an unnamed first-person narrative ("Na mijn werk ga ik naar de sportschool") whose comprehension questions asked about "Lotte", contradicting `lesson04` where Lotte goes straight home after work. Changed "Lotte" to "the writer" in both realization and overlay `lesson05.exercise01..03`.
- **Broken or unidiomatic English glosses and distractors (u13, u14, u15):** `u13` `"go to my work"` -> `"go to work"`; `u14` `"in order (to) ..."` / `"in order (to) with"` -> `"to ... a house"` / `"to ... with my colleagues"`; `u15` `"(om ... te) more water"` -> `"to ... more water"` and vague distractor `"Ask Bakker."` -> `"Ask Mr Bakker."`.
- **Raw backfill tap-to-gloss artifacts in lesson 5 readings (u12–u15):** Cleaned multi-sense, conjugation-annotated, and article-prefixed glosses (`a; an`, `the; it`, `toward; to`, `(with ik)`, `the goal; the aim`, etc.) to concise contextual English while maintaining 100% token coverage (`u12` 26/26, `u13` 23/23, `u14` 27/27, `u15` 28/28).
- **Missing natural Dutch accepted_answers (u12–u15):** Added grammatical variants across translation, speaking, and writing tasks (e.g., `dan`-resumption and `zal`/`ga` futures in `u12`; `het werk`, `heb gegeten`, `totdat` in `u13`; `sparen kan`, `spreken`, `iedere maand`, `om ... te` after `hoop`, `2 jaar` in `u14`; `je/jij/u kunt/kan`, `je/jou/u aanraden`, `dat Sara niet`, `vraagt u`, `Goed idee` in `u15`).
- **Feedback punctuation (u12–u15):** Removed stray sentence-final periods before lowercase `means` across statement feedback lines (`u12`–`u14` 20 lines each, `u15` 13 lines) and added missing periods on `u15` `04.04`.
- **Practice pack POS coverage, unused tags, and generic feedback (u12–u15):** Added `particle` across single-slot templates in `u12` (`Als`/`Zodra`/`tenzij`) and `u14` (`zodat`), plus `particle` + `preposition` across all 19 templates in `u13` (`Voordat`/`Nadat`/`tot`); removed unused `b1_unit_review` from `tag_schema` and all 44 slot lists in `u12`, `u14`, and `u15` (retained in `u13` for `volgorde`); replaced generic feedback frames with unit-topic wording across all 4 packs.

Follow-up outside scope (recorded in review notes; `scripts/` untouched):
- `u14` realization `lesson06.exercise06.write_review` repeats `"Ik spaar om een huis te kopen"` instead of `"Dat is mijn doel"` (flagged for native pass).
- Backfill lexeme polish candidates in `scripts/backfill_lexemes_en_nl.py`: capitalized sentence-initial tokens (`Als`/`Zodra`/`Ga`/`Goed`/`Voordat`/`Waarom`/`Mijn`/`Over`/`Je`/`Zij`), case-only duplicate `Voordat`/`voordat` (`u13`), article-prefixed glosses (`trein`, `sportschool`, `volgorde`, `doel`), numerals tagged `noun` (`zeven`, `half`, `twee`), separable verbs missing particles (`raad`/`raadt`), and multi-sense `Over`/`Goed`/`slecht`.

Verification: `compile_content.py validate` and `compile` on `en-nl-b1` pass (`0 error(s), 1 warning(s)` pre-existing `b1_unit10` only); `practice-validate` on `b1_unit12..15` (`0 error(s), 0 warning(s)`); unit-scope, slot, and fill-in-blank checks clean; `_note_language_check.py` `0 hit(s)`; `_answer_leakage_check.py` `0 hit(s) (172 allowlisted)`; `check_lexeme_lengths.py` `194 backfill sources, 0 problems`; `pytest scripts/tests` `214 + 13 + 9 + 6 + 17 = 259 passed`.
### 2026-12-06 — en-nl B1 u16-19 review (fresh-context review; branch content/review-nl-b1-16-19-20261206)
Scope: 4 units (`b1_unit16_een_klacht_indienen`, `b1_unit17_spijt_en_wensen`, `b1_unit18_plannen_en_voorspellingen`, `b1_unit19_samenvatten_en_navertellen`) — 4 overlays (`overlays/en-nl/b1_unit16..19.yaml`), 4 practice packs (`practice/en-nl/b1_unit16..19.yaml`), and 3 realizations (`realizations/nl/b1_unit17..19_*.yaml`, English reading-comprehension questions only; all Dutch target text, tokens, and audio unchanged). Completes fresh-context review of `en-nl` B1 (`u12–u19` across PRs #401 and #402).

Defect classes fixed (all had passed a green compile):
- **Unnamed first-person narrator misattributed to "Lotte" (u17, u18, u19):** Lesson 5 readings in `u17` (`reading_een_spijtig_weekend_lezen`), `u18` (`reading_plannen_lezen`), and `u19` (`reading_korte_samenvatting_lezen`) are unnamed first-person passages whose comprehension questions asked about "Lotte". Updated both realizations and overlays (`u17` `05.01–03` and `u18` `05.02–03` to `"the writer"` / `"their"` / `"they"` / `"them"`; `u19` `05.03` to `"the narrator"` to avoid collision with `de schrijver` = `"the writer"` inside the passage). `u16` signs `"Met vriendelijke groet, Lotte"` so its realization remained untouched.
- **Untranslated Dutch speaker label, answer-choice giveaways, and imprecise meanings (u16, u17, u18, u19):** Translated `"Verkoper:"` -> `"Employee:"` in `u16` `lesson04` dialogue lines; fixed plural giveaway on `u18` `05.04.recognize_veranderingen` (`"changes"` vs singular distractors -> `["wishes", "choices", "reasons"]`); tightened `u17` `01.01.recognize_moeten` (`"should have; must"` -> `"must; have to"`); changed `"What does this word mean?"` -> `"What does this phrase mean?"` for multi-word items (`nog niet`, `Had ik maar`, `van plan`, `Kort gezegd`).
- **Raw backfill tap-to-gloss artifacts in lesson 5 readings (u16–u19):** Replaced multi-sense, conjugation-annotated, and article-prefixed glosses (`the problem`, `the plan`, `the life`, `the item; article`, `the author`, `is` for auxiliary `has`, `nog` `"still; else"`, etc.) with concise contextual English while preserving 100% token coverage (`u16` 30/30, `u17` 24/24, `u18` 26/26, `u19` 26/26).
- **Missing natural Dutch accepted_answers (u16–u19):** Added grammatical variants across translation, speaking, and writing tasks (`binnen`/`bezorgd`, `kan`/`kun je`/`u`, `Het spijt mij`/`Sorry`, `van je`, `Goede oplossing` in `u16`; `Het spijt mij`/`Sorry`, `uitrusten`, `vrijgenomen` in `u17`; `om`-omission after `van plan`, `drukker zal zijn`, `rustiger gaat worden`/`zal zijn`, `echt zal gaan` in `u18`; `wij`-variants, `groenten zijn`/`de auteur`, `Dank u wel`, `Ik vind dat het een nuttig artikel is` in `u19`).
- **Feedback and grammar-note punctuation (u16–u19):** Removed stray periods before lowercase `means` (`u16` 13 lines, `u17` 14 lines, `u18` 20 lines, `u19` 20 lines), removed stray period after `!*` in `u17` `02.teach.grammar_had_ik_maar`, and added missing punctuation on `u16`/`u18`/`u19` `04.04` feedback and `u17` `04.04` instruction/feedback.
- **Practice pack review and generic feedback (u16–u19):** Retained `b1_unit_review` in all 4 packs (required for `oplossing`, `wens`/`mooie`, `voorspelling`/`slimme`, `samenvatting`), kept single-slot POS at `[noun, verb, adjective, adverb]` to avoid wrong-sense backfill prepositions/particles (`Met`, `over`, `of`, `om`), and replaced generic feedback frames with unit-topic wording across all 4 packs.

Follow-up outside scope (recorded in review notes; `scripts/` untouched):
- Backfill lexeme polish candidates in `scripts/backfill_lexemes_en_nl.py`: `in_de_winkel` semantic-tag overlap across units (`u16`), wrong-sense prepositions/particles (`Met` `'This is'`, `over` `'past; after; in...'`, `of` `'or'`, `om` `'at (a time); around'`), article-prefixed glosses (`probleem`, `jas`, `weekend`, `trein`, `stad`, `plan`, `leven`, `schrijver`), case-only duplicate `Kort`/`kort` (`u19`), `Maakt` without `uit`, `Verkoper` `'seller'`, and capitalized sentence-initial tokens.

Verification: `compile_content.py validate` and `compile` on `en-nl-b1` pass (`0 error(s), 1 warning(s)` pre-existing `b1_unit10` only); `practice-validate` on `b1_unit16..19` (`0 error(s), 0 warning(s)`); unit-scope, slot, and fill-in-blank checks clean; `_note_language_check.py` `0 hit(s)`; `_answer_leakage_check.py` `0 hit(s) (172 allowlisted)`; `check_lexeme_lengths.py` `194 backfill sources, 0 problems`; `pytest scripts/tests` `214 + 13 + 9 + 6 + 17 = 259 passed`.
### 2026-12-06 — en-fa C1 u01-04 review (fresh-context review; branch content/review-fa-c1-01-04-20261206)
Scope: 4 units (`c1_unit01_sakhtar_goftar`, `c1_unit02_manaye_zemni`, `c1_unit03_lahn_va_sathe_zaban`, `c1_unit04_paziresh_va_pasokh`) — 4 realizations (`realizations/fa/c1_unit01..04_*.yaml`, English translations and punctuation only; all Persian `target.text`, `tested_text`, `word_bank`, `introduced_tokens`, `pairs[*].left`, and lesson titles unchanged), 4 overlays (`overlays/en-fa/c1_unit01..04.yaml`), and 4 practice packs (`practice/en-fa/c1_unit01..04.yaml`).

Defect classes fixed (all had passed a green compile):
- **Leaked internal spine IDs and Persian-only overlay lesson titles (u01–04):** Replaced `Targets universal.c1.*` unit descriptions with learner-facing English and translated all 24 Persian-only overlay lesson titles (`lesson01..06` across `u01..04`) into English.
- **Wrong-lesson duplicate `word_order` templates in practice packs (u03, u04):** Fixed `practice.en-fa.fa.c1.unit03.lesson02.order.002` (drilled `lesson03`'s sentence inside `lesson02`, duplicating `lesson03.order.002` -> now drills `lesson02`'s diplomatic model with `w_روز`) and `practice.en-fa.fa.c1.unit04.lesson01.order.003` (drilled `lesson04`'s sentence inside `lesson01`, duplicating `lesson04.order.002` -> now drills `lesson01`'s concession model with `w_درست`).
- **Calqued/imprecise English glosses and hidden writing cues (u01–04):** Synced realization and overlay translations: `u01` Move 02 `"On the one hand, ... and on the other hand, ..."`, Move 03 `"short digression"` / `"short aside"`, Move 04 `"returning to the topic"`, Move 05 `"clarifies"`; `u02` Move 02 explicit `"of the speech"` (`زمینه سخن`), Move 03 hidden subject `"When he says"` -> `"When Nima says"` so learners can supply `نیما`, Move 05 `"speaker's opinion"` (`نظر گوینده`); `u03` Move 01 explicit `"will be sent"` (`ارسال می‌شود`), Move 02 explicit `"of our need"` (`نیاز ما`); `u04` Move 02 explicit `"give an accurate picture of"` (`تصویر درستی ... نمی‌دهد`), Move 05 explicit `", but she implements it in stages"` (`اما ... اجرا می‌کند`).
- **Missing trailing `?` on `lesson06.exercise01.recognize` (u01–04):** Replaced trailing `.` with `?` in both realizations and overlays across all 4 units.
- **Boilerplate `teach.model` notes and misattributed practice `feedback_frame`s (u01–04):** Replaced all 24 boilerplate `"This is the exact model sentence for the lesson."` notes with Persian C1 discourse, pragmatic, register, and argumentation guidance; replaced all 40 unit-wide choose/translate practice `feedback_frame`s (which misattributed pooled words to raw Persian lesson titles), all 20 matching-pairs frames, and all 8 `word_order` frames with accurate unit-topic English feedback.
- **Missing accepted Persian writing/speaking variants (u01–04):** Added orthographic and grammatical variants across `exercise04.write` and `lesson06.exercise05.speak` — plain-alef hamza forms (`تاخیر`, `متاسفیم` in `u03`, `u04`, because Persian grading only auto-folds hamza for `ar`), `ارایه` (`u01`), explicit ezafe (`تجربه‌ی`/`تجربه قبلی`, `زمینه‌ی`/`زمینهٔ سخن`, `هزینه‌ی`/`هزینهٔ اولیه`, `هزینه‌ی`/`هزینهٔ بیشتری`), optional `که` after `می‌گوید` (`u02`), spaced compounds (`بلند مدت`, `براساس`), word-order variants (`با کمی تأخیر`, `درست است که در ابتدا طرح`), and inanimate-plural verb agreement (`نشان می‌دهند`, `نکات`).

Follow-up outside scope (`scripts/` untouched; native review flags recorded in unit headers):
- Backfill lexeme polish candidates in `scripts/backfill_lexemes_en_fa.py`: adjectives/comparatives tagged `noun` (`کامل`, `عملی`, `قبلی`, `روشن`, `راضی`, `ساده`, `رسمی`, `محدود`, `مخالف`, `درست`, `بیشتری`), semantic-tag misfits (`دفتر` `opinion_word`, `بار` `sport_question_word`), and multi-sense glosses (`عکس` `'photo; the opposite'`, `وقت` `'appointment; time slot; time (in general)'`).
- Native flags recorded in YAML review headers: `تجربه‌ای قبلی` vs `یک تجربه قبلی` and `ارائه`/`ارایه` (`u01`); literary `زمینه سخن` and optional `که` (`u02`); `کمی با تأخیر` vs `با کمی تأخیر` and tanvin on `تقریباً`/`واقعاً` (`u03`); singular `نشان می‌دهد` with `اعداد` and `بلندمدت` vs `بلند مدت` (`u04`).

Verification: `compile_content.py validate` and `compile` on `en-fa-c1` pass (`0 error(s), 0 warning(s)`); `practice-validate` on `c1_unit01..04` (`0 error(s), 0 warning(s)`); `_note_language_check.py` `0 hit(s), 0 baselined, 0 new, 0 stale`; `_answer_leakage_check.py` (with `CSafeLoader`) `0 hit(s) (172 allowlisted)` (plus `fa-prs` `738` and `prs-fa` `386` shared-language items not counted); `en-fa` unit-scope, slot, and fill-in-blank checks (`backfill_lexemes.iter_specs()`, 6818 specs) report `pus_dead=[]`, `pus_other=0`, `psc=0`, `fib_amb=0`, `fib_multi=0` on `c1_unit01..04` (repo-wide `_practice_unit_scope_check.py` exit `1` comes solely from pre-existing dead templates on untouched packs, including untouched `en-fa` `a2_unit23.yaml` and `a2_unit26.yaml` on `origin/fix/wsl-handover-followups`); `check_lexeme_lengths.py` (with `CSafeLoader`) `194 backfill sources, 0 problems`; `pytest -q scripts/tests/test_compile_content.py scripts/tests/test_practice_unit_scope_check.py scripts/tests/test_practice_slot_check.py scripts/tests/test_fill_in_blank_ambiguity_check.py scripts/tests/test_target_name_check.py` `85 passed in 436.74s`.

### 2026-12-06 — en-fa C1 u05-08 review (fresh-context review; branch content/review-fa-c1-05-08-20261206)
Scope: 4 units (`c1_unit05_agar_chenin_bud`, `c1_unit06_zaban_kenayei`, `c1_unit07_miyanjigari_manabe`, `c1_unit08_eqna_va_balaghat`) completing `en-fa` C1 (`u01–08`) — 4 realizations (`realizations/fa/c1_unit05..08_*.yaml`, English translations and punctuation only; all Persian `target.text`, `tested_text`, `word_bank`, `introduced_tokens`, `pairs[*].left`, and lesson titles unchanged), 4 overlays (`overlays/en-fa/c1_unit05..08.yaml`), and 4 practice packs (`practice/en-fa/c1_unit05..08.yaml`).

Defect classes fixed (all had passed a green compile):
- **Leaked internal spine IDs and Persian-only overlay lesson titles (u05–08):** Replaced `Targets universal.c1.*` unit descriptions with learner-facing English and translated all 24 Persian-only overlay lesson titles (`lesson01..06` across `u05–08`) into English.
- **Wrong-lesson sentence templates in practice packs (u05, u07):** Fixed 6 wrong-lesson templates: `u05` (`lesson01.order.003` -> Lesson 01 with `w_درخواست`, `lesson01.fill.004` -> Lesson 01 with `w_زودتر`, `lesson02.fill.003` -> Lesson 02 with `w_امروز`) and `u07` (`lesson01.order.003` -> Lesson 01 with `w_اول`, `lesson01.translate.005` -> Lesson 01 with `w_اول`, `lesson04.fill.003` -> Lesson 04 with `w_دارند`).
- **Wrong-homograph lexeme tag in practice pool (u06):** Removed `w_سبک` from `tag_schema` and all unit-wide slots in `practice/en-fa/c1_unit06.yaml` (`19 -> 18` pool lexemes) because backfill maps `سبک` to *sabok* `'light (as in a light verb)'` rather than the lesson's noun *sabk* `'style'` in *اثر سبک*.
- **Transliteration leak, person mismatch, hidden writing cues, missing `?`, and English accuracy (u05–08):** `u05` Move 01 (`early` -> `earlier`) and Move 05 (`a clear present result` -> `a clear result today`); `u06` Move 04 removed transliteration leak and person mismatch (`'In this case we say "we take a decision", not "we do a decision"'`); `u07` Move 03 aligned with indefinite relative clause (`to a manager who is not a specialist`) and Move 04 aligned with *هر دو منبع* (`Both sources agree on the improvement in quality`); `u08` Move 01 restored missing `?` on rhetorical question across notes, cards, pairs, and write item, Move 04 revealed hidden `'Dear'` (`Dear colleagues,`), and Move 05 restored `'and then'` (`calmly and then`); added missing trailing `?` on `lesson06.exercise01.recognize` across all 4 units.
- **Boilerplate `teach.model` notes and misattributed practice `feedback_frame`s (u05–08):** Replaced all 24 boilerplate `"This is the exact model sentence for the lesson."` notes with Persian C1 discourse, counterfactual, idiom, mediation, and rhetorical guidance; replaced all 34 unit-wide choose/translate frames (`u05` 5, `u06` 12, `u07` 5, `u08` 12), all 14 `matching_pairs` frames (`u05` 1, `u06` 6, `u07` 1, `u08` 6), and all 21 sentence-template frames (`u05` 7, `u06` 4, `u07` 8, `u08` 2; also fixed missing period on `u06` `lesson02.order.002`).
- **Missing accepted Persian writing/speaking variants (u05–08):** Added fronted `زودتر`, everyday `بود` alongside `می‌بود`, plain-alef `تاسف`, explicit subject `ما`, and explicit ezafe (`u05`); mixed ZWNJ, `دست‌به‌دست`, optional `که`, `موئی`, comma variants, fronted `بدون اغراق`, and `قویتر` (`u06`); optional `که`, simple past `صرفه‌جویی کرد`, fronted `برای مدیری ...`, `دو منبع`, `سر`, `با هم`-omission, and explicit ezafe (`u07`); `آیا`-less rhetorical question, `ما`/ezafe/`یک پیگیری`, tanvin `واقعاً`, word-order and punctuation variants (`u08`).

Follow-up outside scope (`scripts/` untouched; native review flags recorded in unit headers):
- Backfill lexeme polish candidates in `scripts/backfill_lexemes_en_fa.py`: `ممکن`, `دیگری`, `بدون`, `طبیعی`, `همه`, `دارند`, `آرام`, `بالا`, `دقیق` tagged `noun`; `اول` tagged `adverb`; `افتاده` carrying `reported_speech_verb` and `'has fallen / has been (as in \'has been delayed\')'`; `امروز` carrying `weather_time_word`; `دوم` carrying `purpose_goal_word`; `سبک` mapped to *sabok* `'light (as in a light verb)'` instead of *sabk* `'style'`.
- Native flags recorded in YAML review headers: `می‌بود` vs `بود` and `تأسف می‌خورد` vs `متأسف است` (`u05`); `دست به دست هم داده‌اند` vs `دست‌به‌دست` and `مویی` vs `موئی` (`u06`); `صرفه‌جویی کرده است` vs `صرفه‌جویی کرد` and `بر سر` vs `سر` (`u07`); `واقعا` vs `واقعاً` and optional `آیا` (`u08`).

Verification: `compile_content.py validate` and `compile` on `en-fa-c1` pass (`0 error(s), 0 warning(s)`); `practice-validate` on `c1_unit05..08` (`0 error(s), 0 warning(s)`); `_note_language_check.py` `0 hit(s), 0 baselined, 0 new, 0 stale`; `_answer_leakage_check.py` (with `CSafeLoader`) `0 hit(s) (172 allowlisted)` (plus `fa-prs` `738` and `prs-fa` `386` shared-language items not counted); `en-fa` full practice scan (`backfill_lexemes.iter_specs()`, 6818 specs) reports `pus=0`, `psc=0`, `fib=(0,0)` on `c1_unit01..08` (pre-existing `pus` hits remain only on untouched `a1_unit01`, `a1_unit04`, `a2_unit23`, `a2_unit26`, `a2_unit48`, and `a2_unit49`); `check_lexeme_lengths.py` (with `CSafeLoader`) `194 backfill sources, 0 problems`; `pytest -q scripts/tests/test_compile_content.py scripts/tests/test_practice_unit_scope_check.py scripts/tests/test_practice_slot_check.py scripts/tests/test_fill_in_blank_ambiguity_check.py scripts/tests/test_target_name_check.py` `85 passed in 434.70s`.
### 2026-12-06 — en-fa B2 practice u01-08 review (fresh-context review; branch content/review-fa-b2-practice-01-08-20261206)
Scope: all 8 `en-fa` B2 practice packs (`practice/en-fa/b2_unit01..08.yaml`, 14 templates each = 112 templates total), paired with `realizations/fa/b2_unit01..08_*.yaml` and `overlays/en-fa/b2_unit01..08.yaml` (already reviewed `2026-10-20` and untouched).

Defect classes fixed (all had passed `practice-validate`):
- **Post-review drift between `2026-10-19` packs and `2026-10-20` reviewed realizations/overlays (`u02`, `u07`, `u08`):** `u02` `lesson03.order.003` calqued English `'The water may be weak tonight.'` -> `'The water pressure may be low tonight.'`; `u07` `lesson02.order.002` stale `'The deposit amount is very high.'` -> `'The advance payment is very high.'` (*پیش‌پرداخت* is advance payment, not deposit *ودیعه/رهن*); `u08` `lesson02.order.002` stale frame & English `این توضیح از جمله قبلی {item} است.` (`'previous sentence'`) -> `این توضیح از توضیح قبلی {item} است.` (`'previous explanation'`).
- **Instruction-voiced and boilerplate `feedback_frame`s across all 112 templates (`u01–08`):** Replaced all 24 `multiple_choice` (`'{item} is a <pos> from the <topic> unit.'`), 16 `matching_pairs` (`'Each Persian ... pairs with its English meaning from the <topic> unit.'`), and 24 `translation` (`'The Persian word is {item}.'`) instruction-voiced frames with learner-facing feedback; replaced all 48 repetitive `"Note the verb-final order of the Persian clause."` endings on `word_order` templates with sentence-specific B2 Persian grammar and usage guidance (`چون` + `باید` subjunctive, ezafe chains, comparatives, `از بس که`, `ممکن است` / `به شرطی که` / `اگر` subjunctives, past perfect / past progressive, register contrast, passive, impersonal `نمی‌شود ... گرفت`), and normalized curly apostrophes (`’`) in `u01`, `u05`, `u07`, `u08` to straight ASCII (`'`).

Follow-up outside scope (`scripts/backfill_lexemes.py` untouched):
- Cross-unit `SCOPE_DIFF` candidates in Endless Practice: `بماند` (`unit03` provenance carrying `b2u02_core` after `قطع بماند` -> `قطع باشد` in `u02`) and `خواندن` (`unit01` provenance carrying `b2u08_core`).
- Wrong-lesson / POS / gloss drift: `استفاده` (`u01` `lesson02` provenance carrying `b2u01_vert_l1`), `پراستفاده` tagged `noun` outside `b2u01_core` (`u01`), stale `پیش‌پرداخت` gloss `'deposit; down payment'` (fixed in `u07` overlay to `'advance payment'`), narrow `کلید` gloss `'key'` (widened in `u04` overlay to `'key / switch'`), and compound-verb fragments in core pools (`نادیده`, `عوض`, `منتشر`, `نصب`, `جابه‌جا`, `تحویل`, `اعلام`, `تعمیم`, `قبول`, `اشاره`).

Verification: `compile_content.py practice-validate` on `b2_unit01..08.yaml` passes (`0 error(s), 0 warning(s)`); `_note_language_check.py` `0 hit(s), 0 baselined, 0 new, 0 stale`; `_answer_leakage_check.py` (with `CSafeLoader`) `0 hit(s) (172 allowlisted)` (plus `fa-prs` `738` and `prs-fa` `386` shared-language items not counted); `en-fa` full practice scan (`backfill_lexemes.iter_specs()`, 6817 specs) reports `pus=0`, `psc=0`, `fib=(0,0)` on `b2_unit01..08` (pre-existing `pus` hits remain only on untouched `a1_unit01`, `a1_unit04`, `a2_unit23`, `a2_unit26`, `a2_unit48`, and `a2_unit49`); `check_lexeme_lengths.py` (with `CSafeLoader`) `194 backfill sources, 0 problems`; `pytest -q scripts/tests/test_compile_content.py scripts/tests/test_practice_unit_scope_check.py scripts/tests/test_practice_slot_check.py scripts/tests/test_fill_in_blank_ambiguity_check.py scripts/tests/test_target_name_check.py` `85 passed in 426.57s`.
### 2026-12-06 — en-prs B1 practice u16-19 review (fresh-context review; branch content/review-prs-b1-practice-16-19-20261206)
Scope: 4 `en-prs` B1 practice packs (`practice/en-prs/b1_unit16..19.yaml`, 62 templates total: `u16` 16, `u17` 15, `u18` 16, `u19` 15), completing `en-prs` B1; paired realizations and overlays already reviewed `2026-11-06` and untouched.

Defect classes fixed (all had passed `practice-validate`):
- **Wrong static feedback on multi-candidate `word_order` (`u17`):** `lesson02.order.001` (`کاش زودتر {item} بودم.`) draws both *خوانده* and *آمده*, but hardcoded `'کاش زودتر آمده بودم. = I wish I had come earlier.'` -> parameterized to `'کاش زودتر {item} بودم. — کاش + past participle + بودم expresses a past wish ("I wish I had ... earlier").'`
- **Frame/feedback mismatch (`u18`):** `lesson02.fill.001` (`من {item} دارم که فردا بروم.`) omitted *من* in `feedback_frame` (`'قصد دارم ...'` -> `'من قصد دارم که فردا بروم. = I intend to go tomorrow.'`).
- **Instruction-voiced and generic `feedback_frame`s (`u16–19`):** Replaced all 7 `matching_pairs` (`'Match each Dari word...'`) and all 18 `translation` (`'Type the Dari word.'`) instruction-voiced frames with learner-facing feedback (`'Each Dari word pairs with its English meaning from the <topic> unit.'`, `'The Dari word is {item}.'`), and added unit-topic context to all 17 `multiple_choice` frames.

Native flag & follow-up outside scope (`scripts/backfill_lexemes_en_prs.py` untouched):
- **Mixed ezafe spelling (`u16`):** *صفحه‌ی* in `lesson01.fill.001` (matching reviewed `realizations/prs/b1_unit16_complaint.yaml`) vs *هفتهٔ* in `lesson02.order.001`.
- **Backfill lexeme polish candidates:** `تیلفونی` (`'a phone (that)'`), `هفتهٔ` (`'week of (construct form)'`), `عوض` (`'change (noun/verb stem)'`), and `می‌خواهین` (`'do you want (polite)'`) in `u16`; `می‌خورد` (`'eats; takes'` instead of collocation in *افسوس می‌خورد*, excluded via `lesson01–04` union on `*uw`), `دفعهٔ` (`'time (of)'`), and `می‌خواندم` in `u17`; `هفت` (`adjective`, `ones_number`) and `برنامه` (`'schedule; program'` vs `'plan'`) in `u18`; `اصلی` (`'original'` / stray `return_policy_word`, excluded by omitting `adjective` from `*uw`, which also omits `جدید`), `نکتهٔ`, and `می‌گیرند` (`'they take; they learn'`) in `u19`.

Verification: `compile_content.py practice-validate` on `b1_unit16..19.yaml` passes (`0 error(s), 0 warning(s)`); `_note_language_check.py` `0 hit(s), 0 baselined, 0 new, 0 stale`; `_answer_leakage_check.py` (with `CSafeLoader`) `0 hit(s) (172 allowlisted)` (plus `fa-prs` `738` and `prs-fa` `386` shared-language items not counted); `en-prs` full practice scan (`backfill_lexemes_en_prs.iter_specs()`, 3419 specs) reports `pus=0`, `psc=0`, `fib=(0,0)` on `b1_unit16..19` (pre-existing `pus`/`psc` hits remain only on untouched `a1_unit24`, `a1_unit34`, `a1_unit35`, `a1_unit39`, `a1_unit42`, `a1_unit44`, `a1_unit45`, `a2_unit09`, and `a2_unit34`); `check_dari_register.py` scans 2,147 files with `TOTAL FINDINGS: 0`; `check_lexeme_lengths.py` (with `CSafeLoader`) `194 backfill sources, 0 problems`; `pytest -q scripts/tests/test_compile_content.py scripts/tests/test_practice_unit_scope_check.py scripts/tests/test_practice_slot_check.py scripts/tests/test_fill_in_blank_ambiguity_check.py scripts/tests/test_target_name_check.py` `85 passed in 426.86s`.
### 2026-12-06 — en-prs B2 practice u01-08 review (fresh-context review; branch content/review-prs-b2-practice-01-08-20261206)

- **Scope reviewed (Draft PR #407):** All 8 `en-prs` B2 checkpoint practice packs (`docs/content/practice/en-prs/b2_unit01.yaml`–`b2_unit08.yaml`; 118 templates total), paired against the reviewed B2 realizations (`docs/content/realizations/prs/b2_unit01_argumentation.yaml`–`b2_unit08_synthesis.yaml`), overlays (`docs/content/overlays/en-prs/b2_unit01.yaml`–`b2_unit08.yaml`), and `scripts/backfill_lexemes_en_prs.py` (3,419 `en-prs` specs). Every pack updated to `review.status: reviewed`, `fresh_context: true`, `required_next_reviewer: native_speaker_review` with `Prior notes:` preserved verbatim.
- **Per-pack yields & fixes:**
  - `b2_unit01.yaml` (15 templates, 15/15 `prs.b2.unit01.*`): synced `lesson02.order.002` English gloss (`more students` -> `most students` for `بیشتر شاگردان` to match the reviewed overlay) and normalized curly apostrophe in `lesson03.translate.006` to straight ASCII. Backfill follow-up outside scope: `بیشتر` carries `'more'` in backfill while used as `'most'` before plural `شاگردان`.
  - `b2_unit02.yaml` (16 templates, 16/16 `prs.b2.unit02.*`): harmonized `تاخیر` -> `تأخیر` (hamza) in `lesson02.order.003` and `lesson03.order.004` `frame`, `answer_derivation.frame`, and `feedback_frame` to match the reviewed realization spelling (`این تأخیر نمی‌تواند تصادفی باشد.`, `بهتر است برای تأخیر آماده باشیم.`).
  - `b2_unit03.yaml` (15 templates, 15/15 `prs.b2.unit03.*`): synced `lesson02.order.003` `frame`, `answer_derivation.frame`, and `feedback_frame` to the reviewed realization and overlay wording (`{item} نشانه بیماری جدی است، اما نه همیشه.` / `Fever is a sign of serious illness, but not always.`), and harmonized `تاکید` -> `تأکید` in `lesson03.translate.005` `feedback_frame` to match the backfill token. Backfill follow-up outside scope: `نه` (`not; no`) still carries `ones_number` in `scripts/backfill_lexemes_en_prs.py`.
  - `b2_unit04.yaml` (15 templates, 15/15 `prs.b2.unit04.*`), `b2_unit05.yaml` (15 templates, 15/15 `prs.b2.unit05.*`), `b2_unit06.yaml` (14 templates, 14/14 `prs.b2.unit06.*`): 0 template defects after verifying every frame, gloss, and feedback against the reviewed realizations/overlays (`Prior notes` overlay flags in `u05` and realization `-هستند` flag in `u06` were already fixed in earlier passes; formal 2pl `-ید` forms remain held out pending `native_speaker_review`).
  - `b2_unit07.yaml` (14 templates, 14/14 `prs.b2.unit07.*`): harmonized `دکان` -> `دوکان` in `lesson01.order.003` `frame`, `answer_derivation.frame`, and `feedback_frame` (`کرایه دوکان هر ماه پرداخت می‌شود.`) to match the reviewed realization spelling, and normalized curly apostrophe (`Each person’s` -> `Each person's`) in `lesson01.order.004` `feedback_frame` (`بلند هستند` flag in `Prior notes` already fixed).
  - `b2_unit08.yaml` (14 templates, 14/14 `prs.b2.unit08.*`): synced `lesson03.order.003` `feedback_frame` English gloss (`balanced` -> `impartial` for `جمع‌بندی باید بی‌طرف باشد. = The synthesis should be impartial.`), matching the reviewed overlay and backfill gloss (`بگویید` flag in `Prior notes` already fixed).
- **Defect pattern summary:** 9 fixes across 5 packs: 3 orthography/hamza mismatches (`تاخیر` -> `تأخیر` x2, `تاکید` -> `تأکید`), 1 Dari spelling harmonization (`دکان` -> `دوکان`), 1 sentence-frame staleness against an updated realization/overlay (`u03`), 2 English gloss/feedback mismatches against updated overlays (`u01`, `u08`), and 2 curly-apostrophe cleanups (`u01`, `u07`). Unlike `en-fa` B2, all 8 `en-prs` B2 packs already carried learner-facing topic-specific feedback frames on MC, matching, and bare-word translation templates.
- **Verification:** `compile_content.py practice-validate` on `b2_unit01..08.yaml` -> `0 error(s), 0 warning(s)`; `_note_language_check.py` -> `0 hit(s), 0 baselined, 0 new, 0 stale`; `_answer_leakage_check.py` -> `0 hit(s) (172 allowlisted)`; full `en-prs` practice scan (127 packs against 3,419 specs) -> all 8 `b2_unit01..08.yaml` at `pus=0, psc=0, fib=(0,0)`; `check_dari_register.py` -> `scanned 2147 files; 0 with findings` (`TOTAL FINDINGS: 0`); `check_lexeme_lengths.py` -> `194 backfill sources, 0 problems`; `pytest` -> `85 passed in 429.68s` across the 5 content test suites.

### 2026-12-06 — en-prs C1 u01-04 review (fresh-context review; branch content/review-prs-c1-01-04-20261206)
Scope: 12 files across `en-prs` C1 units 01–04 (`docs/content/realizations/prs/c1_unit01_sakhtar_goftar.yaml`..`c1_unit04_paziresh_va_pasokh.yaml`, `docs/content/overlays/en-prs/c1_unit01.yaml`..`c1_unit04.yaml`, `docs/content/practice/en-prs/c1_unit01.yaml`..`c1_unit04.yaml`; `+940 / -450` lines).

Defect classes (all files had compiled with 0 errors and top-level `status: unreviewed` preserved):
- **Leaked spine IDs and untranslated lesson titles (4 overlays).** All 4 `en-prs` C1 overlays carried raw spine-ID unit descriptions (`Targets universal.c1....`) and 24 Dari-only lesson titles (6 per unit); replaced with learner-facing English descriptions and 24 English lesson titles.
- **Overliteral or skewed English glosses synced across realizations and overlays.** Fixed *On one side ... and on the other side* -> *On the one hand, ... and on the other hand, ...* (`u01` Move 2), *As a controlled aside* -> *As a short aside* (`u01` Move 3), *a clear return (to the topic)* -> *returning to the topic* (`u01` Move 4 overlay), *hinting* -> *an implicit hint* (`u02` Move 1 overlay), unqualified *context* -> *context of (the) speech* + quoted *"excellent"* + *speaker's stance* (`u02` Moves 2/3/5), uncued demonstrative *این* -> *this delay* and reflexive *خود* -> *her wording* (`u03` Moves 2/5), and coordinating *و آن را مرحله به مرحله اجرا می‌کند* -> *and implements it in stages* (replacing *while implementing it in stages* across 16 `u04` occurrences in realization and overlay). Dari target text untouched throughout.
- **Boilerplate `teach.model` notes (24 notes).** Replaced all 24 generic *"This is the exact model sentence for the lesson."* notes across `u01–04` with C1 Dari discourse, pragmatics, register, and argumentation notes.
- **Narrow `accepted_answers` on writing/speaking exercises (28 exercises across 4 overlays).** Added ZWNJ/space variations, hamza-on-heh ezafe vs plain *ه* / *ه‌ی*, plain-alef *تاخیر*/*متاسفیم*/*تقریبا*/*واقعا*, optional Persian comma (*،*), optional *که*, fronted adverbials, pro-drop, plural agreement *ارقام نشان می‌دهند*, and indefinite *بیشتری*.
- **Misattributed Dari-title and boilerplate practice feedback (63 template frames across `u01–04`).** Replaced all 40 unit-wide `multiple_choice`/`translation` frames that attributed pooled lexemes to Dari lesson titles, all 20 instruction-voiced `matching_pairs` frames, and 3 boilerplate `word_order` frames (`u01` `lesson01.order.003`; `u04` `lesson01.order.003`, `lesson02.order.002`).
- **Course-wide backfill homograph (`u02` practice).** Removed `w_عکس` from `c1_unit02.yaml` (`25 -> 24` pool lexemes) because A2 *photo* and C1 *photo; the opposite* share `w_عکس` in `scripts/backfill_lexemes_en_prs.py` (logged as out-of-scope backfill follow-up alongside `w_شده` in `u03` and `w_مخالف` in `u04`).

Native flags: recorded in each file's `review.notes` (*تجربهٔ* / *مطالعهٔ* / *مرحلهٔ* / *هزینهٔ* ezafe-on-heh orthography vs plain *ه* / *ه‌ی*; *حاشیه‌روی کنترول‌شده*; *ارائه* vs *ارایه*; C1 register of *کم‌نمایی* and *قرائت*; formal *سپاسگزاریم* vs *تشکر می‌کنیم*; *گزارش* vs *راپور*; bare comparative *هزینهٔ بیشتر* vs *هزینهٔ بیشتری*).

Verification: `compile_content.py validate` and `compile --output /dev/null` on `en-prs-c1` manifest (`8` realizations + `8` overlays) -> `0 error(s), 0 warning(s)`; `practice-validate` on `c1_unit01..04.yaml` -> `0 error(s), 0 warning(s)`; full `en-prs` practice scan (127 packs, 3,419 specs) -> `c1_unit01..04.yaml` all `pus=0 psc=0 fib=(0,0)`; `_note_language_check.py` -> `0 hit(s), 0 baselined, 0 new, 0 stale`; `_answer_leakage_check.py` -> `0 hit(s) (172 allowlisted)`; `check_dari_register.py` -> `scanned 2147 files; 0 with findings`; `check_lexeme_lengths.py` -> `194 backfill sources, 0 problems`; targeted `pytest` -> `85 passed`.
### 2026-12-06 — en-prs C1 u05-08 review (fresh-context review; branch content/review-prs-c1-05-08-20261206)
Scope: 12 files across `en-prs` C1 units 05–08 (`docs/content/realizations/prs/c1_unit05_agar_chenin_bud.yaml`..`c1_unit08_eqna_va_balaghat.yaml`, `docs/content/overlays/en-prs/c1_unit05.yaml`..`c1_unit08.yaml`, `docs/content/practice/en-prs/c1_unit05.yaml`..`c1_unit08.yaml`; `+744 / -242` lines).

Defect classes (all files had compiled with 0 errors and top-level `status: unreviewed` preserved):
- **Leaked spine IDs and untranslated lesson titles (4 overlays).** All 4 `en-prs` C1 overlays carried raw spine-ID unit descriptions (`Targets universal.c1....`) and 24 Dari-only lesson titles (6 per unit); replaced with learner-facing English descriptions and 24 English lesson titles.
- **Person-number error, romanized answer hints, and quantifier cue mismatch synced across realizations, overlays, and practice.** Fixed `u06` Move 4 English across all 16 realization occurrences and all overlay cards, pairs, and exercises from 3sg `"takes/does"` with romanized parentheticals to 1pl `"we take a decision", not "we do a decision"` (matching `می‌گیریم` / `می‌کنیم` without giving away the answer form); synced `u07` Move 4 English across realization (16 occurrences), overlay, and practice (`lesson01.order.003` and `lesson04.order.002`) from *The two sources agree that quality improved* to *Both sources agree that quality improved* to cue `هر دو منبع` distinctly from bare `دو منبع`. Dari target text untouched throughout.
- **Boilerplate `teach.model` notes (24 notes).** Replaced all 24 generic *"This is the exact model sentence for the lesson."* notes across `u05–08` with C1 Dari counterfactual, idiom/collocation, source-mediation, and rhetorical-persuasion notes.
- **Narrow `accepted_answers` on writing/speaking exercises (28 exercises across 4 overlays).** Added ZWNJ/spacing variants, plain/ya-ezafe vs ezafe-on-heh, straight-quote and unquoted phrasing (`u06` `lesson04`), fronted causal/adverbial clauses, optional *که*, *را*, *آیا*, and commas, Latin `?`, plain-alef *واقعا*, explicit *ما*, ordinal alternates (*نخستین*/*دومین گزارش*), and `به`/`با` variants.
- **Wrong-sense backfill pool lexeme (`u05` practice) and misattributed/boilerplate practice feedback (67 templates across `u05–08`).** Removed `w_روشن` from `tag_schema` and all 10 unit-wide slot lists in `c1_unit05.yaml` (`24 -> 23` pool lexemes) because its backfill gloss (*turned on; lit*) mismatches C1 *clear* in *نتیجهٔ روشن کنونی* (tracked out-of-scope follow-ups alongside `w_کرده`/`w_کنیم` in `u05`, `w_وقت` in `u06`, and `w_بمانیم`/`w_برود` in `u08`); replaced all 37 misattributed Dari-title unit-wide `multiple_choice`/`translation` frames, all 16 instruction-voiced `matching_pairs` frames, and all 14 boilerplate sentence-level frames (`word_order`, `fill_in_blank`, sentence `translation`).

Native flags: recorded in each file's `review.notes` (*داده‌ها* vs *معلومات*/*ارقام*, formal *می‌بود* vs *بود*/*می‌شد*, ezafe-on-heh *نتیجهٔ*/*گزینهٔ*/*زنجیرهٔ*/*خوانندهٔ*/*نقطهٔ*/*هزینهٔ*/*آیندهٔ* vs plain *ه*/*ه‌ی*; `u06` *پروژه* vs *طرح*, *بافت* vs *زمینه*, *همنشینی*, *تحت‌اللفظی*, *به مویی بند است*; `u07` *گزارش* vs *راپور*, *در وقت صرفه‌جویی کرده است*; `u08` *سوال* vs *سؤال*, *پیگیری* vs *تعقیب*, formal *دعوت* for appeal).

Verification: `compile_content.py validate` and `compile --output /dev/null` on `en-prs-c1` manifest (`8` realizations + `8` overlays) -> `0 error(s), 0 warning(s)`; `practice-validate` on `c1_unit05..08.yaml` -> `0 error(s), 0 warning(s)`; full `en-prs` practice scan (127 packs, 3,419 specs) -> `c1_unit05..08.yaml` all `pus=0 psc=0 fib=(0,0)`; `_note_language_check.py` -> `0 hit(s), 0 baselined, 0 new, 0 stale`; `_answer_leakage_check.py` -> `0 hit(s) (172 allowlisted)`; `check_dari_register.py` -> `scanned 2147 files; 0 with findings`; `check_lexeme_lengths.py` -> `194 backfill sources, 0 problems`; targeted `pytest` -> `85 passed`.
### 2026-12-06 — en-prs practice tail review (fresh-context review; branch content/review-prs-practice-tail-20261206)
Scope: 10 `en-prs` practice packs (`a1_unit02`, `a1_unit03`, `a1_unit04`, `a1_unit05`, `a1_unit10`, `a1_unit11`, `a1_unit24`, `a2_unit19`, `a2_unit20`, `a2_unit21`) + 1 paired overlay (`docs/content/overlays/en-prs/a2_unit21.yaml`).

Defects fixed:
- **`a2_unit19` practice (`fresh_context: true`):** removed unused `en_prs_a2_unit19_act_1sg`; replaced `order.017-020` with unambiguous single-anchor unit sentences; added `{hint}` gloss cue to `fill.021`; added `من عصر پنجشنبه به بانک {item}.` to `sentence.031`; rewrote `match.011-016` feedback frames.
- **`a2_unit20` practice (`fresh_context: true`):** removed `w_آنجا` and `w_دوست` (`34` -> `32` pool lexemes); converted `lesson02.listen.001` (`listen_select`) to `lesson02.choose.001` (`multiple_choice`); rewrote all 15 `feedback_frame` strings; added `accepted_variants` on `lesson01.translate.005` and `lesson02.translate.004`; normalized `review:` to block YAML preserving prior notes.
- **`a2_unit21` practice + overlay (`fresh_context: true` on pack):** removed `w_دادن` (`23` -> `22` pool lexemes); converted `lesson02.listen.001` (`listen_select`) to `lesson02.choose.001` (`multiple_choice`); rewrote all 16 `feedback_frame` strings (stripping `Barber: `); added `{item} بابت زحمت.` variant on `lesson01.translate.004`; normalized `review:` to block YAML preserving prior notes. In `overlays/en-prs/a2_unit21.yaml`: fixed `lesson03.teach.nmtwanm_bam_wn_3` title (`"Because: want"` -> `"Because: چون"`), fixed `lesson04.exercise06.translate_s_shma_ra` instruction (`"Use the polite u."` -> `"Use the polite form (formal \"you\")."`), and added `پس دوشنبه شما را می‌بینم.` / `پس دوشنبه شما را می‌بینم` accepted variants while keeping `status: complete_draft` and `generation_provenance:` unchanged.
- **`a1_unit24` practice (DEAD repair):** repaired 4 DEAD unit-scope templates caused by *تکت* shifting to an earlier unit (`station_word` preset added; dead `ticket_only` removed; `transport_ticket_pool` widened to `7`, `commute_review_pool` to `6`, `unit_vocab_pool` to `en_prs_a1_unit24_words` `11`; `lesson03.ticket_price_order.002` re-anchored to `lesson03.station_location_order.002` on `"{station_word} بس کجاست"`; `lesson05.unit_vocab_gloss.001` feedback updated).
- **`a1_unit02`, `a1_unit03`, `a1_unit04`, `a1_unit05`, `a1_unit10`, `a1_unit11` practice (`fresh_context: true`):** replaced literal bracketed feedback placeholders (`[country]`, `[name]`, `[place]`, `[word]`, `[item]`, `[part of day]`) with slot interpolation in `a1_unit02`, `a1_unit05`, `a1_unit10`, and `a1_unit11`; switched `a1_unit05` `lesson04.location_order.005` from level-wide `*id002` to `*location_lesson04` to eliminate ZWNJ-variant meta-glosses; updated stale comment on `a1_unit11` `appointment_order.003`.

Verification:
- `compile_content.py validate` and `compile --output /dev/null` on filtered `scripts/manifest.d/content/en-prs-a2.txt` (excluding untouched `a2_unit39_passing_message.yaml`, which fails on base and is fixed separately in Draft PR #389; `30` realizations + `30` overlays covering `a2_unit21`) -> `Validation complete: 0 error(s), 14 warning(s).` (warnings are pre-existing `schema_version` 1.0 example-sentence warnings on untouched `a2_unit09`/`a2_unit10`; `0` errors/warnings on `a2_unit21`).
- `compile_content.py practice-validate` on all 10 edited `en-prs` packs -> `Validation complete: 0 error(s), 0 warning(s).`
- `scripts/_note_language_check.py` -> `0 hit(s), 0 baselined, 0 new, 0 stale`.
- `scripts/_answer_leakage_check.py` -> `0 hit(s) (172 allowlisted)`.
- `en-prs` corpus scan (all `127` packs, `3,419` specs) -> `0` DEAD/FLOOR/TIER/slot/fill-in-blank-ambiguity/Class-B findings on all 10 edited packs (`fresh_context: true` across all 10), `0` `listen_*` templates across all `127` `en-prs` packs, and `0` `en-prs` gloss-script/slot-reuse/slot-lang/word-order self-reference hits (full repo-wide `_practice_self_reference_check.main()` timed out on unrelated third-language directions, so checks were scoped to `en-prs`; base `en-prs` corpus totals on untouched units: `TIER=4 FLOOR=5 DEAD=3`, `PSC=3`, `FIB=(0,0)`).
### 2026-12-07 — launch-set practice integrity sweep (branch content/review-launch-practice-integrity-20261207)
Scope: `12` practice packs across `en-nl`, `fa-en`, `en-fa`, and `en-prs` (`en-nl/a1_unit01.yaml`, `en-nl/a2_unit24.yaml`, `en-nl/a2_unit25.yaml`, `en-nl/a2_unit27.yaml`, `en-nl/a2_unit28.yaml`, `en-nl/a2_unit73.yaml`, `en-nl/a2_unit76.yaml`, `fa-en/a1_unit43.yaml`, `fa-en/a2_unit32.yaml`, `en-fa/a1_unit20.yaml`, `en-prs/a1_unit15.yaml`, `en-prs/a1_unit20.yaml`).

Defects fixed:
- **`en-nl/a1_unit01.yaml` (`SLOT-LANG`):** fixed `lesson02.translate.003.volume_fill.005` frame `language_code` from `en` to `nl` so the Dutch fill-in-the-blank slot matches its frame language.
- **`en-nl/a2_unit24.yaml` (`DEAD` matching_pairs):** reduced `lesson02.match.003` from `8` to `6` slots (`7` unit-scoped candidates) and `lesson06.match.001` from `12` to `8` slots (`11` unit-scoped candidates).
- **`en-nl/a2_unit25.yaml` (`DEAD` matching_pairs):** reduced `lesson01.match.003` from `9` to `6` slots (`7` unit-scoped candidates) and `lesson06.match.001` from `14` to `8` slots (`11` unit-scoped candidates).
- **`en-nl/a2_unit27.yaml` (`DEAD` + `FLOOR`):** added `visit_and_reassurance` and `symptom_and_visit_pure` presets; re-anchored `lesson01.match.005` to `visit_and_reassurance` (`7` unit-scoped lowercase tokens), and widened `lesson02.choose.003` and `lesson02.listen.004` to `symptom_and_visit_pure` (`7` unit-scoped / `13` course-scoped lowercase nouns).
- **`en-nl/a2_unit28.yaml` (`DEAD` + `FLOOR`):** added `housing_review_pool` (`8` unit-scoped lowercase tokens); widened `lesson06.match.002` to `6` slots on `housing_review_pool`, widened `lesson01.match.003` from `4` to `6` slots on `housing_report_noun_pure`, and switched `lesson04.choose.001` and `lesson05.listen.001` to `housing_review_pool`.
- **`en-nl/a2_unit73.yaml` (`DEAD` matching_pairs):** widened `&application_word` on `lesson01.match.004` to `[job_application_interest, availability_and_hours]` (`8` unit-scoped / `15` course-scoped lowercase words) and neutralized its feedback text.
- **`en-nl/a2_unit76.yaml` (`DEAD` + `FLOOR`):** re-anchored `lesson02.order.003` from DEAD `drukkeweek_daarna_single` to `drukkeweek_slotte_single` (`Ten {item} ga ik sporten.`); switched `lesson02.choose.001` to `weekly_schedule_wide` and `lesson04.listen.001` to `weekly_schedule_reading` (removing `Eerst`/`Daarna` case twins); removed unused `sequence_connector` and `drukkeweek_daarna_single` declarations.
- **`fa-en/a1_unit43.yaml` (`DEAD` + `TIER`):** widened `lesson04.match.001` to `[fa_en_a1_unit43_lesson01_words, fa_en_a1_unit43_lesson04_words]` (`9` distinct unit-scoped words), clearing DEAD `matching_pairs` and restoring `3` live structured-tier templates.
- **`fa-en/a2_unit32.yaml` (`PSC` + `FLOOR`):** replaced unused `l4` with `l4_review` (`lesson01` + `lesson04`, `7` distinct words) on `lesson04.choose.001`.
- **Zero-vocabulary `lesson_content_key` anchors (`Bug Class B`):** kept every `content_key` intact while re-anchoring `en-fa/a1_unit20.yaml` (`3` `lesson05.full_request_order` templates -> `fa.a1.unit20.lesson06.store_dialogue`), `en-prs/a1_unit15.yaml` (`lesson05.person_name_pair.001` -> `prs.a1.unit15.lesson04.giving_reasons`, plus replacing `3` bracketed feedback placeholders in `compare_order.005`, `reason_order.003`, and `agree_order.002` with slot interpolation), and `en-prs/a1_unit20.yaml` (`lesson04.time_reference_translate.001` -> `prs.a1.unit20.lesson01.yesterday_went`, `lesson04.office_order.002` -> `prs.a1.unit20.lesson05.reading_longer_yesterday`).

Verification:
- `compile_content.py practice-validate` (per direction across all `12` edited packs: `en-nl` `7`, `fa-en` `2`, `en-fa` `1`, `en-prs` `2`) -> `Validation complete: 0 error(s), 0 warning(s).`
- Launch-set practice corpus audit across all `6` directions outside open PRs (`587` audited packs: `en-nl` `104/143` `4,384` specs, `nl-en` `106/106` `2,919`, `en-fa` `86/135` `6,817`, `fa-en` `106/106` `2,919`, `en-prs` `79/127` `3,419`, `prs-en` `106/106` `2,919`) -> `DEAD=0`, `PSC=0`, `FIB=0`, `SREUS=0`, `SLANG=0`, `SREF=0`, `CLSB=0`, and `0` unit-scope findings (`DEAD`/`FLOOR`/`TIER`) on all `12` edited packs.
- `scripts/check_dari_register.py` -> `scanned 2147 files; 0 with findings` (`TOTAL FINDINGS: 0`).
- `scripts/check_lexeme_lengths.py` -> `194 backfill sources, 0 problems`.
- Targeted `pytest` (`test_compile_content.py`, `test_practice_unit_scope_check.py`, `test_practice_slot_check.py`, `test_fill_in_blank_ambiguity_check.py`, `test_target_name_check.py`) -> `85 passed`.
### 2026-12-07 — Post-launch fresh-context review: en-de A2 units 95-98 (branch content/review-de-a2-95-98-20261207, PR #412)

Scope: `12` content files across `4` post-launch `en-de` A2 units (realization + overlay + practice pack each: `a2_unit95_wochenende`, `a2_unit96_vakantieplannen`, `a2_unit97_afspraak_verzetten`, `a2_unit98_hektischer_morgen`). All 12 files marked `review.status: reviewed` (with `fresh_context: true` on all 4 practice packs); `media_assets` kept `status: pending_generation`.

- **u95 (`a2_unit95_wochenende`):**
  - Fixed false `register_policy` (`Anna, Felix and Nina use informal du with each other`, matching actual dialogues).
  - Replaced 2 Dutch-leftover examples (`Wollen wir spazieren gehen?` / `Morgen fahre ich Rad.`) on `lesson02.teach.tanzen_spielen_trainieren` with `Wollen wir am Samstag tanzen?` and `Ich möchte am Sonntag malen.`; updated `introduced_tokens` and overlay `example_gloss` (and removed `w_Rad` cleanly from the practice pack without shifting downstream `u103` `morgen`).
  - Fixed Dutch `cycle` leftover in `lesson02.exercise01.choose_trainiert` question text (`Which is the correct German participle of trainieren (to train)?`).
  - Renamed `lesson05` realization title `Noors Wochenende` -> `Ninas Wochenende` (preserving `content_key`).
  - Fixed `gemütlich` gloss (`It can be cosy.` instead of `It can be fun.`) in overlay and practice pack `lesson03.fill.003`.
  - Expanded accepted answer variants (`zuhause`, `am Wochenende`, comma-without-period, no-final-period) on `lesson03.exercise07`, `lesson04.exercise07`, `lesson06.exercise07`, and `lesson06.exercise08`.
  - Repaired `7` unit-scoped `DEAD` practice templates (`lesson01.fill.003` -> `w_Gemüse`, `lesson01.translate.004` -> `w_Einkäufe`, `lesson02.order.002` -> `w_Kinder`, `lesson02.translate.004` -> `w_tanzen`, `lesson03.order.002` -> `w_geblieben`, `lesson03.translate.004` -> `w_geschlafen`, `lesson04.order.002` -> `w_gehabt`), resolving `TIER <3` live production-tier templates, and cleaned `5` lesson-reference feedback frames.
- **u96 (`a2_unit96_vakantieplannen`):**
  - Fixed false `register_policy` (`du` among friends).
  - Renamed `lesson05` realization title `Noors Urlaub` -> `Ninas Urlaub` (preserving `content_key`).
  - Fixed `schön` gloss (`That is certainly nice.` instead of Dutch `leuk`/`fun`).
  - Added formal `Sie` and comma/period accepted answer variants on `lesson02.exercise06`, `lesson04.exercise06`, and `lesson06.exercise07`.
  - Added `w_umzuziehen` to practice `tag_schema`, repaired `5` unit-scoped `DEAD` practice templates (`lesson02.fill.003` -> `w_neues`, `lesson02.translate.004` -> `w_umzuziehen`, `lesson03.order.002` -> `w_diesen`, `lesson03.fill.003` -> `w_Sommer`, `lesson04.translate.004` -> `w_bleibst`), and cleaned `5` lesson-reference feedback frames.
- **u97 (`a2_unit97_afspraak_verzetten`):**
  - Corrected `register_policy` (`Felix and the hairdresser use formal Sie with each other; friends use informal du`).
  - Replaced Dutch speaker label `Kapper` -> `Friseurin` across all 4 `lesson06` dialogue turns.
  - Removed Dutch leftovers in overlay (`Because: want` -> `Because: weil`, `Use the polite u.` -> `Use the polite Sie.`, separable-verb instruction for `Ihnen` -> `Complete the question with the formal word for 'you' (dative).`, `Shall we arrange something?` -> `Shall we arrange an appointment?`).
  - Fixed missing `?` on `lesson01.exercise07`, `lesson02.exercise06`, and `lesson06.exercise08` accepted answers and added comma-without-period and variant forms on `lesson02.exercise07`, `lesson03.exercise06`, `lesson04.exercise07`, `lesson06.exercise06`, `lesson06.exercise07`, and `lesson06.exercise08`.
  - Repaired `3` unit-scoped `DEAD` practice templates (`lesson03.order.002` & `lesson03.fill.003` -> `w_Unannehmlichkeiten`, `lesson04.fill.003` -> `w_neuen`), fixed `anderen`/`passt`/`vereinbaren` feedback glosses, and cleaned `5` lesson-reference feedback frames.
- **u98 (`a2_unit98_hektischer_morgen`):**
  - Eliminated `8` phantom `introduced_tokens` (`Er hat um sieben Uhr gefrühstückt.` + synced overlay gloss so `sieben` is genuine; removed redundant `Ich` from `lesson01.teach.gn_trennbar` and `6` already-taught tokens from `lesson03.teach.satz_vergleich`).
  - Fixed `lesson06.exercise02` comprehension question (`What happened with Felix's breakfast?`).
  - Added missing `*ver-*` prefix to `lesson02.teach.gn_unterschied` note (`*bezahlt*, *vergessen*`) and italicized `*ge-*` in `gn_trennbar` and `lesson02.exercise05`.
  - Fixed `3` `matching_pairs` instructions (`participle` on `lesson01.exercise03`/`lesson03.exercise03`, `word or phrase` on `lesson05.exercise03` instead of `sentence`) and removed double periods in `lesson05` dictation feedback.
  - Expanded accepted answer variants across lessons 01-06.
  - Replaced broad `de_number`/`de_family` tags with unit-scoped `w_sechs`, `w_sieben`, `w_acht`, and `w_Onkel` across `tag_schema` and all unit/lesson pools, resolving the 33-candidate FIB ambiguity and item/hint mismatch on `lesson04.fill.001` (`w_acht`) while keeping `>=4` candidates on `lesson04.choose.001`.

Verification:
- `compile_content.py validate` & `compile --output /dev/null` on `scripts/manifest.d/content/en-de-a2.txt` (30 realizations, 30 overlays): exit `0`, `0 error(s), 2 warning(s)` (both pre-existing in untouched `a2_unit105_koennen.yaml` and `a2_unit30_vorstellungsgespraech.yaml`).
- `compile_content.py practice-validate` on `docs/content/practice/en-de/a2_unit{95..98}.yaml`: exit `0`, `0 error(s), 0 warning(s)`.
- Scoped practice/integrity audit on `u95`–`u98` (+ downstream `u103`): `BDE_SPECS=3262`, `PUS=[]`, `PSC=[]`, `FIB=([], [])`, `CLSB=[]`, `PSR=([], [], [])`, `PHANTOM=[]`, `LEAK=[]`, `u103 PUS=[]`.
- `_answer_leakage_check.py`: `0 hit(s) (172 allowlisted)`.
- `de`-scoped `_note_language_check`: `0` realization hits across `de`, `0` title hits across `*-de` overlays for `u95`–`u98`.
- `de`-scoped `check_lexeme_lengths`: `27` German backfill sources (`backfill_lexemes*de*.py`), `0` problems (`35.04s`).
- Targeted 10-file pytest (`scripts/tests/{test_compile_content,test_practice_content_integrity_check,test_practice_self_reference_check,test_practice_slot_check,test_practice_unit_scope_check,test_fill_in_blank_ambiguity_check,test_phantom_introduced_tokens_check,test_dutch_leftover_check,test_answer_leakage_check,test_note_language_check}.py`): `115 passed in 323.42s`.
### 2026-12-07 — Post-launch fresh-context review: en-de A2 units 99-102 (branch content/review-de-a2-99-102-20261207, PR #413)

Scope: `12` content files across `4` post-launch `en-de` A2 units (realization + overlay + practice pack each: `a2_unit99_frueher_und_jetzt`, `a2_unit100_als_es_passierte`, `a2_unit101_schon_mal`, `a2_unit102_nachdem`). All 12 files marked `review.status: reviewed` (with `fresh_context: true` on all 4 practice packs); `media_assets` kept `status: pending_generation`.

- **u99 (`a2_unit99_frueher_und_jetzt`):**
  - Fixed 3 `matching_pairs` instructions (`verb form` on `lesson01.exercise03` / `lesson02.exercise03`, `word or phrase` on `lesson03.exercise03` instead of `sentence`).
  - Italicized German pronouns/suffixes (`*-te*`, `*du*`, `*wir*`, `*sie*`, `*ihr*`, `*-st*`) in `lesson02.teach.gn_modal_du` and `lesson01.exercise05` feedback, and removed double trailing periods from `lesson05` dictation feedback.
  - Added period-separated and no-final-period accepted answer variants across lessons 01-06 (`lesson01.exercise06`/`07`, `lesson02.exercise06`/`07`, `lesson03.exercise06`/`07`, `lesson04.exercise06`/`07`, `lesson05.exercise05`, `lesson06.exercise05`/`06`/`07`).
  - Added missing terminal period on practice pack `lesson03.fill.001` (`Früher habe ich jeden {item} Fußball gespielt. ({hint})`).
- **u100 (`a2_unit100_als_es_passierte`):**
  - Eliminated phantom token `stehen` from `lesson04.teach.zwischenfall` `introduced_tokens` in the realization and removed `w_stehen` across `tag_schema` and all 23 pool slots in `practice/en-de/a2_unit100.yaml` (preserving `a1_unit11`, `b2_unit02`, and downstream `u103`–`u114` unit scope cleanly).
  - Italicized pronouns and added missing `*ihr*` (`*-t*`) ending note in `lesson01.teach.gn_regelmaessig`, clarified `stand` gloss (`was standing`) in `lesson04.teach.gn_reihenfolge`, fixed `lesson01.exercise03` `matching_pairs` instruction (`verb form`), and removed double trailing periods in `lesson05` dictation feedback.
  - Added `Cafe` ASCII-accent fallbacks, clause-order variants (`Während ...`, `Ich wollte kommen, aber der Bus kam nicht.`), and no-period accepted answers across lessons 01-06.
  - Fixed `lesson01.fill.001` `kommen` feedback gloss (`to come` instead of `come; you come (formal)`) and added missing period on `lesson04.fill.001`.
- **u101 (`a2_unit101_schon_mal`):**
  - Removed redundant lowercase duplicate token `wir` from `lesson03.teach.reise` `introduced_tokens` (and verified `Anna war zweimal in Italien` canon across `de` realizations with no clash).
  - Fixed `schon mal` gloss (`Ever? Yes, before. Never!`) in `lesson01.teach.satz_kurz`, italicized German words in `lesson05.teach.lesen_nina` and `lesson06.exercise03` feedback, clarified `lesson01.exercise02` feedback (`*Sushi gegessen*`), fixed `lesson01.exercise03` (`participle`) and `lesson04.exercise03` (`word or phrase`) `matching_pairs` instructions, replaced awkward pluperfect distractor in `lesson04.exercise01` (`Anna hat zweimal in Italien gewesen.`), and removed double trailing periods in `lesson05` dictation feedback.
  - Added `einmal`, `gekauft`, `schon oft`, comma-less `Nein noch nie`, and no-punctuation accepted answers across lessons 01-06.
  - Added missing terminal punctuation on practice `lesson01.order.001` (`?`), `lesson02.order.001` (`.`), and `lesson05.fill.001` (`.`), and cleaned `geflogen` feedback gloss (`flown, past participle`) in `lesson03.order.001`.
- **u102 (`a2_unit102_nachdem`):**
  - Removed redundant lowercase duplicate token `dann` from `lesson05.teach.lesen_pech` `introduced_tokens`.
  - Clarified `er war abgefahren` (`he/it had departed`) in `lesson01.teach.gn_war`, italicized German verb forms in `lesson05.teach.lesen_pech` and `lesson01.exercise03` feedback, fixed `lesson01.exercise03` `matching_pairs` instruction (`verb form`), corrected misleading `*Vor zehn Minuten* = ten minutes ago.` -> `ten minutes earlier / before (with the past perfect).` in `lesson02.exercise02`, and removed double trailing periods in `lesson05` dictation feedback.
  - Added `Das Café hatte schon geschlossen, als Anna kam.`, `Cafe` ASCII-accent fallbacks, Perfekt main-clause variants (`Nachdem er sie gefunden hatte, ist er wieder zum Bahnhof gegangen.`), and no-period accepted answers across lessons 01-06.
  - Replaced broad `de_number` with unit-scoped `w_zehn` across `tag_schema` and all practice pools (including `lesson02.order.001`, eliminating 32 out-of-unit numerals), fixed `abgefahren` (`departed; left`) and `deinem` (`dative masculine/neuter, informal`) feedback glosses, and added missing comma/periods on `lesson04.fill.001` and `lesson05.fill.001`.

Verification:
- `compile_content.py validate` & `compile --output /dev/null` on `scripts/manifest.d/content/en-de-a2.txt` (30 realizations, 30 overlays): exit `0`, `0 error(s), 2 warning(s)` (both pre-existing in untouched `a2_unit105_koennen.yaml` and `a2_unit30_vorstellungsgespraech.yaml`).
- `compile_content.py practice-validate` on `docs/content/practice/en-de/a2_unit{99..102}.yaml`: exit `0`, `0 error(s), 0 warning(s)`.
- Scoped practice/integrity/phantom/note-language/leakage audit on `u99`–`u102` (+ `a1_unit11`, `b2_unit02`, `a2_unit103`–`114`): `BDE_SPECS=3262`, `PUS=[]`, `PSC=[]`, `FIB=([], [])`, `PCI=([], [])`, `PSR=([], [], [])`, `PHANTOM U99_102=[]` (corpus `13, 145`), `LEAK_U99_102=[]`, `NLC_DE_REAL=[]`, `NLC_DE_TITLE_U99_102=[]`, `EXTRA_PUS=[]`.
- `_answer_leakage_check.py`: `0 hit(s) (172 allowlisted)`.
- `de`-scoped `check_lexeme_lengths`: `27 backfill sources, 0 problems in 39.88s`.
- Targeted 7-file pytest (`scripts/tests/{test_compile_content,test_practice_content_integrity_check,test_practice_self_reference_check,test_practice_slot_check,test_practice_unit_scope_check,test_fill_in_blank_ambiguity_check,test_phantom_introduced_tokens_check}.py`): `85 passed in 0.73s`.

### 2026-12-07 — Post-launch fresh-context review: en-de A2 units 103-106 (branch content/review-de-a2-103-106-20261207, PR #414)
Scope: 12 content files across 4 post-launch units (`u103`-`u106`), covering
`docs/content/realizations/de/a2_unit103_vorhersagen.yaml`-`a2_unit106_hoeflich.yaml`,
`docs/content/overlays/en-de/a2_unit103.yaml`-`a2_unit106.yaml`, and
`docs/content/practice/en-de/a2_unit103.yaml`-`a2_unit106.yaml`.

Yield by unit:
- **u103 (`a2_unit103_vorhersagen`):**
  - Realization: marked `review.status: reviewed`, scrambled all 6 exact-reverse
    `word_bank` tile lists, and lowercased non-noun sentence-initial tiles
    (`es`, `vielleicht`, `ich`, `am`, `wirst`).
  - Overlay: softened `lesson01.teach.wetter` note (`only exist` -> `normally
    take the impersonal subject`), fixed `lesson01.exercise03.paare_formen`
    instruction (`sentence` -> `verb form`) and feedback italics, italicized
    `*werden*` in `lesson01.exercise05` / `lesson02.exercise05` /
    `lesson04.exercise03`, and added no-period accepted answer variants across
    lessons 01-06.
  - Practice: marked `review.status: reviewed` and `fresh_context: true`,
    replaced broad `de_weekday` across `tag_schema` and all 22 pool slots with
    unit-scoped `w_Samstag, w_Sonntag`, refined `wird` (`will`) and `glaube`
    (`believe; think (with ich)`) feedback glosses, and added missing trailing
    periods on `lesson02.fill.001` and `lesson05.fill.001`.
- **u104 (`a2_unit104_erlaubnis_regeln`):**
  - Realization: marked `review.status: reviewed`, lowercased non-noun
    sentence-initial tiles (`dürfen`, `in`, `du`, `ja`, `muss`), and scrambled
    all 6 `word_bank` lists.
  - Overlay: completed the second-sentence gloss on `lesson02.teach.gn_wohnung`,
    fixed `lesson01.exercise03` instruction (`verb form`) and italics, italicized
    `*dürfen*` and `lesson02.exercise03` forms, and added `Hier muss man nicht
    zahlen.` plus no-punctuation variants across lessons 01-06.
  - Practice: marked `review.status: reviewed` and `fresh_context: true`, and
    simplified nested parentheses in `lesson01.order.001` `dürfen` gloss
    (`(may; are allowed to)`).
- **u105 (`a2_unit105_koennen`):**
  - Realization: marked `review.status: reviewed`, replaced `party` with
    `celebration` in `lesson05.exercise03.paare_fest` (`Anna is organising a
    celebration at the cafe.`) to resolve the pre-existing compiler
    untaught-token warning, lowercased non-noun sentence-initial tiles
    (`kannst`, `vielleicht`), and scrambled all 6 `word_bank` lists.
  - Overlay: aligned `lesson05.teach.fest` (`celebration, party`) and
    `lesson05.exercise03.paare_fest` (`celebration`), fixed `lesson01.exercise03`
    instruction and italics, and added elliptical `Ich kann nur nachmittags`
    plus no-period variants across lessons 01-06.
  - Practice: marked `review.status: reviewed` and `fresh_context: true`,
    replaced broad `de_number` and `de_weekday` across `tag_schema` and all
    template pools/slots with unit-scoped `w_drei`, `w_Montag`, and `w_Dienstag`
    (resolving 33-candidate and 7-candidate fill-in-blank ambiguity on
    `lesson06.fill.001` and `lesson02.fill.001`), and added missing `?`/`.` on
    `lesson04.fill.001` and `lesson02.fill.001`.
- **u106 (`a2_unit106_hoeflich`):**
  - Realization: marked `review.status: reviewed`, lowercased non-noun
    sentence-initial tiles (`ich`, `könnten`, `soll`, `nein`) while preserving
    formal `Sie` and nouns, and scrambled all 6 `word_bank` lists.
  - Overlay: fixed `lesson02.teach.bitten` note (single guest Frau Berger and
    Anna use formal `Sie` with each other), fixed `mir` gloss (`'to me' or
    'for me'`), added `(informal)` to `lesson02.teach.gn_wuerden` second gloss,
    fixed `lesson01.exercise03` instruction and italics, italicized `*Sie*`/`*du*`
    in `lesson02.exercise03`, added missing `please` in `lesson05.exercise04`
    instruction, and added informal `du` forms (`lesson02.exercise06`),
    `Würden/Wuerden` (`lesson06.exercise06`), and no-punctuation variants across
    lessons 01-06.
  - Practice: marked `review.status: reviewed` and `fresh_context: true`,
    replaced broad `de_number` across `tag_schema` and all 22 pool slots with
    `w_zwei`, refined `lesson01.order.001` `hätte` gloss (`(would have; with
    gern: would like)`), and added missing `?` on `lesson03.fill.001`.

Verification:
- `scripts/compile_content.py validate` and `compile --output /dev/null` on
  `scripts/manifest.d/content/en-de-a2.txt` (30 realizations, 30 overlays):
  exit 0 (`Validation complete: 0 error(s), 1 warning(s).`; pre-existing
  untouched `a2_unit30_vorstellungsgespraech.yaml` only; `u105` warning cleared).
- `scripts/compile_content.py practice-validate` on
  `docs/content/practice/en-de/a2_unit{103..106}.yaml`: exit 0 (`Validation
  complete: 0 error(s), 0 warning(s).`).
- Scoped practice, integrity, phantom, note-language, and downstream audit
  (`u103`-`u106` + `a2_unit107`-`114`, `a1_unit11`, `b2_unit02`): `BDE_SPECS=
  3263`, `PUS= []`, `PSC= []`, `FIB= ([], [])`, `PCI= ([], [])`, `PSR= []`,
  `PHANTOM_CORPUS= (13, 146)`, `PHANTOM_U103_106= []`, `NLC_DE_REAL= []`,
  `NLC_DE_TITLE_U103_106= []`, `EXTRA_PUS= []`, `BROAD_LEFT= []`.
- `scripts/_answer_leakage_check.py`: exit 0 (`answer-leakage: 0 hit(s) (172
  allowlisted)`; shared-language `fa-prs` 738 and `prs-fa` 386 excluded).
- `de`-scoped `scripts/check_lexeme_lengths.py` across
  `scripts/backfill_lexemes*de*.py`: exit 0 (`checked 27 backfill sources, 0
  problem(s)`).
- Targeted 7-file pytest suite (`test_compile_content.py`,
  `test_practice_content_integrity_check.py`,
  `test_practice_self_reference_check.py`, `test_practice_slot_check.py`,
  `test_practice_unit_scope_check.py`,
  `test_fill_in_blank_ambiguity_check.py`,
  `test_phantom_introduced_tokens_check.py`): exit 0 (`85 passed in 0.75s`).
### 2026-12-07 — Post-launch fresh-context review: en-de A2 units 107-110 (branch content/review-de-a2-107-110-20261207, PR #415)

- **Scope**: 12 content files (`docs/content/realizations/de/a2_unit107_ratschlaege.yaml` through `a2_unit110_zeitfolge.yaml`, `docs/content/overlays/en-de/a2_unit107.yaml` through `a2_unit110.yaml`, `docs/content/practice/en-de/a2_unit107.yaml` through `a2_unit110.yaml`) plus `docs/CONTENT_DEFECT_REGISTRY.md` (13 files changed against `origin/fix/wsl-handover-followups`).
- **Yield by unit**:
  - **Unit 107 (`a2_unit107_ratschlaege`)**:
    - *Realization*: marked `review.status: reviewed` with summary notes; scrambled all 6 reversed `word_bank` arrays and lowercased non-noun sentence-initial tiles.
    - *Overlay (`en-de`)*: marked `review.status: reviewed`; fixed `gn_imperativ` `"an advice"` -> `"advice"`, aligned 4-item `pruefung` gloss (`Jonas / to have / and / to say`), fixed `exercise03` instructions and italics, disambiguated cloze instructions (`exercise05` across lessons 01-04), fixed `wahl_trink` feedback, and expanded formal `Sie`, `Ich mache das.`, mixed umlauts, subject-first, exclamation, and no-period `accepted_answers`.
    - *Practice (`en-de`)*: marked `review.status: reviewed`, `fresh_context: true`; removed wrong-sense `w_trinken` and `w_Stelle` from pools (keeping `w_Stelle` in `tag_schema`), replaced the `hint` slot on `lesson03.fill.001` with an explicit `(place)` cue and updated feedback, and simplified nested parentheses in `lesson02`/`03.order.001` feedback.
  - **Unit 108 (`a2_unit108_anfangen_aufhoeren`)**:
    - *Realization*: marked `review.status: reviewed` with summary notes; scrambled all 6 `word_bank` arrays and lowercased non-noun sentence-initial tiles.
    - *Overlay (`en-de`)*: marked `review.status: reviewed`; softened `gn_wieder` note, replaced northern-colloquial distractor `"Felix ist angefangen, Yoga zu machen."` -> `"Felix hat angefangen, Yoga zu macht."`, fixed `exercise03` instructions and italics, disambiguated cloze instructions, and expanded no-period `accepted_answers`.
    - *Practice (`en-de`)*: marked `review.status: reviewed`, `fresh_context: true`; replaced broad `de_month` with `w_Januar` across `tag_schema`, `lesson05`, `listen`, `match` (x3), and `lesson05.fill.001`, removed wrong-sense `w_höre` and `w_schwer`, expanded `lesson05.choose.001` to the 33-word unit-wide pool, added missing period in `lesson04.fill.001`, and simplified nested parentheses in `lesson01`-`03.order.001` feedback.
  - **Unit 109 (`a2_unit109_weil_deshalb`)**:
    - *Realization*: marked `review.status: reviewed` with summary notes; fixed `"she has a birthday"` -> `"it is her birthday"`, fixed calque `"sleeping long"` -> `"sleeping a long time"`, fixed `lesson06.exercise07` sentence-count contradiction (`"Write exactly three German sentences:"` -> `"Write a short German paragraph covering three points:"`), scrambled all 6 `word_bank` arrays, and lowercased non-noun sentence-initial tiles.
    - *Overlay (`en-de`)*: marked `review.status: reviewed`; fixed comma splices (`gruende`, `gn_richtung`), changed `"Denn against weil"` -> `"Denn versus weil"`, aligned `gn_modal` gloss (`coming along`), fixed `exercise03` instructions and italics, disambiguated cloze instructions, added idiomatic `kommt Felix zu spät` and `denn` variants (`lesson04`), comma-joined `Es regnet, deshalb...` (`lesson06.exercise07`), and expanded no-period `accepted_answers`.
    - *Practice (`en-de`)*: marked `review.status: reviewed`, `fresh_context: true`; fixed missing comma, period, and sentence-break in `lesson02.order.001`, `lesson03.order.001`, and `lesson04.fill.001`, simplified `lesson03.order.001` feedback parentheses, and clarified `bleibt` gloss (`stays; remains`) in `lesson06.fill.001`.
  - **Unit 110 (`a2_unit110_zeitfolge`)**:
    - *Realization*: marked `review.status: reviewed` with summary notes; scrambled all 6 `word_bank` arrays and lowercased non-noun sentence-initial tiles.
    - *Overlay (`en-de`)*: marked `review.status: reviewed`; softened `gn_nachdem` note, changed `"Bevor against nachdem"` -> `"Bevor versus nachdem"`, fixed `exercise03` instructions and italics, disambiguated `lesson01.exercise05`, added Präteritum `kochte` variants (`lesson03.exercise07`), fixed `lesson06.exercise07` singular `"sentence"` -> `"three German sentences"` and italics, and added no-period `accepted_answers`.
    - *Practice (`en-de`)*: marked `review.status: reviewed`, `fresh_context: true`; fixed missing comma and period in `lesson03.order.001` and `lesson03.fill.001`, and simplified `lesson03.order.001` feedback parentheses.
- **Follow-up outside scope** (`scripts/backfill_lexemes_en_de.py` shared dictionary, untouched in this wave):
  - `Stelle` (`'job; position'` vs unit 107 `'place'` in *an deiner Stelle*; also referenced by `b1_unit45`).
  - `trinken` (`'drink (formal command)'` vs unit 107 infinitive `'to drink'`).
  - `haben` (`'have; you have (formal)'` vs unit 107 `'to have'`).
  - `höre` (`'I hear; I listen to'` vs unit 108 `'I stop'` in *ich höre auf*).
  - `schwer` (`'heavy'` vs unit 108 `'hard'`).
  - `Liebe` (`'kind; dear'`, POS `noun` vs unit 109 salutation adjective *Liebe Anna*).
  - `bleibt` (`'remains'` vs unit 109 `'stays'`; `practice/u109` feedback clarified to `'stays; remains'`).
- **Verification**:
  - Gate 1 (`scripts/compile_content.py validate` & `compile --output /dev/null` across all 30 realization + 30 overlay files in `scripts/manifest.d/content/en-de-a2.txt`): exit `0`, `Validation complete: 0 error(s), 2 warning(s).` (both pre-existing on untouched `a2_unit105_koennen.yaml` and `a2_unit30_vorstellungsgespraech.yaml`; `0` on `u107`-`u110`). `practice-validate` on `docs/content/practice/en-de/a2_unit{107..110}.yaml`: exit `0`, `Validation complete: 0 error(s), 0 warning(s).`
  - Gate 2 (scoped `u107`-`u110` checks with `SPECS_LEN=3263`): `PUS_HITS=[]`, `PSC_HITS=[]`, `FIB_ERRS=[]`, `FIB_WARNS=[]`, `PCI_A=[]`, `PCI_B=[]`, `PSR_SLOT_LINES=[]`, `WO_SELF_REF=[]`, `PH_VIOLATIONS_U=[]`, `PH_METADATA_U=[]`, `NLC_REAL_U={}`, `NLC_TITLE_U={}`, `LONG_TITLES=[]`, expected boolean keys only in `BOOL_PATHS`, and `tag_schema.agreement_tags.semantic` `broad=[]` across `u107` (24), `u108` (33), `u109` (18), `u110` (22).
  - Gate 3 (`scripts/_answer_leakage_check.py`): exit `0`, `answer-leakage: 0 hit(s) (172 allowlisted)`.
  - Gate 4 (`check_lexeme_lengths.check_specs` across 27 `backfill_lexemes*de*.py` sources): exit `0`, `checked 27 backfill sources, 0 problem(s)`.
  - Gate 5 (7-file pytest suite): exit `0`, `85 passed in 0.71s`.
### 2026-12-07 — Post-launch fresh-context review: en-de A2 units 111-114 (branch content/review-de-a2-111-114-20261207, PR #416)

- **Scope**: 12 content files (`docs/content/realizations/de/a2_unit111_zweck.yaml` through `a2_unit114_nachricht_weitergeben.yaml`, `docs/content/overlays/en-de/a2_unit111.yaml` through `a2_unit114.yaml`, `docs/content/practice/en-de/a2_unit111.yaml` through `a2_unit114.yaml`) plus `docs/CONTENT_DEFECT_REGISTRY.md` (13 files changed against `origin/fix/wsl-handover-followups`).
- **Yield by unit**:
  - **Unit 111 (`a2_unit111_zweck`)**:
    - *Realization*: marked `review.status: reviewed` with summary notes; scrambled all 6 reversed `word_bank` arrays and lowercased non-noun sentence-initial tiles.
    - *Overlay (`en-de`)*: marked `review.status: reviewed`; tightened `gn_fuer`, `gn_wofuer`, and `gn_vergleich` notes, aligned `exercise03` matching instructions and italics, disambiguated `exercise05` cloze instructions, fixed `lesson06.exercise07` instructions and italics, added no-punctuation `accepted_answers`, and added `Nina spart Geld für ein Fahrrad.`, `Ich schreibe eine Liste, um nichts zu vergessen.`, and mixed-umlaut `lesson06.exercise07` variants.
    - *Practice (`en-de`)*: marked `review.status: reviewed`, `fresh_context: true`; removed wrong-sense `w_stelle` from `tag_schema` and all MC/translate/listen/match pools, pivoted `lesson02.order.001` from `w_stelle` to `w_Wecker` with punctuation fix, fixed commas and periods on `lesson05.fill.001`/`002`, and simplified nested parentheses in `lesson01`/`03.order.001` feedback.
  - **Unit 112 (`a2_unit112_bedingungen`)**:
    - *Realization*: marked `review.status: reviewed` with summary notes; replaced calque `"broken"` -> `"damaged"` in `lesson03.exercise03.paare_geschaeft`, scrambled all 6 `word_bank` arrays, and lowercased non-noun sentence-initial tiles.
    - *Overlay (`en-de`)*: marked `review.status: reviewed`; replaced `"broken"` -> `"damaged"` in `lesson03` teaching and exercises, clarified `gn_modal`, fixed `lesson01.exercise03`, `lesson04.exercise03`, and `lesson06.exercise07` instructions and italics, disambiguated `exercise05` cloze instructions, and expanded no-punctuation, unaccented `Cafe`, `einen Rabatt`, and `dann`/period imperative `accepted_answers`.
    - *Practice (`en-de`)*: marked `review.status: reviewed`, `fresh_context: true`; removed wrong-sense `w_scheint` and `w_trage` from `tag_schema` and all pools, removed `w_klar` from MC/translate/listen/match pools (keeping `w_klar` in `tag_schema` for `lesson06.fill.001`), pivoted `lesson02.order.001` to `w_Picknick` with punctuation fix, fixed punctuation in `lesson03.order.001` and `lesson04.fill.001`, and replaced the `w_klar` hint slot in `lesson06.fill.001` with `(clear; all set)`.
  - **Unit 113 (`a2_unit113_indirekte_fragen`)**:
    - *Realization*: marked `review.status: reviewed` with summary notes; naturalized `lesson06.exercise03` (`"already opens"` -> `"opens as early as"`), fixed gendered pronoun in `lesson06.exercise07` (`"whether he knows"` -> `"if they know"`), scrambled all 6 `word_bank` arrays, and lowercased non-noun sentence-initial tiles while keeping `Sie`, `Café`, `Nina`, and `Post` capitalized.
    - *Overlay (`en-de`)*: marked `review.status: reviewed`; aligned `opens as early as eight`, fixed `lesson01.exercise03`, `lesson02.exercise03`, and `lesson06.exercise07` instructions and italics, disambiguated `exercise05` cloze instructions, and expanded no-punctuation, unaccented `Cafe`, mixed umlaut/`ss`, and `beginnt` (`lesson04.exercise07`) `accepted_answers`.
    - *Practice (`en-de`)*: marked `review.status: reviewed`, `fresh_context: true`; fixed punctuation in `lesson02.order.001` and `lesson04.order.001` frames and simplified nested parentheses in `lesson04.order.001` feedback.
  - **Unit 114 (`a2_unit114_nachricht_weitergeben`)**:
    - *Realization*: marked `review.status: reviewed` with summary notes; scrambled all 6 `word_bank` arrays and lowercased non-noun sentence-initial tiles.
    - *Overlay (`en-de`)*: marked `review.status: reviewed`; tightened `gn_komma`, `gn_du` (`When the subject does not change`), and `gn_pronomen` notes, fixed `lesson01.exercise03` and `lesson06.exercise07` instructions and italics, disambiguated `exercise05` cloze instructions, and added no-period and `!` (`lesson06.exercise06`) `accepted_answers`.
    - *Practice (`en-de`)*: marked `review.status: reviewed`, `fresh_context: true`; replaced broad `de_family` with `w_Mutter` across `tag_schema`, unit-wide pools, `lesson02.translate.001`, and `lesson02.fill.001` (eliminating the fill-in-the-blank ambiguity warning), fixed commas and periods in `lesson02.order.001`, `lesson04.order.001`, and `lesson02.fill.001`, and simplified nested parentheses in `lesson04`/`05.order.001` feedback.
- **Follow-up outside scope** (`scripts/backfill_lexemes_en_de.py` shared dictionary, untouched in this wave):
  - `stelle` (`'I present'` vs unit 111 `'I set'` in *Ich stelle den Wecker*).
  - `wozu` (POS `noun` vs unit 111 interrogative adverb `'what for; for what purpose'`).
  - `nichts` (POS `adjective` vs unit 111 indefinite pronoun `'nothing'`).
  - `spare` (`'save (time, money)'` vs unit 111 first-person `'I save'`).
  - `scheint` (`'it seems that'` vs unit 112 `'shines'` in *Wenn die Sonne scheint*).
  - `trage` (`'I carry'` vs unit 112 `'I wear'` in *trage ich eine Jacke*).
  - `klar` (`'clearly'` vs unit 112 predicative adjective `'clear; all set'` in *Dann ist alles klar!*).
  - `tauschen` (POS `noun` vs unit 112 verb `'to exchange; to swap'`).
  - `offen` (POS `adverb` vs unit 113 predicative adjective `'open'`).
  - `kosten` (`'cost (plural)'` vs unit 113 infinitive `'to cost'`).
  - `ihre` (`'her (before a plural noun)'` vs unit 114 feminine singular `'her'` in *ihre Mutter*).
- **Verification**:
  - Gate 1 (`scripts/compile_content.py validate` & `compile --output /dev/null` across all 30 realization + 30 overlay files in `scripts/manifest.d/content/en-de-a2.txt`): exit `0`, `Validation complete: 0 error(s), 2 warning(s).` (both pre-existing on untouched `a2_unit105_koennen.yaml` and `a2_unit30_vorstellungsgespraech.yaml`; `0` on `u111`-`u114`). `practice-validate` on `docs/content/practice/en-de/a2_unit{111..114}.yaml`: exit `0`, `Validation complete: 0 error(s), 0 warning(s).`
  - Gate 2 (scoped `u111`-`u114` checks with `SPECS_LEN=3263`): `PUS_HITS=[]`, `PSC_HITS=[]`, `FIB_ERRS=[]`, `FIB_WARNS=[]`, `PCI_A=[]`, `PCI_B=[]`, `PSR_SLOT_LINES=[]`, `WO_SELF_REF=[]`, `PH_VIOLATIONS_U=[]`, `PH_METADATA_U=[]`, `NLC_REAL_U={}`, `NLC_TITLE_U={}`, `BROAD_LEFT=[]` (`TAG_COUNTS=[('a2_unit111', 26), ('a2_unit112', 23), ('a2_unit113', 19), ('a2_unit114', 11)]`), `BOOL_PATHS=[]`, `LONG_TITLES=[]`.
  - Gate 3 (`scripts/_answer_leakage_check.py`): exit `0`, `answer-leakage: 0 hit(s) (172 allowlisted)`.
  - Gate 4 (`check_lexeme_lengths.check_specs` across 27 `backfill_lexemes*de*.py` sources): exit `0`, `checked 27 backfill sources, 0 problem(s)`.
  - Gate 5 (7-file pytest suite): exit `0`, `85 passed in 0.70s`.
---

### en-de A2 `u25`-`u34` Practice Review Pass (2026-12-07)

Fresh-context review of `docs/content/practice/en-de/a2_unit25.yaml` through `a2_unit34.yaml` (completing 100% review coverage across all 30 realizations, 30 overlays, and 30 practice packs in `en-de` A2).

- **Root cause found across all 10 packs**:
  - `scripts/manifest.d/content/en-de-a2.txt` places expansion units `u95`-`u114` ahead of legacy `u25`-`u34`, so 60 shared `w_<token>` tags referenced by `a2_unit25`-`34.yaml` belong at backfill time to `u98`-`u114` rather than `u25`-`u34`. At checkpoint generation time, `_practice_unit_scope_check` reported **82 unit-scope violations** across the 10 packs (dead slots, below-3 recognition pools, under-6 `matching_pairs` pools, and a 2-template production tier shortfall in `u29`).
- **Fixes applied**:
  - Scoped every `tag_schema.agreement_tags.semantic`, `slot_presets`, and template slot strictly to unit-owned `w_<token>` tags in all 10 packs (`u25`: 11 kept / 7 dropped; `u26`: 11 kept / 3 dropped; `u27`: 14 kept / 1 dropped; `u28`: 8 kept / 9 dropped; `u29`: 7 kept / 7 dropped; `u30`: 12 kept / 5 dropped; `u31`: 10 kept / 7 dropped; `u32`: 8 kept / 5 dropped; `u33`: 6 kept / 8 dropped; `u34`: 6 kept / 8 dropped), achieving 79%-100% unit lexeme coverage, `>= 3` live templates per tier, and `2/2` lesson coverage in every tier across all 10 packs.
  - Re-anchored broken or dead `word_order`, `fill_in_blank`, and `translation` templates onto unit-owned tokens and aligned mismatched `lesson01`/`lesson02` `content_key`/`lesson_content_key` pairs (`u33` `lesson01.fill.015`; `u34` `lesson02.order.007`-`008` and `lesson01.fill.013`).
  - Fixed content and UX defects: removed awkward `w_teuer` from `u26` `"Ich finde die Bibliothek {item}."` (`order.006`), dropped redundant second `matching_pairs` templates on thin units (`u28`, `u29`, `u31`, `u32`, `u33`, `u34`) to prevent duplicate cards, fixed `u34` broken `order.010` (`"Sie können den Artikel zurückbekommen."` -> `"Ich möchte mein Geld {item}."`) and ambiguous `translate.020` (`"Unfortunately it does not work."` -> `"I would like to get my money back."`), eliminated nested parentheses on `fill_in_blank` cues (`u25.fill.011`, `u26.fill.012`, `u27.fill.011`, `u28.fill.011`, `u31.fill.012`-`013`, `u33.fill.013`), and isolated the `u31` case-duplicate `w_alternative` to `order.008` so recognition/matching/bare-translation pools remain disjoint.
  - Updated `feedback_frame` text to reflect the revised slots and marked `review.status: reviewed`, `review.fresh_context: "true"` in all 10 packs.
- **Follow-up outside scope** (`scripts/manifest.d/content/en-de-a2.txt` and `scripts/backfill_lexemes_en_de.py`, untouched in this wave):
  - Manifest ordering places `u98`-`u114` ahead of `u25`-`u34`, causing `u98`-`u114` to claim 60 shared A2 `w_<token>` tags (`w_Arzt`, `w_Bus`, `w_Café`, `w_Deutsch`, `w_Dienstag`, `w_Geld`, `w_Kassenbon`, `w_Minuten`, `w_Montag`, `w_Morgen`, `w_Problem`, `w_Stelle`, `w_Uhr`, `w_Verspätung`, `w_Wasser`, `w_Woche`, `w_Wochenende`, `w_Wohnung`, `w_Zug`, `w_aber`, `w_auch`, `w_brauchen`, `w_bringen`, `w_danach`, `w_dass`, `w_frei`, `w_für`, `w_gekauft`, `w_gern`, `w_gestern`, `w_gut`, `w_heute`, `w_jeden`, `w_kann`, `w_kaputt`, `w_kaufe`, `w_komme`, `w_kommt`, `w_können`, `w_leider`, `w_lese`, `w_manchmal`, `w_mitbringen`, `w_morgen`, `w_muss`, `w_möchte`, `w_nicht`, `w_seit`, `w_später`, `w_trinken`, `w_tun`, `w_umtauschen`, `w_verpasse`, `w_viel`, `w_weil`, `w_wieder`, `w_wohne`, `w_wohnen`, `w_zuerst`, `w_zurück`).
  - `u31` carries the case-duplicate pair `Alternative` (noun) / `alternative` (adjective).
  - Parenthetical explanations remain in shared glosses (`Anmeldung`, `finde`, `eröffnen`, `Tagen`, `fällt`, `Anschluss`, `unter`) where inline `({hint})` slots trigger nested parens unless overridden with literal frame cues.
- **Verification**:
  - Gate 1 (`scripts/compile_content.py practice-validate --pack docs/content/practice/en-de/a2_unit{25..34}.yaml`): exit `0`, `Validation complete: 0 error(s), 0 warning(s).`
  - Gate 2 (scoped `u25`-`u34` audit with `SPECS_LEN=3263`): `PUS_HITS=[]`, `PSC_HITS=[]`, `FIB_ERRS=[]`, `FIB_WARNS=[]`, `PCI_A=[]`, `PCI_B=[]`, `WO_UNIT_SELFREF=[]`, `WO_COURSE_SELFREF=[]`, `SLOT_REUSE=[]`, `SLOT_LANG=[]`, `SCHEMA_ISSUES=[]`, `REVIEW_ISSUES=[]`, `KEY_ALIGN_ISSUES=[]`, `NESTED_PAREN_ISSUES=[]`, `CASE_DUP_ISSUES=[]`; per-unit ALL coverage `79%`-`100%`, `L=2/2` and `>= 4` recognition / `>= 8` structured / `>= 4` production templates per pack; all fixed-sentence translations have `1` course-scope candidate.
  - Gate 3 (`scripts/_answer_leakage_check.py`): exit `0`, `answer-leakage: 0 hit(s) (172 allowlisted)`.
  - Gate 4 (`check_lexeme_lengths.check_specs` across 27 `backfill_lexemes*de*.py` sources): exit `0`, `checked 27 backfill sources, 0 problem(s)`.
  - Gate 5 (7-file pytest suite): exit `0`, `25 passed in 0.39s`.
---

### en-de B1 `u35`-`u44` Practice Review Pass (2026-12-07)

Fresh-context review of `docs/content/practice/en-de/b1_unit35.yaml` through `b1_unit44.yaml` (10 packs, 181 templates).

- **Fixes applied**:
  - Added **14 missing `(formal)` cues** on fixed-sentence English translation items whose German answers require `Sie`/`Ihnen`/`Ihre`: `u35` (`lesson01.translate.003`, `lesson02.translate.002`, `lesson03.translate.001`), `u36` (`lesson01.translate.003`, `lesson02.translate.001`), `u37` (`lesson01.translate.002`-`003`, `lesson02.translate.001`, `lesson03.translate.001`), `u38` (`lesson03.translate.001`), `u39` (`lesson02.translate.002`), `u41` (`lesson01.translate.003`, `lesson02.translate.002`), and `u43` (`lesson03.translate.002`).
  - Eliminated **18 nested-parenthesis `fill_in_blank` cues** (and simplified 1 verbose cue on `u39.lesson02.fill.002` `bitte` -> `(please)`) by replacing dynamic `({hint})` with clean literal cues and removing `slot_rendering`/`hint` slots: `u35` (`lesson02.fill.001`), `u36` (`lesson01.fill.001`, `lesson02.fill.001`-`002`), `u37` (`lesson02.fill.001`, `lesson03.fill.001`), `u38` (`lesson01.fill.002`, `lesson03.fill.001`), `u39` (`lesson02.fill.002`), `u40` (`lesson01.fill.001`, `lesson01.fill.003`, `lesson02.fill.001`), `u42` (`lesson02.fill.002`), `u43` (`lesson02.fill.001`, `lesson03.fill.001`-`002`), and `u44` (`lesson01.fill.001`, `lesson02.fill.001`-`002`).
  - Expanded natural `accepted_variants` on **10 translation templates**: `u38` (`lesson01.translate.003`, `lesson02.translate.001` `denn`/`weil` equivalents), `u39` (`lesson01.translate.002`-`003` `verantwortlich` and fronted PP), `u40` (`lesson01.translate.002`-`003`, `lesson03.translate.001` `Cafe` spelling variants), and `u42` (`lesson01.translate.002`, `lesson02.translate.001`-`002` `eine Pause` and clause-order variants).
  - Marked `review.status: reviewed`, `review.fresh_context: "true"` with dated review notes in all 10 packs.
- **Follow-up outside scope** (`scripts/backfill_lexemes_en_de.py`, untouched in this wave):
  - Shared B1 glosses containing parenthetical grammatical notes trigger nested parens whenever rendered via `({hint})` unless overridden with literal frame cues (`konnte`, `muss`, `müssen`, `dürfen`, `hätte`, `würde`, `keine`, `spart`, `denken`, `arbeitete`, `kam`, `sagte`, `hatte`, `fragte`, `gefragt`, `geantwortet`, `lernt`, `spricht`, `vergisst`, plus `u35` lexical case-pair `Sie` (`w_Sie`) / `sie` (`w_sie`)).
- **Verification**:
  - Gate 1 (`scripts/compile_content.py practice-validate --pack docs/content/practice/en-de/b1_unit{35..44}.yaml`): exit `0`, `Validation complete: 0 error(s), 0 warning(s).`
  - Gate 2 (scoped `u35`-`u44` audit across 181 templates): `PUS=0`, `PSC=0`, `FIB=0`, `PCI_A=0` (including `accepted_variants`), `PCI_B=0`, `WO_UNIT_SELFREF=0`, `WO_COURSE_SELFREF=0`, `SLOT_REUSE=0`, `SLOT_LANG=0`, `SCHEMA_ISSUES=0`, `REVIEW_ISSUES=0`, `KEY_ALIGN_ISSUES=0`, `NESTED_PAREN_ISSUES=0`, `GLOSS_DUP_ISSUES=0`, `MISSING_FORMAL_CUES=0`, `FIXED_TRANS_MULTI=0`.
  - Gate 3 (`scripts/_answer_leakage_check.py`): exit `0`, `answer-leakage: 0 hit(s) (172 allowlisted)`.
  - Gate 4 (`scripts/check_lexeme_lengths.py`): exit `0`, `check_lexeme_lengths: 194 backfill sources, 0 problems`.
  - Gate 5 (7-file pytest suite): exit `0`, `25 passed in 0.31s`.
---

### en-de B1 `u45`-`u53` Practice Review Pass (2026-12-07)

Fresh-context review of `docs/content/practice/en-de/b1_unit45.yaml` through `b1_unit53.yaml` (9 packs, 209 templates; completing 100% review coverage across all 19 `en-de` B1 practice packs).

- **Fixes applied**:
  - Added **8 missing `(formal)` cues** on fixed-sentence English translation items whose German answers require `Sie`/`Ihnen`/`Ihre`/`Ihrem`: `u45` (`lesson01.translate.003`, `lesson01.translate.005`, `lesson02.translate.001`-`002`), `u46` (`lesson02.translate.002`), `u47` (`lesson03.translate.002`), `u50` (`lesson02.translate.001`), and `u52` (`lesson02.translate.002`).
  - Eliminated **14 nested-parenthesis `fill_in_blank` cues** and replaced **2 imprecise gloss cues** (`u45.lesson01.fill.002` `Stelle` -> `(place)`, `u45.lesson01.fill.003` `schlecht` -> `(badly)`) by using clean literal cues and removing `slot_rendering`/`hint` slots across `u45` (`lesson01.fill.002`-`003`, `lesson02.fill.001`), `u46` (`lesson02.fill.001`), `u47` (`lesson02.fill.001`-`002`, `lesson03.fill.001`-`002`), `u48` (`lesson01.fill.001`-`002`, `lesson02.fill.002`), `u49` (`lesson03.fill.001`-`002`), `u52` (`lesson02.fill.001`), and `u53` (`lesson01.fill.001`, `lesson01.fill.003`).
  - Scoped shared-dictionary pool entries where unit sense differed: removed `w_Stelle` (`"job; position"` vs `"An Ihrer Stelle"`), `w_trinken`, and `w_sprechen` (`"(formal command)"` vs infinitives) from `u45` `p1`/`p2` (and unused `w_trinken`/`w_sprechen` from `tag_schema`), and removed `w_eröffnen` (`"to open (an account)"` vs opening a cafe) from `u48` `p1`/`p2`.
  - Aligned `u47.lesson01.translate.002` English source (`"I should have reported the heating earlier."`) with the unit realization and German target.
  - Expanded natural `accepted_variants` across **13 translation templates**: `u45` (`lesson02.translate.001` `Pausen`), `u46` (`lesson01.translate.003`), `u47` (`lesson03.translate.002` `nächstes Mal`), `u48` (`lesson01.translate.003`, `lesson03.translate.002`), `u49` (`lesson01.translate.002`-`003`, `lesson03.translate.001` `Cafe` spelling), `u50` (`lesson01.translate.002`-`003` `auch wenn` and clause order), `u51` (`lesson01.translate.003`, `lesson03.translate.001`), and `u52` (`lesson02.translate.001` `fünfzehn Uhr`).
  - Marked `review.status: reviewed`, `review.fresh_context: "true"` with dated review notes in all 9 packs.
- **Follow-up outside scope** (`scripts/backfill_lexemes_en_de.py`, untouched in this wave):
  - Shared-dictionary gloss mismatches (`Stelle`: `"job; position"` vs `"place"`, `trinken`/`sprechen`: `"(formal command)"` vs infinitives, `eröffnen`: `"to open (an account)"` vs opening a cafe, `ab`: `"off (completes a verb meaning to turn)"`, `vor`: `"before; to (in telling time)"`) and parenthetical B1 glosses (`sollten`, `angerufen`, `wünschte`, `kaputtgegangen`, `repariert`, `Mal`, `ziehen`, `eröffnen`, `ziehe`, `gelesen`, `wissen`, `passt`, `Kunde`, `arbeitet`) that force nested parens under `({hint})`.
- **Verification**:
  - Gate 1 (`scripts/compile_content.py practice-validate --pack docs/content/practice/en-de/b1_unit{45..53}.yaml`): exit `0`, `Validation complete: 0 error(s), 0 warning(s).`
  - Gate 2 (scoped `u45`-`u53` audit across 209 templates): `PUS=0`, `PSC=0`, `FIB=0`, `PCI_A=0` (including `accepted_variants`), `PCI_B=0`, `WO_UNIT_SELFREF=0`, `WO_COURSE_SELFREF=0`, `SLOT_REUSE=0`, `SLOT_LANG=0`, `SCHEMA_ISSUES=0`, `REVIEW_ISSUES=0`, `KEY_ALIGN_ISSUES=0`, `NESTED_PAREN_ISSUES=0`, `CASE_DUP_ISSUES=0`, `GLOSS_DUP_ISSUES=0`, `MISSING_FORMAL_CUES=0`, `FIXED_TRANS_MULTI=0`.
  - Gate 3 (`scripts/_answer_leakage_check.py`): exit `0`, `answer-leakage: 0 hit(s) (172 allowlisted)`.
  - Gate 4 (`check_lexeme_lengths.check_specs` across 27 `scripts/backfill_lexemes*de*.py` sources): exit `0`, `checked 27 backfill sources, 0 problem(s)`.
  - Gate 5 (7-file pytest suite): exit `0`, `25 passed in 0.30s`.
---

### en-de B2 `u01`-`u08` Practice Review Pass (2026-12-07)

Fresh-context review of `docs/content/practice/en-de/b2_unit01.yaml` through `b2_unit08.yaml` (8 packs, 151 templates; completing 100% review coverage across all 8 `en-de` B2 practice packs).

- **Fixes applied**:
  - Removed **40 corrupted or mismatched shared-dictionary anchors** from `&id001` recognition/production pools (and unused anchors from `tag_schema`) across all 8 packs: `u01` (`w_Beispiel`, `w_sparen`, `w_Kontakt`, `w_dagegen`, `w_daran`), `u02` (`w_kommen`, `w_Stau`, `w_stehen`, `w_genau`, `w_haben`, `w_gesprochen`, `w_steht`), `u03` (`w_kompliziert`, `w_scheint`, `w_gefällt`), `u04` (`w_regnete`, `w_eilig`, `w_dunkel`, `w_angekommen`, `w_ankam`, `w_wartete`, `w_nächsten`, `w_zuvor`, `w_abgefahren`, `w_kamen`, `w_schweren`), `u05` (`w_lieber`), `u06` (`w_gewissen`, `w_Grad`, `w_Umständen`, `w_unbedingt`, `w_Grunde`), `u07` (`w_geht`, `w_akzeptieren`, `w_zuzustimmen`, `w_Bedingung`, `w_geeinigt`), and `u08` (`w_Quellen`, `w_wie`, `w_belegt`).
  - Replaced **11 broken, nested-parenthesis, or whole-clause `({hint})` cues** on `fill_in_blank` items with clean literal cues and removed `slot_rendering`/`hint` slots: `u01.lesson04.fill.003`, `u02.lesson02.fill.003`, `u03.lesson04.fill.003`, `u04.lesson01/02/03.fill.003`, `u05.lesson06.fill.003`, `u06.lesson03.fill.003`, `u07.lesson02/03.fill.003`, and `u08.lesson02.fill.003`.
  - Fixed **29 `feedback_frame` defects**: completed truncated mid-sentence notes (`u01.lesson01.order.002`, `u01.lesson03.order.002`, `u04.lesson01.order.002`), removed a dangling card reference (`u03.lesson04.order.002`), corrected wrong or whole-sentence `X means Y` explanations, normalized `?.` / `..` punctuation (`u02`, `u04`, `u05`, `u06`), and stripped stray speaker prefixes (`Frau Vogel:`, `Jonas:`, `Felix:`) across `u01`, `u05`, `u06`, and `u07`.
  - Fixed translation register/determinacy cues (`(general you)` on `u01.lesson02/03.translate.004`, `(informal)` on `u05.lesson01.translate.004`, stripped `Frau Vogel:` prefix from `u01.lesson03.translate.004` frame) and expanded natural `accepted_variants` across **12 translation templates** (`u01` x3, `u02` x1, `u03` x2, `u04` x3, `u05` x1, `u06` x1, `u07` x1).
  - Converted `review:` to reviewed block metadata (`status: reviewed`, `fresh_context: "true"`, rewording legacy provenance notes to neutral phrasing) across all 8 packs.
- **Follow-up outside scope** (`scripts/backfill_lexemes_en_de.py`, untouched in this wave):
  - Corrupted, inverted, or whole-sentence B2 glosses (`dagegen`, `sparen`, `genau`, `gesprochen`, `Stau`, `stehen`, `steht`, `kompliziert`, `gefällt`, `scheint`, `ankam`, `abgefahren`, `kamen`, `schweren`, `regnete`, `angekommen`, `wartete`, `rief`, `lieber`, `Grad`, `unbedingt`, `gewissen`, `Umständen`, `Grunde`, `akzeptieren`, `zuzustimmen`, `Bedingung`, `geeinigt`, `geht`, `Quellen`, `belegt`, `wie`) plus unit case/gloss duplicates (`u02` `ihr`/`Ihr`, `u04` `Chef`/`rief` both `'boss'`, `u05` `Wären`/`wären` and `Wäre`/`wäre`, `u06` `Jede`/`jede`, `u08` `Worin`/`worin`).
- **Verification**:
  - Gate 1 (`scripts/compile_content.py practice-validate --pack docs/content/practice/en-de/b2_unit0{1..8}.yaml`): exit `0`, `Validation complete: 0 error(s), 0 warning(s).`
  - Gate 2 (scoped `u01`-`u08` audit across 151 templates): `PUS=0`, `PSC=0`, `FIB=0`, `PCI_A=0` (including `accepted_variants`), `PCI_B=0`, `WO_UNIT_SELFREF=0`, `WO_COURSE_SELFREF=0`, `SLOT_REUSE=0`, `SLOT_LANG=0`, `SCHEMA_ISSUES=0`, `REVIEW_ISSUES=0`, `KEY_ALIGN_ISSUES=0`, `NESTED_PAREN_ISSUES=0`, `POOL_CASE_DUP=0`, `POOL_GLOSS_DUP=0`, `DOUBLE_PUNCT_ISSUES=0`, `SPEAKER_PREFIX_ISSUES=0`, `FIXED_TRANS_MULTI=0`.
  - Gate 3 (`scripts/_answer_leakage_check.py`): exit `0`, `answer-leakage: 0 hit(s) (172 allowlisted)`.
  - Gate 4 (`check_lexeme_lengths.check_specs` across 27 `scripts/backfill_lexemes*de*.py` sources): exit `0`, `checked 27 backfill sources, 0 problem(s)`.
  - Gate 5 (7-file pytest suite): exit `0`, `25 passed in 0.32s`.
## 2026-12-07 — Fresh-context review: `en-de` C1 practice packs (`c1_unit01`–`c1_unit08`)

Branch: `content/review-de-c1-01-08-practice-20261207` (Draft PR #421).
Scope: 8 auto-derived `en-de` C1 practice packs (`docs/content/practice/en-de/c1_unit01.yaml` through `c1_unit08.yaml`), completing 100% of `en-de` C1 practice pack review (`en-de` A2, B1, B2, and C1 practice packs are now all `status: reviewed`, `fresh_context: 'true'`).

Defects found and fixed:
- **Case-insensitive pool duplicate (1):** `c1_unit06` had both `w_stellen` (verb) and `w_Stellen` (noun) in the shared `&id001` pool; removed `w_Stellen` from `&id001` and `tag_schema`.
- **Corrupted / mismatched shared-dictionary pool anchors (30 removed across 8 packs):**
  - `c1_unit01`: removed `w_Papier`, `w_sparen`, `w_sicher`, `w_heißt` (`w_sicher` also removed from `tag_schema`).
  - `c1_unit02`: removed `w_interessanter`, `w_gemeint`, `w_gegebener`, `w_Eigentlich`, `w_Zeilen` (`w_gemeint`, `w_gegebener`, `w_Eigentlich` also removed from `tag_schema`).
  - `c1_unit03`: removed `w_sinnvoll`, `w_weitergehen`, `w_Ernst` (`w_sinnvoll` also removed from `tag_schema`).
  - `c1_unit04`: removed `w_geht` from `tag_schema` and `&id001`.
  - `c1_unit05`: removed `w_Probleme`, `w_gewusst`, `w_günstigere`, `w_Nachhinein`, `w_halten` from `tag_schema` and `&id001`.
  - `c1_unit06`: removed `w_Punkt`, `w_bringen`, `w_Vortrag`, `w_Ausschlag`, `w_Bier`, `w_Zuständigkeitsbereich`, `w_Beispiel` from `&id001` (keeping `w_Ausschlag` and `w_Beispiel` in `tag_schema` for sentence anchors).
  - `c1_unit07`: removed `w_Worten`, `w_einig`, `w_zufolge` from `&id001` (keeping `w_einig` in `tag_schema` for `lesson02.translate.004`).
  - `c1_unit08`: removed `w_Kauf` (idiom gloss on bare noun) and `w_genau` (wrong gloss `'know'`) from `tag_schema` and `&id001`.
- **Broken, nested-parenthesis, or misleading `fill_in_blank` cues (8):** replaced `({hint})` with literal cues and removed `slot_rendering` + `hint` slots on `c1_unit01.lesson04.fill.003` (`(paper)`), `c1_unit03.lesson03.fill.003` (`(go on; continue)`), `c1_unit05.lesson03.fill.003` (`(been)`), `c1_unit06.lesson02.fill.003` (`(pose; ask)`), `c1_unit06.lesson03.fill.003` (`(decisive factor)`), `c1_unit06.lesson04.fill.003` (`(expressions)`), `c1_unit06.lesson06.fill.003` (`(example)`), and `c1_unit07.lesson01.fill.003` (`(reports)`).
- **Missing `(formal)` / register cues on `Sie` translations (4):** `c1_unit03.lesson03.translate.004` (`(formal, emphatic protest)`), `c1_unit06.lesson01.translate.005`, `c1_unit07.lesson01.translate.004`, and `c1_unit07.lesson05.translate.004`.
- **Truncated, uncapitalized, or misleading `feedback_frame` / translation `frame` text (30+):** completed truncated feedback across `c1_unit01`–`c1_unit04` and `c1_unit07.lesson04.translate.004`, capitalized lowercase English frames on `c1_unit02.lesson02.translate.004` and `c1_unit04.lesson01.translate.004`, and tightened gloss explanations on `c1_unit05.lesson03.order.002`, `c1_unit06.lesson03.order.002`, `c1_unit06.lesson03.fill.003`, `c1_unit07.lesson02.translate.004`, `c1_unit08.lesson02.translate.004`, and `c1_unit08.lesson03.order.002`.
- **Natural German word-order `accepted_variants` added (5):** `c1_unit01.lesson02.translate.004`, `c1_unit03.lesson06.translate.004`, `c1_unit04.lesson03.translate.004`, `c1_unit06.lesson01.translate.005`, and `c1_unit07.lesson02.translate.004`.
- **Review metadata:** updated all 8 packs to block `review:` with `status: reviewed`, `required_next_reviewer: native_speaker_review`, `fresh_context: 'true'`.

Verification (Gates 1-5):
- Gate 1 (`compile_content.py practice-validate` on `c1_unit01`–`c1_unit08`): `Validation complete: 0 error(s), 0 warning(s).`
- Gate 2 (scoped `c1_unit01`–`c1_unit08` audit): `PUS=0`, `FIB_errors=0`, `FIB_warnings=0`, `PCI_A=0`, `SCHEMA_ISSUES=0`, `REVIEW_ISSUES=0`, `KEY_ALIGN_ISSUES=0`, `NESTED_PAREN_ISSUES=0`, `POOL_CASE_DUP=0`, `POOL_GLOSS_DUP=0`, `SPEAKER_PREFIX_ISSUES=0`, `MISSING_FORMAL_CUES=0`.
## 2026-12-07 — Fresh-context review: `en-de` A1 practice packs (`a1_unit01`–`a1_unit10`)

Branch: `content/review-de-a1-01-10-practice-20261207` (Draft PR #422).
Scope: 10 curated `en-de` A1 practice packs (`docs/content/practice/en-de/a1_unit01.yaml` through `a1_unit10.yaml`).

Defects found and fixed:
- **Nested-parenthesis `fill_in_blank` cues (10):** replaced `({hint})` with clean literal cues and removed `slot_rendering` + `hint` slots where the shared lexeme gloss contained parenthetical notes:
  - `a1_unit01.lesson03.fill.004`: `(to you, informal)`
  - `a1_unit02.lesson04.fill.004`: `(come)`; `a1_unit02.lesson01.fill.005`: `(are called)`
  - `a1_unit04.lesson03.fill.004`: `(have)`
  - `a1_unit05.lesson03.fill.005`: `(at)`
  - `a1_unit06.lesson04.fill.012`: `(your, formal)`
  - `a1_unit07.lesson02.fill.012`: `(a)`; `a1_unit07.lesson04.fill.013`: `(comes to)`
  - `a1_unit10.lesson02.fill.010`: `(can)`; `a1_unit10.lesson04.fill.014`: `(turn off)`
- **Clean curated packs verified (3):** `a1_unit03`, `a1_unit08`, and `a1_unit09` had zero pool, cue, register, or feedback defects.
- **Review metadata:** updated all 10 packs to `status: reviewed`, `fresh_context: "true"`.

Verification (Gates 1-5):
- Gate 1 (`compile_content.py practice-validate` on `a1_unit01`–`a1_unit10`): `Validation complete: 0 error(s), 0 warning(s).`
- Gate 2 (scoped `a1_unit01`–`a1_unit10` audit): `PUS=0`, `FIB_E=0`, `FIB_W=0`, `NESTED=0`, `FORMAL=0`, `REV=0`, `SCHEMA=0`.
- Gate 3 (`_answer_leakage_check.py` with `CSafeLoader`): `answer-leakage: 0 hit(s) (172 allowlisted)`.
- Gate 4 (`check_lexeme_lengths.check_specs` over 27 `scripts/backfill_lexemes*de*.py` sources): `checked 27 backfill sources, 0 problem(s)`.
- Gate 5 (`pytest -q` over 8 practice/checker test suites): `25 passed in 0.28s`.
## 2026-12-07 — Fresh-context review: `en-de` A1 practice packs (`a1_unit11`–`a1_unit20`)

Branch: `content/review-de-a1-11-20-practice-20261207` (Draft PR #423).
Scope: 10 curated `en-de` A1 practice packs (`docs/content/practice/en-de/a1_unit11.yaml` through `a1_unit20.yaml`).

Defects found and fixed:
- **Nested-parenthesis `fill_in_blank` cues (7):** replaced `({hint})` with clean literal cues and removed `slot_rendering` + `hint` slots where the shared lexeme gloss contained parenthetical notes:
  - `a1_unit11.lesson02.fill.013`: `(learns)`
  - `a1_unit14.lesson02.fill.012`: `(takes)`; `a1_unit14.lesson02.fill.013`: `(drinks)`
  - `a1_unit16.lesson02.fill.013`: `(there)`
  - `a1_unit17.lesson02.fill.012`: `(has)`; `a1_unit17.lesson02.fill.013`: `(drink)`
  - `a1_unit18.lesson02.fill.012`: `(brings)`
- **Curly apostrophes normalized to straight ASCII (3):** `a1_unit11.lesson01.translate.015`, `a1_unit16.lesson02.translate.018`, and `a1_unit20.lesson01.fill.011`.
- **Clean curated packs verified (4):** `a1_unit12`, `a1_unit13`, `a1_unit15`, and `a1_unit19` had zero pool, cue, register, or feedback defects.
- **Review metadata:** updated all 10 packs to `status: reviewed`, `fresh_context: "true"`.

Verification (Gates 1-5):
- Gate 1 (`compile_content.py practice-validate` on `a1_unit11`–`a1_unit20`): `Validation complete: 0 error(s), 0 warning(s).`
- Gate 2 (scoped `a1_unit11`–`a1_unit20` audit): `PUS=0`, `FIB_E=0`, `FIB_W=0`, `NESTED=0`, `FORMAL=0`, `REV=0`, `SCHEMA=0`.
- Gate 3 (`_answer_leakage_check.py` with `CSafeLoader`): `answer-leakage: 0 hit(s) (172 allowlisted)`.
- Gate 4 (`check_lexeme_lengths.check_specs` over 27 `scripts/backfill_lexemes*de*.py` sources): `checked 27 backfill sources, 0 problem(s)`.
- Gate 5 (`pytest -q` over 8 practice/checker test suites): `25 passed in 0.27s`.
### 2026-12-07 — en-de A1 practice packs (a1_unit21-24, a1_unit54-59; fresh-context review, Wave 22)
Bug classes found:
- Answer-leaking / nested-parenthesis / misleading `fill_in_blank` `({hint})` cues (10 instances across 7 packs):
  - `a1_unit21.fill.012`: `({hint})` rendered `(M (medium size))` (answer-leaking + nested parens) -> literal `(medium size)`.
  - `a1_unit22.fill.011`: `({hint})` rendered `(yourself (formal); themselves)` -> literal `(yourself, formal)`.
  - `a1_unit23.fill.010`: `({hint})` rendered `(speak (formal command))` -> literal `(speak, formal command)`.
  - `a1_unit24.fill.009` & `fill.011`: nested parens `(with; by (means of))` and `(pays (he/she/it))` -> literal `(by / with)` and `(pays)`.
  - `a1_unit55.fill.021`, `fill.024`, `fill.027`: misleading/wrong-POS/nested hints `(big; great)` for person height, adverbial `(for a long time; long)` for hair length, and `(longer (before a plural noun))` -> literal `(tall)`, `(long)`, `(longer)`.
  - `a1_unit57.fill.024` & `a1_unit59.fill.021`: nested parens `(swims (he, she, it))` and `(looks (he, she, it))` -> literal `(swims)` and `(looks)`.
- Typography / target-language spelling (2 instances in `a1_unit23.translate.018`): straightened curly apostrophe in `o'clock` and restored missing acute accent in `Café` (matching `order.007` and `fill.012`).
- Clean packs (`a1_unit54`, `a1_unit56`, `a1_unit58`): 0 defects; marked `status: reviewed`, `fresh_context: "true"`.
New bug class discovered: no.
Instance count: 12 across 10 files.
### 2026-12-07 — en-de A1 practice packs (a1_unit60-71; fresh-context review, Wave 23)
Bug classes found:
- Answer-leaking / nested-parenthesis / contextually misleading `fill_in_blank` `({hint})` cues (5 instances across 4 packs):
  - `a1_unit60.fill.021`: `({hint})` rendered `(to study (at a university))` -> literal `(study at university)`.
  - `a1_unit61.fill.021` & `fill.024`: `({hint})` rendered `(eighteenth (after am))` and answer-leaking `(to be happy (as in sich freuen))` -> literal `(eighteenth)` and `(are happy)`.
  - `a1_unit63.fill.021`: `({hint})` rendered `(neighbour (male))` -> literal `(male neighbour)`.
  - `a1_unit70.fill.018`: bare `(more)` for `nicht mehr` -> literal `(anymore)`.
- Inaccurate grammar note (1 instance): `a1_unit67.fill.018` said `Tulpen is feminine: die Tulpen.` -> corrected to `Tulpen is plural: die Tulpen (singular: die Tulpe).`.
- Missing register cue (1 instance): `a1_unit69.translate.019` (`Wähle den Notruf!`) missing `(informal)` cue for du-imperative -> added `(informal)`.
- Clean packs (`a1_unit62`, `a1_unit64`, `a1_unit65`, `a1_unit66`, `a1_unit68`, `a1_unit71`): 0 defects; marked `status: reviewed`, `fresh_context: "true"`.
New bug class discovered: no.
Instance count: 7 across 12 files.
### 2026-12-07 — en-de A1 practice packs (a1_unit72-83; fresh-context review, Wave 24)
Bug classes found:
- Inaccurate plural-vs-feminine grammar feedback (2 instances):
  - `a1_unit77.order.025`: `Getränke is feminine: die Getränke.` -> `Getränke is plural: die Getränke (singular: das Getränk).` (singular is neuter).
  - `a1_unit82.translate.020`: `Gewichte is feminine: die Gewichte.` -> `Gewichte is plural: die Gewichte (singular: das Gewicht).` (singular is neuter).
- Clean packs (`a1_unit72`–`a1_unit76`, `a1_unit78`–`a1_unit81`, `a1_unit83`): 0 defects; marked `status: reviewed`, `fresh_context: "true"`.
New bug class discovered: no.
Instance count: 2 across 12 files.
### 2026-12-07 — en-de A1 practice packs (a1_unit84-94; fresh-context review, Wave 25 — completes 100% of en-de A1-C1 practice packs)
Bug classes found:
- Inaccurate plural-vs-feminine grammar feedback (1 instance): `a1_unit88.translate.023` said `Schauspieler is feminine: die Schauspieler.` -> `Schauspieler is plural here: die Schauspieler (singular: der Schauspieler).` (singular is masculine).
- Nested-parenthesis `fill_in_blank` `({hint})` cue (1 instance): `a1_unit94.fill.009` rendered `(basket (pet bed))` -> literal `(pet bed / basket)`.
- Clean packs (`a1_unit84`–`a1_unit87`, `a1_unit89`–`a1_unit93`): 0 defects; marked `status: reviewed`, `fresh_context: "true"`.
New bug class discovered: no.
Instance count: 2 across 11 files.
Verification: practice-validate 0 errors / 0 warnings; unit-scope 0 errors; fill-in-blank ambiguity 0 errors / 0 warnings; targeted practice/checker pytest 25 passed.

### Wave 26 — `en-fr` C1 practice packs (`c1_unit01`–`c1_unit08`, 8 packs)

- **Files reviewed:** `docs/content/practice/en-fr/c1_unit01.yaml` through `c1_unit08.yaml` (all marked `status: reviewed`, `fresh_context: 'true'`).
- **Defects fixed (41 edits across 6 units; `c1_unit06` and `c1_unit07` clean):**
  - **`c1_unit01`, `c1_unit03`, `c1_unit04`, `c1_unit05` (8 unit-wide templates each = 32):** removed mismatched `from the lesson on ...` suffixes on unit-wide choose/translate/match templates sharing the unit vocabulary pool.
  - **`c1_unit02` (`lesson01.fill.003`, `lesson01.translate.004`, `lesson02.order.002`, `lesson04.translate.004`, `lesson05.order.002`):** replaced `{hint}` English-gloss slot leakage with explicit cue `(great -- understated)` and corrected 4 misleading POS/participle/irony feedback glosses (`ton` noun vs. possessive, `Tu parles d'une réussite !`, feminine past participle `partie`, adjective `implicite`).
  - **`c1_unit03` (`lesson03.order.002`, `lesson06.order.002`):** trimmed stray speaker/register commentary from ironic delivery feedback and narrowed `registre` POS gloss to level of formality.
  - **`c1_unit08` (`lesson01.fill.003`, `lesson03.translate.004`):** replaced `{hint}` English-gloss slot leakage with explicit cue `(query / rhetorical inquiry)` and explained `la mise en relief` rather than isolated `mise`.
### Wave 28 — `en-it` C1 practice packs (`c1_unit01`–`c1_unit08`, 8 packs)

- **Files reviewed:** `docs/content/practice/en-it/c1_unit01.yaml` through `c1_unit08.yaml` (all marked `status: reviewed`, `fresh_context: 'true'`).
- **Defects fixed (31 edits across all 8 units):**
  - **`c1_unit01`, `c1_unit03`, `c1_unit04` (12 lesson-phrase templates):** corrected `from the lesson on <bare infinitive>` grammar to gerund form (`announcing`, `developing`, `making`, `sustaining`, `distinguishing`, `using formal Lei`, `softening`, `rewriting`, `conceding`, `qualifying`, `countering`, `preparing`).
  - **`c1_unit01`:** added `(informal)` and `(impersonal)` register cues on bike-commuting translations; added missing period and tightened aside wording on `Apro una piccola parentesi` feedback.
  - **`c1_unit02`:** clarified `male` (`non è male = not bad`), added `(informal)` register cue, and rewrote `Is the boss's observation correct?` as a direct question.
  - **`c1_unit03`:** added `(formal)` register cue on time request translation and disambiguated `spostare` and noun `controllo` POS glosses.
  - **`c1_unit04`:** completed truncated feedback ending (`before countering.`) across 3 templates and replaced `{hint}` slot leakage on `lesson05.fill.003`.
  - **`c1_unit05`, `c1_unit06`, `c1_unit08`:** replaced `{hint}` slot leakage with explicit English grammatical/gender cues on 4 `fill_in_blank` templates and added an explicit `piccioni` idiom cue in `c1_unit06`.
  - **`c1_unit07`:** disambiguated noun `studio` (study vs. I study) and contextual `quadro` (overview or picture vs. painting).
### Wave 27 — `en-es` C1 practice packs (`c1_unit01`–`c1_unit08`, 8 packs)

- **Files reviewed:** `docs/content/practice/en-es/c1_unit01.yaml` through `c1_unit08.yaml` (all marked `status: reviewed`, `fresh_context: 'true'`).
- **Defects fixed (80+ edits across all 8 units):**
  - **All 8 units (5 unit-wide templates each = 40):** normalized `feedback_frame` to `'{item} is one of this unit''s words.'` (removing ungrammatical bare-verb phrases in `c1_unit01` and mismatched unit-wide lesson attribution).
  - **Hint leakage (`c1_unit01`–`c1_unit08`, 18 `fill_in_blank` templates):** removed `slot_rendering: {hint: english_gloss}` and `hint:` slots across all 18 templates, replacing them with explicit inline English grammatical/register/idiom/non-cognate cues in `frame.text` (`quiere decir`, `ser`, `tener razón`, `en pie`, `por favor`, negative `tú` subjunctive commands, etc.).
  - **Register, feedback & cue fixes:** added explicit `formal usted` / `singular` cues (`c1_unit03`) and `informal tú` cues (`c1_unit05`–`c1_unit08`), fixed truncated English cue (`c1_unit01` `lesson03.translate.004`), punctuated `c1_unit02` `lesson03.translate.004`, repaired 8 lowercase gloss-note splices (`c1_unit01`–`03`), repaired mixed-language `the intereses comerciales` feedback (`c1_unit07`), and clarified `registro`, `aun así`, noun `pasado`/`hecho`, and 3sg `espera` feedback glosses while flagging upstream POS/backfill items (`pasado`, `hecho`, `espera`, `registro`, `trato`, `usan`, `total`, `sigue`, `esté`, `pie`, `pena`, `calques`, `bajo`, `echar`, `técnico`, `pierdas`, `omitas`, `función`, `cambien`, `deja`) for lexeme follow-up.
### Wave 29 — `en-pl` C1 practice packs (`c1_unit01`–`c1_unit08`, 8 packs)

- **Files reviewed:** `docs/content/practice/en-pl/c1_unit01.yaml` through `c1_unit08.yaml` (all marked `status: reviewed`, `fresh_context: 'true'`).
- **Defects fixed:**
  - **All 8 units (10 unit-wide templates each = 80):** normalized `feedback_frame` to `'{item} is one of this unit''s words.'` (removing false single-lesson provenance claims).
  - **`c1_unit01` (`lesson01.order.003`):** replaced placeholder feedback (`Taught phrase for this C1 move.`) with learner-facing explanation (`*Na początek* means "to begin with" and opens your first point.`).
  - **Mis-glossed pool tokens excluded from unit-wide semantic pools (10 occurrences each across schema + unit-wide templates):** `c1_unit01` (`w_zespół`, `w_zmiana`), `c1_unit02` (`w_odpowiada`, `w_rozmowy`), `c1_unit06` (`w_może`, `w_czworo`), `c1_unit08` (`w_stać`), leaving 17–36 verified candidates per unit (`>= 6` floor) and flagging those 7 upstream lexeme glosses for follow-up.
### Wave 30 — `en-ro` C1 practice packs (`c1_unit01`–`c1_unit08`, 8 packs)

- **Files reviewed:** `docs/content/practice/en-ro/c1_unit01.yaml` through `c1_unit08.yaml` (all marked `status: reviewed`, `fresh_context: 'true'`).
- **Defects fixed:**
  - **All 8 units (76 unit-wide choose/listen/translate templates + 30 `matching_pairs` templates):** removed false/mismatched `"from the lesson on ..."` provenance claims (`'{item} is one of this unit''s words.'`) and replaced runtime-suppressed `"Match each Romanian word..."` instructions (`backend/app/practice/service.py` `_FEEDBACK_SUPPRESS_RULES`) with `'These Romanian words come from the unit on <Unit Title>.'`.
  - **Sentence & feedback repairs:** re-anchored `c1_unit02` `lesson01.order.003` (`w_chiar` -> `w_aprobăm`), `c1_unit03` `lesson01.fill.004` to Lesson 1 (`w_clarific`) while expanding fragment feedback on `lesson04.order.002`, `c1_unit04` `lesson01.order.003` comma splice and `lesson02.order.003` (`w_tocmai` -> `w_etapă`), and `c1_unit05` `lesson04.order.002` (`w_urmă` -> `w_ipoteza`).
  - **Unit-pool exclusions & upstream lexeme follow-ups:** removed mismatched-sense, wrong-POS, and parens-stripped formal tags from `*id001` pools (`c1_unit01`: `w_programul`, `w_pierd`, `w_lucreze`; `c1_unit02`: `w_chiar`, `w_limpede`, `w_spună`; `c1_unit03`: `w_imediat`, `w_analizați`, `w_transmiteți`, `w_primiți`; `c1_unit04`: `w_tocmai`, `w_aveți`, `w_propus`; `c1_unit05`: `w_urmă`, `w_ales`, `w_regret`, `w_era`; `c1_unit06`: `w_sunt`, `w_pot`; `c1_unit07`: `w_cer`, `w_calendarul`; `c1_unit08`: `w_zilnic`, `w_clar`, `w_susțineți`), documenting upstream fixes needed in `scripts/backfill_lexemes_en_ro.py` and `scripts/lexdata/en_ro_b2c1.json`.
### Wave 31 — `en-ru` C1 practice packs (`c1_unit01`–`c1_unit08`, 8 packs)

- **Files reviewed:** `docs/content/practice/en-ru/c1_unit01.yaml` through `c1_unit08.yaml` (all marked `status: reviewed`, `fresh_context: 'true'`).
- **Defects fixed:**
  - **All 8 units (40 unit-wide templates + 8 `matching_pairs` templates):** normalized unit-wide MC/listen feedback (`'{item} is one of this unit''s words.'`) and translation feedback (`'The Russian word is {item}.'`, removing untranslated Russian in `c1_unit05` `lesson02.listen.001`), and replaced runtime-suppressed `Match each Russian word...` instructions with `'All six words come from this unit.'`.
  - **Sentence, quote, and feedback fixes:** replaced all non-ASCII guillemets with straight ASCII quotes (`c1_unit03`, `c1_unit06`, `c1_unit07`); completed truncated feedback frames (`c1_unit01` `L139`/`L190`, `c1_unit05` `L113`/`L126`/`L152`, `c1_unit07` `L113`/`L126`), fixed capitalization/punctuation/fragments (`c1_unit02` `L113`, `c1_unit05` `L139`, `c1_unit06` `L190`, dangling reference `c1_unit06` `L94`); added `accepted_variants: [снова]` (`c1_unit02` `lesson02.fill.003`); replaced confusing `{hint}` placeholders with explicit inline `(as)`/`(simply)`/`(was)` cues (`c1_unit03`, `c1_unit05`); re-anchored ambiguous sentence slots (`c1_unit02` `w_опять`/`w_человек`, `c1_unit04` `w_стабильность`).
  - **Pool exclusions & upstream lexeme follow-ups:** excluded mismatched-sense/idiom tags from `*id001` (`w_работе`, `w_есть`, `w_говоря`, `w_сделал`, `w_дня`, `w_как`, `w_просто`, `w_обязательно`, `w_месте`, `w_одной`, `w_тогда`, `w_было`, `w_работу`, `w_покладая`, `w_спустя`, `w_домашние`, `w_можно`, `w_место`) and scoped `c1_unit08` translation slots away from unmarked formal/plural items (`w_готовы`, `w_поддержите`, `w_подпишите`), documenting upstream C1 `GLOSS_OVERRIDES`/numeral POS items in `scripts/backfill_lexemes_en_ru.py`.
### Wave 32 — `en-ar` C1 practice packs (`c1_unit01`–`c1_unit08`, 8 packs)

- **Files reviewed:** `docs/content/practice/en-ar/c1_unit01.yaml` through `c1_unit08.yaml` (all marked `status: reviewed`, `fresh_context: 'true'`).
- **Defects fixed:**
  - **All 8 units (96 unit-wide choose/listen/translate templates + 44 `matching_pairs` templates):** normalized unit-wide `feedback_frame`s to `'{item} is one of this unit''s words.'` (removing false/mismatched lesson claims and un-asterisked RTL lesson titles) and replaced runtime-suppressed `Match each Arabic word...` instructions with `'Each Arabic word pairs with its English meaning from this unit''s lessons.'`.
  - **Defective/accusative/proclitic pool exclusions (removed across all schema and template semantic lists per file):** `c1_unit01` (`w_حلا`, `w_عمليا`, `w_للعودة`, `w_بالحل`, `w_وتبين`, leaving 36), `c1_unit02` (`w_تفهم` [wrong POS noun vs 3fs verb], `w_يبدو` [he looks vs it seems], `w_والسياق`, `w_وتحتاج`, leaving 31), `c1_unit03` (`w_للتأخير`, `w_للحاجة`, `w_ونقدر`, `w_ونحتاج`, `w_والهدف`, `w_حضرة`, leaving 25), `c1_unit04` (`w_مهما`, leaving 31), `c1_unit05` (`w_لكنا` [B1 overwrite], `w_جدولا`, `w_مختلفا`, `w_بنتيجة`, `w_ولكان`, leaving 29), `c1_unit06` (`w_يدا`, `w_قرارا`, `w_واضحا`, `w_بخيط`, leaving 32), `c1_unit07` (`w_للمدير`, leaving 26), `c1_unit08` (`w_متابعة` [stripped A1 following vs follow-up], `w_لمستقبل`, leaving 26).
  - **Upstream lexeme & derivation follow-ups:** documented `GLOSSES_B1 > B2C1_NEW` precedence collisions (`غير`, `لكنا`, `إن`, `الماضي`, `أخرى`) and Layla `she` vs `it` subject cues in `scripts/backfill_lexemes_en_ar.py` / `scripts/lexdata/en_ar_b2c1.json`.
## Wave 33 -- `en-hi` C1 practice packs (`c1_unit01`--`c1_unit08`, fresh-context review 2026-12-07)

- **Scope & outcome:** Fresh-context review of `docs/content/practice/en-hi/c1_unit01.yaml` through `c1_unit08.yaml`. Updated `review` metadata to `status: reviewed`, `fresh_context: 'true'`, `required_next_reviewer: native_speaker_review`.
- **Feedback leakage & verbosity:** Stripped lesson-title hints from all 80 unit-wide `feedback_frame` lines (`10` per pack) and shortened all 32 repetitive `matching_pairs` `feedback_frame` lines (`4` per pack) to unit-grounded phrasing.
- **Anchored sentence model feedback (`c1_unit08` `lesson01.order.003`):** Clarified rhetorical-question model feedback to tie `लक्ष्य` ("goal") explicitly to the lesson's question frame.
- **Upstream generator / backfill follow-ups recorded (not mutated in practice-only wave):**
  - `GLOSSES_B1 > B2C1_NEW` precedence collisions in `en-hi` lexeme glossing and missing backfill entries for `रखें`, `रहती`, `समझ`, `जाता`, `लें`, `बढ़ें`, `बड़े`.
  - `derive_target.py` sentence-filter handling of Devanagari danda (`।`) and nukta orthography mismatches (`मज़बूत`, `तेज़`) remain upstream content-pipeline follow-ups.
## Wave 34 -- `en-fr` B2 practice packs (`b2_unit01`--`b2_unit08`, fresh-context review 2026-12-07)

- **Scope & outcome:** Fresh-context review of `docs/content/practice/en-fr/b2_unit01.yaml` through `b2_unit08.yaml`. Updated `review` headers to `status: reviewed`, `fresh_context: 'true'`, `required_next_reviewer: native_speaker_review`.
- **Feedback leakage & verbosity:** Stripped lesson-title answer leakage from all 40 unit-wide `feedback_frame` lines (`5` per pack) and shortened all 8 repetitive `matching_pairs` `feedback_frame` lines (`1` per pack).
- **Answer-leaking `fill_in_blank` hints removed (`35` templates):** Removed `slot_rendering: {hint: english_gloss}` and duplicate `hint:` slots across all 35 `fill_in_blank` items (`u01`: 5, `u02`: 4, `u03`: 5, `u04`: 4, `u05`: 4, `u06`: 5, `u07`: 5, `u08`: 3), replacing `({hint})` with non-leaking contextual English cues.
- **Speaker prefix removal & dialogue grounding:** Removed residual `Mathieu: `, `Inès: `, and `Lefebvre: ` speaker prefixes from standalone practice frames/feedback across `u01`–`u04`, `u06`, and `u07`.
- **Truncated / inaccurate feedback & register repairs:** Fixed truncated feedback in `u05 T[9]` (`Veuillez agréer...`) and `u08 T[6]` (`en ligne = ...`), fixed wrong person/mood analysis in `u07 T[19]` (`Je vous écoute` instead of informal command), corrected `u07 T[12]` (`rattraper`), `u03 T[15]` (`plu`), and splice notes across `u01`, `u02`, `u04`, `u05`, `u08`, added explicit `(informal)`/`(formal)` register markers on `u01 T[14]`, `u05 T[8]`, `u07 T[14]`, and `u07 T[17]`, and added valid `accepted_variants` (`u01 T[14]`, `u03 T[16]`, `u05 T[8]`, `u06 T[11]`, `u06 T[14]`, `u07 T[8]`).
- **Pool cleanup & upstream backfill POS follow-ups:** Excluded unmotivated auxiliaries and function tokens from `w_` pools (`u01` `w_bref`/`w_revanche`; `u02` `w_fait`; `u04` `w_avait`/`w_ensuite`; `u05` `w_écrit` sentence pool; `u06` `w_part`; `u07` `w_écoute`/`w_crains`/`w_marché`/`w_quelque`; `u08` `w_même` sentence pool/`w_attends`/`w_ensemble`/`w_ligne`). Kept existing pack POS tags aligned with `scripts/backfill_lexemes_en_fr.py` for `arrivé` (`adjective` in `u04`), `calme` (`u04`), `huit` (`u04`), `écrit` (`noun` in `u05`), and `même` (`adverb` in `u08`) pending synchronized backfill POS cleanup.
## Wave 35 -- `en-es` B2 practice packs (`b2_unit01`--`b2_unit08`, fresh-context review 2026-12-07)

- **Scope & outcome:** Fresh-context review of `docs/content/practice/en-es/b2_unit01.yaml` through `b2_unit08.yaml`. Updated `review` metadata to `status: reviewed`, `fresh_context: 'true'`, `required_next_reviewer: native_speaker_review`.
- **Feedback leakage & verbosity:** Stripped lesson-title answer leakage and `?.` punctuation from all 40 unit-wide `feedback_frame` lines (`5` per pack) and replaced all 8 suppressed `matching_pairs` `feedback_frame` lines (`1` per pack).
- **Speaker prefixes & truncated/awkward prose:** Removed stray `Mateo: ` / `Elena: ` speaker prefixes across `u01`, `u02`, `u04`, `u06`, `u07`, `u08`, fixed `u04 lesson04.fill.003` prose, and fixed `u01 lesson02.order.002` punctuation.
- **Wrong-POS / wrong-sense anchors & leaked `({hint})` cues:** Re-anchored `u02` (`contesta` -> `teléfono`, `tenga` -> `excusa`, `perdido` -> `haya`), `u03` (`mal` -> `postre`, `hecho` -> `excelente`), `u04` (`siete` -> `eran`, `mañana` -> `importante`, `fin` -> `empezado`), and `u07` (`siempre` -> `limpies`, `compras` -> `regalo`); replaced leaking/cognate `({hint})` glosses in `u07 lesson02.fill.003` (`(sorry)`), `u08 lesson03.fill.003` (`(same)`), and `u08 lesson04.fill.003` (`(disagreement)`), and repaired wrong sense/mood feedback in `u01`, `u02`, `u03`, `u05`, `u08`.
- **Register cues & `accepted_variants`:** Added explicit `(informal)`/`(formal)` markers on `u01 lesson06.translate.004`, `u05 lesson01.translate.004`, `u07 lesson01.translate.004`, and `u07 lesson03.translate.004`, plus valid subject/gender/synonym/preposition `accepted_variants` across `u01`, `u02`, `u04`, `u05`, `u06`, `u07`, `u08`.
- **Unit pool exclusions & upstream backfill follow-ups:** Excluded wrong-sense, wrong-POS, idiom-bound, and register-stripped tokens from unit `*id001` pools (`u01`: 4, `u02`: 6, `u03`: 5, `u04`: 3, `u05`: 7, `u06`: 5, `u07`: 7, `u08`: 6). Recorded upstream `scripts/backfill_lexemes_en_es.py` B2 gloss/POS override gap (A1/A2/B1 sense/POS inheritance and cross-unit B2 `display_gloss` collisions) for generator-level follow-up.
## Wave 36 -- `en-it` B2 practice packs (`b2_unit01`--`b2_unit08`, fresh-context review 2026-12-07)

- **Scope & outcome:** Fresh-context review of `docs/content/practice/en-it/b2_unit01.yaml` through `b2_unit08.yaml`. Updated `review` metadata to `status: reviewed`, `fresh_context: 'true'`, `required_next_reviewer: native_speaker_review`.
- **Feedback leakage & verbosity:** Stripped lesson-title answer leakage and `?.` double punctuation from all 40 unit-wide `feedback_frame` lines (`5` per pack) and replaced all 8 suppressed `matching_pairs` `feedback_frame` lines (`1` per pack).
- **Typo, register, speaker prefix & prose repairs:** Removed stray `Sam:` / `Elena:` prefixes across `u01`, `u04`, `u05`, `u06`, and `u07`; fixed `is il` typos in `u04 lesson04.order.002` and `lesson04.translate.004`, missing separator after `(formal)` in `u05 lesson03.fill.003` and `lesson03.translate.004`, missing period in `u08 lesson05.order.002`, and clunky fragment punctuation in `u01 lesson01.translate.004` and `u01 lesson04.order.002`.
- **Re-anchored sentence slots & `({hint})` cognate removal:** Re-anchored `u01 lesson02.order.002` (`w_tempo` -> `w_inoltre`), `u02 lesson02.order.002` (`w_deve` -> `w_traffico`), `u04 lesson06.order.002` (`w_sei` -> `w_capisco`), `u07 lesson01.fill.003` (`w_weekend` -> `w_volentieri` with non-cognate `(with pleasure)` cue), and `u07 lesson04.order.002` (`w_paghi` -> `w_metà`); corrected duplicate `display_gloss` / mood phrasing in `u07 lesson03.order.002` (`prenoti`).
- **Unit pool exclusions & upstream backfill follow-ups:** Excluded wrong-POS/sense/register/unused tokens from unit `*id001` pools (`u01` `w_pesi`, `w_tempo`; `u02` `w_deve`, `w_può`, `w_essersi`; `u03` `w_inizio`, `w_alto`; `u04` `w_chiamo`, `w_sei`; `u07` `w_pulisca`, `w_paghi`, `w_prenoti`, `w_voglia`; `u08` `w_aspetto`, `w_aspettare`, `w_piacere`). Logged missing B2 `GLOSS_OVERRIDES` / `POS_OVERRIDES` in `scripts/backfill_lexemes_en_it.py` and `scripts/lexdata/en_it_b2c1.json` mood/register/sense fixes (`essersi`, `prenoti`, `voglia`, `paghi`, `pulisca`, `aspettare`) for synchronized generator cleanup.
## Wave 37 -- `en-pl` B2 practice packs (`b2_unit01`--`b2_unit08`, fresh-context review 2026-12-07)

- **Scope & outcome:** Fresh-context review of `docs/content/practice/en-pl/b2_unit01.yaml` through `b2_unit08.yaml`. Updated `review` metadata to `status: reviewed`, `fresh_context: 'true'`, `required_next_reviewer: native_speaker_review`.
- **Feedback leakage & suppression:** Stripped lesson-title answer leakage and `?.` double punctuation across all 40 unit-wide `feedback_frame` lines (`5` per pack) and replaced all 8 suppressed `matching_pairs` `feedback_frame` lines (`1` per pack).
- **`fill_in_blank` hints, speaker prefixes & truncation:** Removed `({hint})`, `slot_rendering: {hint: english_gloss}`, and duplicate `hint` slots across all 33 `fill_in_blank` templates in favor of clean inline cues; stripped stray `Ewa:` / `Marek:` prefixes across `u01`--`u07`; restored truncated `feedback_frame` text in `u02 lesson04.order.002` and `u05 lesson01.translate.004`.
- **Self-reference, duplicates, grammar & variant coverage:** Fixed `u01 lesson01.order.002` self-reference (`w_praca` -> `w_lepsza`); fixed duplicate/wrong-POS `u02 lesson01.translate.005` (`w_może`), false formal-register note on `musi` (`u02 lesson02.order.002`), inaccurate `'he'` subject glosses on `odniósł` (`u03`) and `odjechał` (`u04`), and Lesson 2/6 duplicates in `u04` (`lesson02.fill.003` and `lesson02.translate.004`); added register/gender cues and missing `accepted_variants` (`wyszłam`, `Ten film`, `Państwo`, clitics, and word-order variants).
- **Unit pool exclusions & upstream backfill follow-ups:** Excluded `w_kierunek` (`u01`), `w_padać` (`u04`), `w_przyszły` (`u05`), and `w_wysoka`/`w_osiemnaście` (`u08`), pruned unused `tag_schema` entries (`L10`) and inflected/fragment pool duplicates from `*id001`, and recorded upstream `scripts/backfill_lexemes_en_pl.py` / `scripts/lexdata/en_pl_b2c1.json` follow-ups (`kierunek`, `domu`, `oszczędzać`, `może`, `musi`, `mógłby`, `miał`, `odniósł`, `padać`, `odjechał`, `przyszły`, `mają`, `mogą`, `widzenia`, `zmywać`, `wysoka`, `osiemnaście`, `sprzeczni`) plus carried native flags (`u08` `Są sprzeczni co do ceny`, `u04` `podczas gdy`, `u05` `Czy byłoby możliwe, żeby pomóc?`, `u07` `jeśli ty zmyjesz`).
## Wave 38 -- `en-ro` B2 practice packs (`b2_unit01`--`b2_unit08`, fresh-context review 2026-12-07)

- **Scope & outcome:** Fresh-context review of `docs/content/practice/en-ro/b2_unit01.yaml` through `b2_unit08.yaml`. Updated `review` metadata to `status: reviewed`, `fresh_context: 'true'`, `required_next_reviewer: native_speaker_review`. Verified comma-below Romanian diacritics (`ș`/`ț`, zero cedillas).
- **Feedback leakage & suppression:** Stripped lesson-title answer leakage and `?.` double punctuation across unit-wide `feedback_frame` lines (`T[0..5]`, including `u02`, `u05`, `u06`, `u07`, `u08`) and replaced all 8 suppressed `matching_pairs` `feedback_frame` lines (`1` per pack).
- **`fill_in_blank` hints, speaker prefixes & cue accuracy:** Removed `({hint})`, `slot_rendering: {hint: english_gloss}`, and duplicate `hint` slots across all 28 `fill_in_blank` templates in favor of clean inline cues; stripped stray `Mihai:` / `Ana:` speaker prefixes across `u01`, `u02`, `u03`, `u07`, and `u08`; fixed misleading/leaking cues such as `(exchange)` -> `(by contrast)` (`u01`), `(to rain)` -> `(it was raining)` and target-leaking `(car repair shop)` (`u04`), `(I ask)` -> `(please)` and `(they write)` -> `(I am writing)` (`u05`), and `(to go)` -> `(works)` (`u07`).
- **Deduplication, grammar & variant coverage:** Resolved exact sentence duplicates across lessons (`u01 T[18]`, `u02 T[10]/T[15]`, `u03 T[6]`, `u07 T[8]`, `u08 T[9]/T[14]/T[15]`), corrected false gloss feedback on `spune` (`u03 T[9]`) and `plăcut` (`u03 T[15]`), added formal/informal register cues (`u01`, `u05`, `u08`), and added missing `accepted_variants` (`el`/`ea`, `Asta`/`e`, `la un liceu`, `E bun`).
- **Unit pool exclusions & upstream backfill follow-ups:** Pruned unused/defective `w_` pool tokens from `*id001` (`L21`) and unused tags from `tag_schema` (`L10`), clearing all candidate floors (`6/3/1`), and logged upstream `scripts/backfill_lexemes_en_ro.py` (`21` A1/A2/B1 overrides: `economisesc`, `poate`, `sună`, `putea`, `spune`, `plăcut`, `tocmai`, `ploua`, `ușor`, `stricat`, `întâi`, `face`, `scriu`, `învață`, `merge`, `păcate`, `ocup`/`ocupați`/`ocupe`, `data`, `mare`, `serviciu`/`serviciul`, `fel`) and `scripts/lexdata/en_ro_b2c1.json` (`7` entries: `economisiți`, `tot`, `presupunere`, `lunea`, `voluntariatul`, `dovedit`, `contraziceți`) follow-ups.
## Wave 39 -- `en-ru` B2 practice packs (`b2_unit01`--`b2_unit08`, fresh-context review 2026-12-07)

- **Scope & outcome:** Fresh-context review of `docs/content/practice/en-ru/b2_unit01.yaml` through `b2_unit08.yaml`. Updated `review` metadata to `status: reviewed`, `fresh_context: 'true'`, `required_next_reviewer: native_speaker_review`. Confirmed zero combining acute stress marks and straight ASCII quotes throughout.
- **Feedback leakage & suppression:** Stripped lesson-title answer leakage and `?.` double punctuation from unit-wide `feedback_frame` lines (`T[0..5]`) and replaced all 8 suppressed `matching_pairs` `feedback_frame` lines (`1` per pack).
- **`fill_in_blank` hints, typography & speaker prefixes:** Removed `({hint})`, `slot_rendering: {hint: english_gloss}`, and duplicate `hint` slots across `fill_in_blank` templates in all 8 units in favor of clean inline cues (fixing weather/sense cues on `u04` `шёл` and `u06` `стоит`); stripped stray speaker prefixes across `u01`, `u02`, `u05`, `u06`, and `u07`; restored truncated `u05 lesson03` feedback; converted `u08` guillemets to straight ASCII double quotes.
- **Self-reference, duplicates, grammar & variant coverage:** Fixed self-references on `u01` (`работа`) and `u02` (`может`); broke duplicate sentence templates in `u03` (`lesson01.order` / `lesson05.order`) and `u06` (`lesson01.fill` / `lesson03.order`); corrected inaccurate glosses in feedback (`u03` `как`, `u07` `счёт`); added missing `ё`, pronoun, gender, register, and word-order `accepted_variants`.
- **Unit pool exclusions & upstream backfill follow-ups:** Pruned unused/oblique/register-stripped/wrong-POS/wrong-sense `w_` tokens from `*id001` (`L21`) and unused tags from `tag_schema` (`L10`), clearing all candidate floors (`6/3/1`), and logged upstream `scripts/backfill_lexemes_en_ru.py` / `scripts/lexdata/en_ru_b2c1.json` follow-ups (`можно`, `правда`, `хватает`, `больше`, `более`, `может`, `быть`, `слова`, `как`, `года`, `согласен`, `шёл`, `неделе`, `проблем`, `стоит`, `стоить`, `обязательно`, `должна`/`должны`, `счёт`, `прийти`, `устроим`, `триста`, `высокая`, `другу`, `цену`).
## Wave 40 -- `en-ar` B2 practice packs (`b2_unit01`--`b2_unit08`, fresh-context review 2026-12-07)

- **Scope & outcome:** Fresh-context review of `docs/content/practice/en-ar/b2_unit01.yaml` through `b2_unit08.yaml`. Updated `review` metadata to `status: reviewed`, `fresh_context: 'true'`, `required_next_reviewer: native_speaker_review`.
- **Feedback leakage & suppression:** Stripped lesson-title answer leakage across all 40 unit-wide `feedback_frame` lines (`T[0,1,2,4,5]`), fixed `?.` double punctuation in `u05 T[0]`, and replaced all 8 suppressed `matching_pairs` `feedback_frame` lines (`suppress=8 -> 0`).
- **Production-tier floor & re-anchoring:** Resolved baseline `usc=2` unit-scope production-tier deficit by adding `lesson04.translate.004` in `u07` and `lesson02.translate.004` in `u08`; re-anchored `u08 lesson01.order.003` from `w_الدراسة` to `w_التركيز`.
- **`fill_in_blank` hints, duplicates, prefixes & truncation:** Replaced `({hint})`, `slot_rendering: {hint: english_gloss}`, and duplicate `hint` slots across all 32 `fill_in_blank` templates with clean inline cues (fixing wrong-sense/gender cues including `u03 القصة`, `u02 مغلق`, `u01 يرى`, `u06 الشخصية`); replaced 6 duplicate Arabic sentences across `u03`, `u05`, `u06`, and `u07`; stripped 9 stray `Yusuf:` / `Layla:` prefixes; completed 4 truncated `feedback_frame` lines (`u03 T[15]`, `u05 T[10,15]`, `u08 T[10]`); fixed `u06 T[14]` false `although` claim; added `accepted_variants` for hamza omission (`أ/إ/آ -> ا`), feminine agreement (`متأكدة`/`سعيدة`), VSO/SVO order, optional `أنا`, and `قد`/`ربما` / `لكنني`/`لكني`.
- **Unit pool exclusions & upstream backfill follow-ups:** Excluded clitics, bound MWE fragments, stripped/colliding inflections (`رائع`/`رائعا`), and wrong-sense homographs (`القصة`, `الدراسة`, `الرسالة`, `قرأت`) from `*id001` (`L21`) and pruned unused tags from `tag_schema` (`L10`), clearing all candidate floors (`6/3/1`). Logged `scripts/backfill_lexemes_en_ar.py` precedence bug (`GLOSSES_B1` unpacking after `B2C1_NEW`, affecting `الرغم`, `بالإضافة`, `متأكدا`, `قرأت`), `scripts/lexdata/en_ar_b2c1.json` homograph/POS fixes (`القصة`, `الدراسة`, `تحسّن`, `قرأت`, `الرسالة`, `تقول`, `تكون`/`كانت`, `الوقت`, `إقناعا`, `الشخصية`, definite `الـ` prefixes, `مقال`), and shadda/tanwin pack-derivation filter checks.
### 2026-12-07 - en-hi B2 practice review (Wave 41, fresh-context review; branch content/review-hi-b2-01-08-practice-20261207)
Scope: `docs/content/practice/en-hi/b2_unit01.yaml` through `b2_unit08.yaml`
(8 files, fresh-context audit against `docs/content/realizations/hi/b2_unit01..08_*.yaml`,
`docs/content/overlays/en-hi/b2_unit01..08.yaml`, `scripts/backfill_lexemes_en_hi.py`,
`scripts/lexdata/en_hi_b2c1.json`, and `backend/app/review/grading.py`).

Summary of fixes:
- Headers (`review:`, line 6): updated all 8 packs to `status: reviewed`,
  `fresh_context: 'true'`, `required_next_reviewer: native_speaker_review`, and
  `2026-12-07` notes.
- Pool (`*id001`) & `tag_schema` pruning: pruned wrong-sense A1/B1 carryover
  homographs (`चलता`, `होता`, `पूरा`, `लगा`, `होगा`, `अनुमान`, `थोड़ा`, `पूरी`,
  `देखता`, `मिले`, `लगते`, `सीधे`, `बढ़ा`), MWE/aspect fragments (`पता`, `कुल`,
  `मिलाकर`, `भारी`, `पड़ते`, `पड़ना`, `रूप`, `रहा`, `लगाना`, `तरह`, `रही`, `चली`,
  `बजने`, `लें`, `करता`, `पड़ता`, `पहुँचा`, `बढ़ने`), oblique/plural doublets
  (`लोगों`, `सहकर्मियों`, `हिस्से`, `संदेशों`, `फैसले`, `मूल्यों`, `किराए`), bare
  stems (`छूट`, `भूल`, `घबरा`, `भेज`, `बाँट`, `देख`), and stripped inflections
  to clean pools (U1 `47->24`, U2 `31->17`, U3 `28->20`, U4 `19->12`, U5 `43->22`,
  U6 `39->29`, U7 `34->22`, U8 `24->17`), pruning unused `w_` entries from
  `tag_schema` while retaining required sentence-slot tags (`159` total).
- Missing sentence drills & fallback clones: `scripts/derive_target.py:2695`
  skipped Devanagari danda `।` (`U+0964`) statements (`0` baseline sentence
  drills in U3/U4/U6/U7; duplicated questions in U1/U8; `2` duplicates and
  `({hint})` + duplicate `hint:` slot in U5) and padded `T[6..]` with `104`
  unit-wide clones. Replaced all `104` clones and `4` duplicate sentences with
  `81` single-lexeme sentence templates (`15` `word_order`, `37` `fill_in_blank`,
  `29` `translation`) across lessons 01-06.
- Feedback & punctuation hygiene: stripped `"from the lesson on <title>."` leaks
  (including Devanagari lesson titles in U6), fixed `?.` double punctuation in
  U2/U4, stripped `Priya:` prefixes in U5/U8, fixed `u02` `तुम`-fem note
  (`आईं` -> `आई`), and replaced all `48` suppressed `matching_pairs`
  `feedback_frame` strings.

Follow-ups outside pack scope: `scripts/derive_target.py:2695` (`[.!?।]` danda
sentence support for `hi`); `backend/app/review/grading.py:60` (add `\u0964` to
`INTERNAL_PUNCTUATION`); `scripts/backfill_lexemes_en_hi.py:2859,2862-2869`
(`B2C1_NEW` precedence over `GLOSSES_B1` plus unit-specific overrides for the
homographs above); `scripts/lexdata/en_hi_b2c1.json` (`किराए` oblique gloss and
fragment tagging); `docs/content/overlays/en-hi/b2_unit06.yaml:22-34` (translate
Devanagari lesson titles into English); and nukta/chandrabindu consistency pass
across `docs/content/realizations/hi/b2_unit01..08_*.yaml`.

Verification: `compile_content.py practice-validate --direction en-hi` (`0`
errors/warnings), `/tmp/gate2_check.py en-hi` (`packs=8, usc=0, fib=0, slot_floor=0`),
`/tmp/verify_pack_integrity.py en-hi` (`packs=8, self_ref=0, suppress=0`), and
### 2026-12-07 - en-fr B1 practice review (Wave 42, fresh-context review; branch content/review-fr-b1-25-34-practice-20261207)
Scope: `docs/content/practice/en-fr/b1_unit25.yaml` through `b1_unit34.yaml`
(10 files, fresh-context audit against `docs/content/realizations/fr/b1_unit25..34_*.yaml`,
`docs/content/overlays/en-fr/b1_unit25..34.yaml`, and `scripts/backfill_lexemes_en_fr.py`).
### 2026-12-07 - en-es B1 practice review (Wave 44, fresh-context review; branch content/review-es-b1-26-35-practice-20261207)
Scope: `docs/content/practice/en-es/b1_unit26.yaml` through `b1_unit35.yaml`
(10 files, fresh-context audit against `docs/content/realizations/es/b1_unit*.yaml`,
### 2026-12-07 - en-es B1 practice review (Wave 45, fresh-context review; branch content/review-es-b1-36-44-practice-20261207)
Scope: `docs/content/practice/en-es/b1_unit36.yaml` through `b1_unit44.yaml`
(9 files, fresh-context audit against `docs/content/realizations/es/b1_unit*.yaml`,
`docs/content/overlays/en-es/b1_unit*.yaml`, `scripts/backfill_lexemes_en_es.py`,
and `backend/app/review/grading.py`).

Summary of fixes:
- Headers (`review:`, line 6): updated all 10 packs to `status: reviewed`,
  `fresh_context: 'true'`, `required_next_reviewer: native_speaker_review`, and
  `2026-12-07` notes.
- Duplicate sentences & FIB cues: eliminated all `33` duplicate target-sentence
  groups across exercise types (including u33 triple duplicate and u31 adjacent
  `word_order` duplicates) and replaced all `22` `({hint})` + duplicate `hint:`
  FIB slots with plain inline English cues `(cue)`.
- Feedback, grammar & variants: aligned sentence-level `feedback_frame` strings
  with `*French*` italics to match each exercise (removing *lui*/*leur*/*pouvoir*
  errors in u25, regret vs prohibition swaps in u26, passive *avoir* claims in
  u32, past backshift claims on present items in u33, and subjunctive claims on
  future items in u34); fixed ungrammatical variants in u26 (`Tu dois apportes`,
  `Je ne dois pas j'oublie`), capitalization in u27 (`j'irai`), false friend
  `'warned'` / `'the boss'` -> `'the chef'` (u30/u31/u32), English calques in u34,
  and gender-agreement `accepted_variants` in u32/u34 while dropping no-op/comma
  variants in u29/u33/u34.
- Pools & `tag_schema` sync: resolved `display_gloss()` collisions (`'long'` in
  u28, `'ready'` in u29), removed synonym overlaps (`w_aurais`/`w_j'aurais` u25,
  `w_puis`/`w_ensuite` u30) and elided word-filter collision in u25, split bare-word
  `translation` pools (`tr1`/`tr2`), integrated `w_rien`/`w_d'autre` in u33
  (`L10` `9->10`), and kept `tag_schema` in exact sync (`L10`: u25 `34->32`, u30
  `22->21`, u33 `9->10`).

Follow-ups outside pack scope: stale A1/A2 carryover glosses in
`scripts/backfill_lexemes_en_fr.py` (`dis`, `demande`, `demander`, `pendant`,
`point`, `suite`), POS/tokenization fixes (`arrivée` u30, `neuf` u26, elided
fragments), and comparing `display_gloss()` in runtime `_same_gloss_lexemes`
(`backend/app/practice/service.py`).

Verification: `compile_content.py practice-validate --pack ...` (`0` errors/warnings),
`/tmp/gate2_check.py en-fr` (`packs=10, usc=0, fib=0, slot_floor=0`),
`/tmp/verify_pack_integrity.py en-fr` (`packs=10, self_ref=0, suppress=0`), and
### 2026-12-07 - en-fr B1 practice review (Wave 43, fresh-context review; branch content/review-fr-b1-35-43-practice-20261207)
Scope: `docs/content/practice/en-fr/b1_unit35.yaml` through `b1_unit43.yaml`
(9 files, fresh-context audit against `docs/content/realizations/fr/b1_unit35..43_*.yaml`,
`docs/content/overlays/en-fr/b1_unit35..43.yaml`, and `scripts/backfill_lexemes_en_fr.py`).

Summary of fixes:
- Headers (`review:`, line 6): updated all 9 packs to `status: reviewed`,
  `fresh_context: 'true'`, `required_next_reviewer: native_speaker_review`, and
  `2026-12-07` notes.
- Duplicate sentences & FIB cues: eliminated all `41` duplicate target-sentence
  groups across exercise types (including triple duplicates in u35-u39/u41-u42
  and a 5-way duplicate in u43) and replaced all `27` `({hint})` + duplicate
  `hint:` FIB slots with clean inline English cues `(cue)` (re-anchoring u42
  `T[6]` to `w_réunion` to avoid French/English `suggestion` self-reference).
- Feedback, grammar & variants: aligned sentence-level `feedback_frame` strings
  with `*French*` italics (fixing ungrammatical `*de s'entraîner*` with *tu*
  in u37 `T[15,17,20]`), completed subordinate fragment `T[3]` and fixed
  `'Even if'` -> `'Even though'` (`T[7]`) and spurious `, donc.` (`T[18]`) in
  u40, clarified `(the oven)` in u36 and `'you (formal)'` in u42, and added
  masc. `fier` and polite conditional *je souhaiterais* variants in u41.
- Pools & `tag_schema` sync: resolved `display_gloss()` collisions (`'to train'`
  for `m'entraîner`/`t'entraîner` in u37 `mat_2`, `'learned'` for `appris`/`apprise`
  in u43 `rec1_1`/`mat_2`), excluded stale A2 `w_raté` (`'missed'`) from u37
  pools while keeping `'failed'` (`anc_12` `T[9]`), added bare-word `tr*` pools
  in u35-u42, and kept `L10` `tag_schema` and `slot_presets` in exact 1:1 sync.

Follow-ups outside pack scope: `scripts/backfill_lexemes_en_fr.py` (`B1_REGLOSS`
for `raté` u37 `'failed; missed'`, context-scoped `emploi`/`par` u35, numeric
POS for `quinze`/`deux`/`trois` u39, `m'a`/`t'a` POS parity u43, elided tokens),
and comparing `display_gloss()` in runtime `_same_gloss_lexemes`
(`backend/app/practice/service.py`).

Verification: `compile_content.py practice-validate --pack ...` (`0` errors/warnings),
`/tmp/gate2_check.py en-fr` (`packs=9, usc=0, fib=0, slot_floor=0`),
`/tmp/verify_pack_integrity.py en-fr` (`packs=9, self_ref=0, suppress=0`), and
- Suppressed feedback & asterisk formatting (`17 -> 0`): replaced all 10 `choose.001`
  `'Pick the meaning of the word.'` frames and 7 `match.001` `'Match the ...'`
  frames with non-instructional summary explanations, and wrapped inline Spanish
  spans in `*asterisks*`.
- Duplicate cloning (`40 groups -> 0`) & FIB cues (`48 -> 0`): rewrote every cloned
  `fill_in_blank`, `word_order`, and `translation` template (and fixed identical
  translation items in u35 `T[13]`/`T[16]`) into distinct neutral international
  Spanish B1 sentences; replaced all 48 `({hint})` + duplicate `hint:` FIB slots
  with inline English cues `(english)` and single `item` slots.
- Pools, variants & `tag_schema` pruning: pruned cross-unit B1 tags `w_llega`
  and `w_trae` from u34 (`L10` `6 -> 4`); resolved `display_gloss()` parenthetical
  stripping ambiguities in bare-word `translation` pools (`p3`/`p_tr` across
  u26-u34, preventing `'had'` collision in u28); lifted u26 recognition coverage
  (`3/4 -> 4/4` lessons) and added missing `u27`/`u30`/`u32` pool items; clarified
  `(informal)` cues in u30/u32; added `-se`/`hubiera`/`le`/subordinate-pronoun
  and clause-order `accepted_variants` while dropping 2 redundant `Yo` variants
  in u35.

Follow-ups outside pack scope: numeral POS tagging for `cinco` (`u32`) and missing
`lesson04` glosses/lexemes in u33-u35 (`scripts/backfill_lexemes_en_es.py`,
overlays/realizations); comparing `display_gloss()` inside `_same_gloss_lexemes`
(`backend/app/practice/service.py:359`); and splitting subordinating conjunctions
in `optional_subject_pronoun_only_difference` (`backend/app/review/grading.py:525`).

Verification: `compile_content.py practice-validate --pack ...` (`0` errors/warnings),
`/tmp/gate2_check.py en-es` (`packs=10, usc=0, fib=0, slot_floor=0`),
`/tmp/verify_pack_integrity.py en-es` (`packs=10, self_ref=0, suppress=0`), and
- Headers (`review:`, line 6): updated all 9 packs to `status: reviewed`,
  `fresh_context: 'true'`, `required_next_reviewer: native_speaker_review`, and
  `2026-12-07` notes.
- Suppressed feedback & asterisk formatting (`15 -> 0`): replaced all 9 `choose.001`
  `'Pick the meaning of the word.'` frames and 6 `matching_pairs` frames starting
  with `'Match the vocabulary of the ...'` with explanatory summaries, and
  wrapped inline Spanish citations in `*asterisks*`.
- Duplicate cloning (`29 groups -> 0`) & FIB cues (`46 -> 0`): rewrote every cloned
  sentence (including 5x clones in u39/u44) plus u37 `T[11]` (exact clone of `T[8]`
  with false `'for él'` explanation on `nadie respondió`) into distinct neutral
  international Spanish B1 sentences; removed all 46 duplicate `hint:` slots and
  `({hint})` placeholders in favor of inline English cues `(english)`.
- Cross-unit leaks, pools, register & variants: pruned cross-unit B1 tags from
  `slot_presets` and `tag_schema` (`u41` `w_trabajo` `8->7` replaced by `w_aunque`;
  `u43` `w_reunión` `9->8`; `u44` `w_oficina` & `w_trabajo` `8->6`), closed `u42`
  recognition `lesson03` gap (`3/4 -> 4/4` via `w_esto`), added curated `p_tr`
  bare-word `translation` pools excluding stripped-gloss ambiguities (`u36, u37,
  u38, u42, u44`), added `(female speaker)`/`(informal)`/`(formal)`/`(masculine)`
  cues and gender-neutral `bien` in u36 `T[16]`, dropped 3 redundant `yo` variants
  in u40/u41 and less-polite `¿Puedes...?` variants in u42, and added post-`si`/
  `Ojalá`/adverb pronoun and overlay-matched variants.

Follow-ups outside pack scope: numeral POS fallback on `ocho` (`u39`), `dos` (`u40`),
`tres` (`u43`) and A1 carryover gloss on preterite `hablamos` (`u40`) in
`scripts/backfill_lexemes_en_es.py`; duplicated `en` in `u44` `order_relativa`
and key/person mismatch `probablemente_lloveremos` in `u39` realizations; and
conjunction-aware optional subject splitting (`si`, `ojalá`, fronted adverbs)
in `backend/app/review/grading.py:525`.

Verification: `compile_content.py practice-validate --pack ...` (`0` errors/warnings),
`/tmp/gate2_check.py en-es` (`packs=9, usc=0, fib=0, slot_floor=0`),
`/tmp/verify_pack_integrity.py en-es` (`packs=9, self_ref=0, suppress=0`), and
Gate 5 8-module `pytest` suite (`25 passed`).

### Wave 46 — Italian B1 (`en-it`) practice pack review (`b1_unit35`–`b1_unit44`, 10 packs / 151 templates)
- **Reviewer model:** fresh-context read-only review (`review.status: reviewed`, `fresh_context: 'true'`, `required_next_reviewer: native_speaker_review`).
- **Defects resolved:**
  1. **Suppressed `matching_pairs` feedback (`9/10` packs):** replaced `'Match ...'` instruction strings on `lesson01.match.001` in `b1_unit35`, `36`, `38`–`44` (eliminating generic `'Match the vocabulary of the unit.'` in `u42`–`u44`) with concise content-helpful feedback (`verify_pack_integrity.py` `suppress: 9 -> 0`).
  2. **Legacy `fill_in_blank` hint slots (`43` templates across `10/10` packs):** removed deprecated `({hint})` placeholders, `slot_rendering: {hint: english_gloss}`, and duplicate `hint:` slots; replaced with unambiguous inline English cues in parentheses.
  3. **Clone padding (`25` IT clone groups + `7` EN duplicate cue groups):** replaced up to `5x` cloned Italian sentences (`u36`, `u42`, `T[15]` combination clone in `u40`) and identical English cues (`u37`, `u41`–`u44`) with distinct, taught-vocabulary contexts.
  4. **`display_gloss()` stripping & cross-unit B1 homographs (`12` tokens):** excluded stripped/homograph items (`w_modo`, `w_riceva`, `w_consegni`, `w_firmi`, `w_arrivasse`, `w_d'accordo`, `w_arrivato`, `w_consegnato`, `w_chiamato`, `w_trovato`, `w_alle`, `w_chiesto`) from bare-word `translation` (`slot_rendering: english_gloss`) while retaining `2/2` lesson coverage (`P` coverage lifted in `u35` `44%->56%`, `u36` `50%->75%`, `u38` `62%->85%`, `u39` `53%->60%`).
  5. **`accepted_variants`, register/gender cues & taught vocabulary:** grade-checked 77 `accepted_variants` via `grading.py::grade()` (`14` redundant post-comma/clause-initial `io`/`noi` variants pruned, post-adverb `io` and overlay synonyms `avesse ricevuto`, `Dovevo...`, `permette di`, `rimango`/`sto`, `mail`/`e-mail`, `comincia`, `studio italiano`, `Vado in stazione` retained/added); added `(male speaker)` (`u40 T[5]`, `u42 T[10..11]`) and `(informal)` (`u39 T[12]`) cues; replaced untaught `riesco`->`posso` (`u42 T[13]`), `Penso`->`Elena pensa` (`u38 T[8]`), and moved sentence-initial `{item}` mid-sentence (`u37 T[7]`, `u39 T[15]`, `u40 T[8..9]`).
### Wave 47 — Italian B1 (`en-it`) practice pack review (`b1_unit45`–`b1_unit53`, 9 packs / 168 templates)
- **Reviewer model:** fresh-context read-only review (`review.status: reviewed`, `fresh_context: 'true'`, `required_next_reviewer: native_speaker_review`, completing all `en-it` B1 packs).
- **Defects resolved:**
  1. **Suppressed `matching_pairs` feedback (`14` across `8/9` packs):** replaced `'Match ...'` instruction strings in `b1_unit45`, `46`, `48`–`53` with concise content-helpful feedback (`verify_pack_integrity.py` `suppress: 14 -> 0`).
  2. **Legacy `fill_in_blank` hint slots (`34` templates):** removed deprecated `({hint})` placeholders, `slot_rendering: {hint: english_gloss}`, and duplicate `hint:` slots; added unambiguous inline English cues (`u45 T[15]` `(thought / suggestion)` avoiding cognate leak).
  3. **Clone padding (`37` IT + `26` EN clone groups):** replaced all `2x`–`5x` cloned Italian frames and duplicate English cues with distinct, taught-vocabulary sentences.
  4. **`display_gloss()` stripping & B1 homographs (`12` stripped + `2` B1 collisions):** excluded stripped/homograph items from bare-word `translation` (`slot_rendering: english_gloss`) while retaining `2/2` lesson coverage and lifting `P` coverage across `8/9` packs (`u47` holds `5/5 = 100%`).
  5. **`accepted_variants`, capitalization, register cues & hygiene:** grade-checked `120` variants via `grading.py::grade()` (`14` redundant/duplicate variants pruned; post-adverb pronoun and idiomatic synonyms retained/added); fixed `12` sentence-initial lowercase renderings; added `(informal)`, `(male speaker)`, and `(female)` cues; replaced untaught `frasi`->`fatti` (`u51 T[13]`) and cleared the baseline banned-word hit (`u52 T[6]` `'In short'`).
### Wave 48 — Polish B1 (`en-pl`) practice pack review (`b1_unit01`–`b1_unit10`, 10 packs)
- **Reviewer model:** fresh-context read-only review (`review.status: reviewed`, `fresh_context: 'true'`, `required_next_reviewer: native_speaker_review`).
- **Defects resolved:**
  1. **Suppressed `matching_pairs` feedback (`22 -> 0`):** rewrote all 22 `Match the vocabulary...` strings (and added `U08 l01.match.001`) into concise grammar/usage feedback (`verify_pack_integrity.py` `suppress: 22 -> 0`).
  2. **Legacy `fill_in_blank` placeholders (`38 -> 0`):** removed deprecated `({hint})`, `slot_rendering: {hint: english_gloss}`, and duplicate `hint:` slots across U01–U10, replacing them with unambiguous inline English cues (`U03 fill.001` `(issue)` avoiding self-reference).
  3. **Duplicate PL/EN clones, capitalization & `grade()` variants:** eliminated all duplicate Polish/English frames (`140+` groups) and sentence-initial lowercase renderings (`68 -> 0`), pruned variants already graded `'correct'` by `grading.py::grade(language_code='pl')` while retaining genuine `-bym`/`-byś`, aspect, and gender forms, fixed broken/untaught variants, and added `(informal)` cues in U04/U06.
  4. **`display_gloss()` collisions & lesson coverage:** split colliding gender/case pairs across separate `multiple_choice`/`listen_select` slots, curated bare-word `translation` pools (`4/4` P-tier lesson coverage via sentence translations), and restored missing U07/U08 Structured lesson coverage (`3/4 -> 4/4` lessons in both units).
  5. **Metadata, YAML anchors & `L10` sync:** updated `review:` metadata, straight ASCII quotes (`curly=0`, `banned=0`, YAML booleans `0`), and kept `&pN`/`*pN` `slot_presets` synced with `L10`.
### Wave 49 — Polish B1 (`en-pl`) practice pack review (`b1_unit11`–`b1_unit19`, 9 packs)
- **Reviewer model:** fresh-context read-only review (`review.status: reviewed`, `fresh_context: 'true'`, `required_next_reviewer: native_speaker_review`, completing all `en-pl` B1 packs).
- **Defects resolved:**
  1. **Suppressed `matching_pairs` feedback (`18 -> 0`):** rewrote all 18 `'Match the vocabulary...'` strings into concise grammar/usage feedback (`verify_pack_integrity.py` `suppress: 18 -> 0`).
  2. **Legacy `fill_in_blank` placeholders (`24 -> 0`):** removed deprecated `{hint}` placeholders, `slot_rendering: {hint: english_gloss}`, and duplicate `hint:` slots across U11–U19, replacing them with unambiguous inline English cues.
  3. **Clone padding, capitalization & `grade()` cleanup:** broke duplicate PL/EN frames (`593 -> 0` hygiene failures), fixed `40` lowercase canonical/variant starts, pruned `grade(language_code='pl')`-redundant and `'almost'` variants, and removed untaught tokens (`czynszu` -> taught `zapłacić czynsz` in U12; pruned `aby`, `nadal`, `tobie`, `ostatni`/`spóźniony`/`zbytnio`).
  4. **`display_gloss()` collisions & lesson coverage:** split within-slot homographs across U13/U16/U17, curated bare-word `translation` pools, added `w_mnie` R/P coverage in U12 (`100%` lexemes), and added U11/U12/U14/U15/U17/U18/U19 Structured `fill.001`/`order.001` (`100%` lexeme-bearing lesson coverage across R, S, P in all 9 packs).
  5. **Metadata & `L10` sync:** cleaned baseline banned nouns from `review.notes` (U13/U15/U16), updated `review:` metadata, straight ASCII quotes (`curly=0`, `banned=0`), and synchronized `&pN`/`*pN` `slot_presets` with `L10`.
### Wave 50 — Romanian B1 (`en-ro`) practice pack review (`b1_unit01`–`b1_unit10`, 10 packs)
- **Reviewer model:** fresh-context read-only review (`review.status: reviewed`, `fresh_context: 'true'`, `required_next_reviewer: native_speaker_review`).
- **Defects resolved:**
  1. **Romanian cedillas, curly quotes & banned word (`1,203 -> 0` fails):** replaced all `55` cedilla lines (`U+015F`/`U+0163`/`U+015E`/`U+0162`) with comma-below `ș`/`ț`/`Ș`/`Ț` (`cedilla=0`), cleared `438` curly-quote lines (`curly=0`), and replaced `10` banned role nouns in `b1_unit08` `lesson04` feedback (`banned=0`).
  2. **Suppressed `matching_pairs` feedback (`56 -> 0`):** replaced all `56` `'Match the words taught in...'` strings with non-imperative grammar and vocabulary feedback (`verify_pack_integrity.py` `suppress: 56 -> 0`).
  3. **Legacy `fill_in_blank` `{hint}` placeholders (`68 -> 0`) & cognate self-references:** replaced deprecated `({hint})`, `slot_rendering: {hint: english_gloss}`, and `hint:` slots with trailing inline English cues; updated cognate cues `(client)->(customer)`, `(IT)->(tech support)`, `(email)->(electronic message)` (`self_ref=0`).
  4. **Within-slot & bare-word `display_gloss()` collisions:** split ambiguous `choose`/`listen`/`match` pools in U01–U03, U06, U07, U10 (`+b1_unit10 lesson01.003`/`translate.005`/`order.003`/`fill.003`), curated bare-word `translation` pools across B1/A1/A2 homographs (`P` `49.4%..76.0%`, all lexeme-bearing lessons `P > 0`).
  5. **`"voi"` future-auxiliary variant bug & capitalization:** pruned broken `"voi"`-dropped variants (`U09`/`U10`), fixed lowercase starts (`U01`, `U03`, `U08`), synced `L10` tags, and updated `review:` metadata.
### Wave 51 — Romanian B1 (`en-ro`) practice pack review (`b1_unit11`–`b1_unit19`, 9 packs)
- **Reviewer model:** fresh-context read-only review (`review.status: reviewed`, `fresh_context: 'true'`, `required_next_reviewer: native_speaker_review`, completing all `en-ro` B1 packs).
- **Defects resolved:**
  1. **Romanian cedillas, curly quotes & lowercase starts (`660 -> 0` fails):** replaced all `42` cedilla lines (`U+015F`/`U+0163`/`U+015E`/`U+0162`) with comma-below `ș`/`ț`/`Ș`/`Ț` (`cedilla=0`), normalized `268` curly-quote lines (`curly=0`, `banned=0`), and fixed lowercase canonical/variant starts (`u12`, `u13`).
  2. **Suppressed `matching_pairs` feedback (`43 -> 0`):** rewrote all `43` `'Match the words taught in...'` strings (plus `6` split matching templates) into concise grammar/usage feedback (`suppress=0`).
  3. **Deprecated FIB `{hint}` slots (`35 -> 0`):** migrated all `35` legacy `{hint}` templates (plus new `u14.lesson05.fill.001`) to unambiguous trailing inline English cues (`self_ref=0`).
  4. **Within-slot & bare-word `display_gloss()` collisions:** split unit/lesson `choose`/`listen`/`match` pools (`+18` templates across `u11`, `u15`, `u17`, `u19`), filtered stripped/homograph/misglossed `u11.nouă` tokens from bare-word `translation` (`P` `63.0%..90.0%`).
  5. **Coverage, variants & register cues:** added missing hyphenated tokens and `lesson05` templates in `u14` (`0/1 -> 1/1` R/S/P), pruned redundant/non-tile variants (`u16`), broke `Aș {item} mai mult.` clones and added `(female speaker)` (`u17`), added `(formal)` (`u18`), aligned `u11` EN/RO cue, synced `L10`, and updated `review:` metadata.
- **Gates (post-fix):** Gate 1 `practice-validate` `0 error(s), 0 warning(s)`; Gate 2 `0/0/0`; Integrity `self_ref=0, suppress=0`; Gate 5 `25 passed`.
---

## Wave 52 Fresh-Context Practice Review (`en-ru` B1 Units 35-44, 2026-12-07)

- **Scope:** `docs/content/practice/en-ru/b1_unit35.yaml` through `b1_unit44.yaml` (10 files; `ALL=184/184` lexemes covered across all 10 units).
- **Fixes applied:**
  - Replaced all 24 suppressed `'Match the words ...'` `matching_pairs` feedback strings with descriptive feedback (`suppress 24 -> 0`).
  - Removed deprecated `({hint})` placeholders, duplicate `hint:` slots, and `slot_rendering` across 26 baseline `fill_in_blank` templates, replacing them with clean inline parenthetical English cues.
  - Rewrote broken `b1_unit35` `lesson01.order.001` (`'вы сказать, что документ готов?'` -> `'Дима, вы можете сказать, где офис?'`), fixed post-period lowercase in `b1_unit36` `lesson03.order.001`, broke all 18 within-unit cloned sentence groups (including triple clones in `u36`, `u41`, `u42`), and fixed mixed-language feedbacks in `u35` and `u42`.
  - Audited `display_gloss()` bare-word safety (`19/184` safe across B1/A1/A2): narrowed bare-word `translation` pools to safe tokens (`u35, u37, u38, u39, u40, u42, u44`), removed unsafe bare-word `translation` pools (`u36, u41, u43`), added contextual sentence translations (`45-70%` P-tier coverage, `100%` R/S/P lesson coverage), split colliding twins across distinct slots, kept letter-prefixed prepositions (`в`, `с`, `у`) out of R/Match pools while covering them in `fill_in_blank`/contextual sentences, fixed lowercase sentence starts, added explicit `(formal)`/`(informal)`/`(male speaker)`/`(female speaker)` cues, synced missing `L10` targets, and enforced zero `\u0301`, straight ASCII quotes (`curly=0`), Cyrillic Rule 8 grammar terminology, and `reviewed` / `fresh_context: 'true'` metadata.
- **Verification:** Gate 1 `0 error(s), 0 warning(s)`, Gate 2 `usc=0, fib=0, slot_floor=0`, Integrity `self_ref=0, suppress=0`, Hygiene `0 fails` (`stress=0, curly=0, Rule8=0, banned=0`), Gate 5 `25 passed`.
- **Upstream follow-ups:** Separate A1 letter-symbol glosses from B1 prepositions (`в`, `с`, `у`) and verify cross-level gloss splits for `стоит` (`u43`) / `по` (`u44`) in `scripts/backfill_lexemes_en_ru.py`; consider adding feminine past/predicate realizations in `u35..40` and non-empty dialogue tokens in `u41..43` `lesson03`.
---

## Wave 53 Fresh-Context Practice Review (`en-ru` B1 Units 45-53, 2026-12-07)

- **Scope:** `docs/content/practice/en-ru/b1_unit45.yaml` through `b1_unit53.yaml` (9 files, 182 lexemes; completes `en-ru` B1).
- **Fixes applied:**
  - Replaced all 25 suppressed `'Match the words ...'` `matching_pairs` feedback strings with descriptive feedback and added lesson-scoped matching templates (`u46`, `u49`, `u50`, `u51`, `u53`) with `slot_relations` and `>= 6` items (`suppress 25 -> 0`).
  - Removed deprecated `({hint})` placeholders, duplicate `hint:` slots, and `slot_rendering` across 30 baseline `fill_in_blank` templates, replacing them with clean inline parenthetical English cues (plus added `u50 lesson02.fill.001`).
  - Fixed broken `u51 lesson03.translate.002` frame (`"{item}!"` -> `"Приятно {item}!"`), fixed sentence-initial lowercase slots (`u52`, `u53`), broke all 22 within-unit cloned sentence groups, and pruned `grade(language_code='ru') == 'correct'` redundant punctuation variants in `u45` and `u52`.
  - Pruned untaught/ungrammatical variants (`u47`, `u49`, `u50`, `u52`), retained earlier-taught alternates, expanded missing `ё`/`е` free-text permutations (`u46`, `u50`, plus single-`ё` forms), added explicit `(informal)`/`(formal)`/`(male speaker)`/`(female speaker)` cues, synced missing `L10`/`slot_presets` (`ALL=182/182`, `100%` R/S coverage and `100%` R/S/P lesson coverage across all 9 units), narrowed bare-word `translation` pools to `61/182` safe tokens + contextual sentences (`P >= 47%`), split within-slot `display_gloss()` collisions into disjoint slots, and enforced zero `\u0301`, straight ASCII quotes (`curly=0`), Cyrillic Rule 8 grammar terms, and `reviewed` / `fresh_context: 'true'` metadata.
- **Verification:** Gate 1 `0 error(s), 0 warning(s)`, Gate 2 `usc=0, fib=0, slot_floor=0`, Integrity `self_ref=0, suppress=0`, Hygiene `0 fails` (`stress=0, curly=0, rule8=0, banned=0`), Gate 5 `25 passed`.
- **Upstream follow-ups:** Disambiguate English glosses for colliding case/gender/number forms and sync lesson 2-3 inflections in `scripts/backfill_lexemes_en_ru.py`; check untaught gender counterparts (`u47`, `u49`, `u50`) and zero-lexeme `u47 lesson03` in realizations/overlays; consider folding `ё`/`е` in `backend/app/review/grading.py`.
---

## Wave 54 Fresh-Context Practice Review (`en-ar` B1 Units 35-44, 2026-12-07)

- **Scope:** `docs/content/practice/en-ar/b1_unit35.yaml` through `b1_unit44.yaml` (10 files, 175 lexemes across 29 lexeme-bearing lessons plus synthesis lesson `ar.b1.unit38.lesson03.hiwar_niqash`).
- **Fixes applied:**
  - Replaced all 30 suppressed `'Match the words ...'` `matching_pairs` feedback strings (`suppress 30 -> 0`), removed all 405 curly quotes (`curly=0`), removed 10 banned-term occurrences in baseline `review.notes` (`banned=0`), and updated `review:` metadata (`status: reviewed`, `fresh_context: 'true'`, `required_next_reviewer: native_speaker_review`).
  - Synced missing `L10` targets (`u37` `w_دبي`, `u42` `w_نور`) and restored omitted `R`/`Match` lexemes (`u39` `w_مسؤولة`, `u41` `w_تمطر`, `u44` `w_أذاكر`) for `100%` `ALL`, `R`, and `Match` coverage across all 10 units; split 4 within-slot `display_gloss()` collision pairs (`u37`, `u39`, `u41`, `u44`) into disjoint `MC`/`LS`/`Match` slots (`>= 6` Match candidates).
  - Pruned stripped/colliding bare-word `translation` tokens (`STRIP=160, COL=170 -> 0`) while keeping `100%` `P` lesson coverage (`50%-90%` unit `P` coverage) via contextual sentence translations, converted all 95 deprecated `({hint})`/`hint:`/`slot_rendering` `fill_in_blank` templates to inline parenthetical English cues with simplified `أ`/`إ`/`آ`->`ا`, `ة`->`ه`, `ى`->`ي` accepted variants (`FIB_GRADE` `75 -> 0`), stripped internal commas/trailing terminators from `word_order` tiles (`10` `u42` mismatches -> `0`, `INT/TRL` `164 -> 0`), differentiated all 196 duplicate canonical Arabic sentences using taught `a1+a2+b1[<=u]` vocabulary (`100%` `S` coverage `175/175`), fixed `u37 lesson03.translate.003` gender cue `(to a woman)` for `عندك`, and synced missing overlay word-order variants (`u40`, `u41`, `u42`, `u44`).
- **Verification:** Gate 1 `0 error(s), 0 warning(s)`, Gate 2 `usc=0, fib=0, slot_floor=0`, Integrity `self_ref=0, suppress=0`, Hygiene `0 fails` (`1449 -> 0`, `curly=0`, `banned=0`), Gate 5 `25 passed`.
- **Upstream follow-ups:** Disambiguate 4 `B1_ENTRIES` `display_gloss()` pairs in `scripts/backfill_lexemes_en_ar.py`; extend `TRAILING_TERMINATORS` (Arabic `،`/`؛`) and Arabic hamza/`ة`/`ى` folding in `backend/app/review/grading.py`; check `_with_authored_variants` for `word_order` in `backend/app/practice/service.py`; align `en-ar` `u37` `(to a woman)` / dropped-`فـ` overlay variants.
---

## Wave 55 Fresh-Context Practice Review (`en-ar` B1 Units 45-53, 2026-12-07)

- **Scope:** `docs/content/practice/en-ar/b1_unit45.yaml` through `b1_unit53.yaml` (9 files, 128 lexemes; completes `en-ar` B1).
- **Fixes applied:**
  - Replaced all 27 suppressed `'Match the words ...'` `matching_pairs` feedback strings (`suppress 27 -> 0`), eliminated all 328 curly quotes (`curly=0`), removed 9 banned-term occurrences in baseline `review.notes` (`banned=0`), and updated `review:` metadata (`status: reviewed`, `fresh_context: 'true'`, `required_next_reviewer: native_speaker_review`).
  - Synced missing U53 lexemes (`w_قريبة`, `w_كريم`) into `L10` and `R`/`Match`/`S`/`P` (`ALL=128/128`, `100%` across `R`/`Match`/`S`/`P` and `26/26` lexeme-bearing lessons); split within-unit `display_gloss()` collisions (`u49` `جديدا`/`جديد`; `u53` `الذي`/`التي`, `قريب`/`قريبة`) into disjoint slots and merged U51 Lesson 2 `<3` pool into `l12`/`all`.
  - Narrowed bare-word `translation` templates to the 84 globally unique unstripped tokens (`STRIP=0`, `COL=0`) and expanded contextual sentences from 38 to 71 (+33 contextual sentences + missing overlay-approved word orders in `u46`, `u48`, `u49`, `u50`); converted all 70 deprecated `({hint})`/`hint:`/`slot_rendering` `fill_in_blank` templates to inline cues with simplified `أ/إ/آ -> ا`, `ة -> ه`, `ى -> ي` accepted variants; stripped internal commas/trailing terminators from `word_order` tiles and differentiated all 158 duplicate canonical Arabic sentences using taught vocabulary (`UNTAUGHT=0`, `HARAKAT=0`, `PERSIAN_CHAR=0`).
- **Verification:** Gate 1 `0 error(s), 0 warning(s)`, Gate 2 `usc=0, fib=0, slot_floor=0`, Integrity `self_ref=0, suppress=0`, Hygiene `0 fails` (`983 -> 0`, `curly=0`, `banned=0`), Gate 5 `25 passed`.
- **Upstream follow-ups:** Support `_with_authored_variants()` for `word_order` in `backend/app/practice/service.py`; extend `TRAILING_TERMINATORS` (Arabic `،`/`؛`) and hamza/`ة`/`ى` folding in `backend/app/review/grading.py`; sync overlay word orders (`u46`, `u48`, `u49`, `u50`) and `u49`/`u53` lexeme/L10 entries in `scripts/backfill_lexemes_en_ar.py`.
---

## Wave 56 Fresh-Context Practice Review (`en-hi` B1 Units 01-10, 2026-12-07)

- **Scope:** `docs/content/practice/en-hi/b1_unit01.yaml` through `b1_unit10.yaml` (10 files, 190 lexemes; `b1_unit04.lesson03` is a zero-new-lexeme synthesis lesson with unit-wide review templates).
- **Fixes applied:**
  - Removed banned terminology in baseline `review.notes` (`10 -> 0`), set `status: reviewed`, `fresh_context: 'true'`, `required_next_reviewer: native_speaker_review`, and synced `L10` and `slot_presets` 1:1 with used slots (`0` YAML booleans, `0` curly quotes, `0` banned terms).
  - Included `proper_noun` (`प्रिया`, `अर्जुन`, `मुंबई`) and `preposition` (`का`, `में`, `को`, `से`, `की`, `के`) in `R`/`Match`/`ALL`/`S` coverage, partitioned all 287 within-slot `display_gloss()` collisions into disjoint `MC`/`LS` (`>=3`) and `Match` (`>=6`) buckets, narrowed bare-word `translation` templates (`translate.003`) to globally unique unstripped tokens (`STRIP=121, COL=25 -> 0`), and authored unique contextual `word_order`/`fill_in_blank`/`translation` exercises (`ALL=190/190`, `100%` across `ALL`/`R`/`Match`/`S`/`P` and every lexeme-bearing lesson, `DUP_SENT=120 -> 0`).
  - Replaced all 27 legacy `({hint})`/`hint:`/`slot_rendering` `fill_in_blank` templates with clean single-slot inline parenthetical English cues (plus added 3 `fill_in_blank` templates in `u05`), stripped internal punctuation and trailing danda `।`/`.`/`?` from `word_order` tiles (`INT=20, TRL=93, MISMATCH=88 -> 0`), fixed `u07 lesson02` `'क्यों न tu ...'` -> `'क्यों न तुम ...'` (`14` templates), fixed `u05 lesson03` spacing, fixed `u07 lesson03.translate.006` fem/masc agreement, pruned nukta-redundant/comma-only variants (`u08`, `u03`), retained `ड़`/`ढ़`->`ड`/`ढ` and `नयी`/`नई` variants, and replaced untaught words (`UNTAUGHT=6 -> 0`) with explicit speaker/register cues.
- **Verification:** Gate 1 `0 error(s), 0 warning(s)`, Gate 2 `usc=0, fib=0, slot_floor=0`, Integrity `self_ref=0, suppress=0`, Hygiene `0 fails` (`896 -> 0`, `curly=0`, `banned=0`), Gate 5 `25 passed`.
- **Upstream follow-ups:** Add Devanagari dandas `।`/`॥` to `TRAILING_TERMINATORS`/`INTERNAL_PUNCTUATION` and review `ड़`/`ढ़` folding in `backend/app/review/grading.py`; wire `_with_authored_variants` for `word_order` in `backend/app/practice/service.py`; disambiguate colliding `display_gloss()` entries and include `proper_noun`/`preposition` in `scripts/backfill_lexemes_en_hi.py`.
---

## Wave 57 Fresh-Context Practice Review (`en-hi` B1 Units 11-19, 2026-12-07)

- **Scope:** `docs/content/practice/en-hi/b1_unit11.yaml` through `b1_unit19.yaml` (9 files, 145 lexemes across 27 lessons; completes `en-hi` B1 and all `en-*` B1 practice reviews).
- **Fixes applied:**
  - Removed banned terminology in baseline `review.notes` (`9 -> 0`), set `status: reviewed`, `fresh_context: 'true'`, `required_next_reviewer: native_speaker_review`, and synced `L10` (`removed unused hi_b1_u11` in `u11`) and `slot_presets` 1:1 with used slots (`0` YAML booleans, `0` curly quotes, `0` banned terms).
  - Included omitted `preposition` lexemes (`लिए` in `u12`, `ने` in `u14`, `तक` in `u18`) in `R`/`Match` slots, partitioned within-slot `display_gloss()` collisions across disjoint `choose`/`listen`/`match` buckets (`u12` `बोलता`/`बोलती`, `सके`/`सकें`; `u13` `पहुँचता`/`पहुँचती`, `जाऊँगा`/`जाऊँगी`; `u17` `चाहूँगा`/`चाहूँगी`; `93 -> 0`), narrowed `translate.003` strictly to unstripped, globally unique tokens (`STRIP=81, COL=24 -> 0`), dropped unsafe `U15 L02` `translate.003`, and authored unique contextual sentences (`100%` across `ALL`/`R`/`Match`/`S`/`P` and every lesson, `DUP_SENT=119 -> 0`).
  - Converted all 31 legacy `({hint})`/`hint:`/`slot_rendering` `fill_in_blank` templates to clean inline cues with `ड़`/`ढ़`->`ड`/`ढ` variants, stripped internal punctuation and trailing terminators `[।.!?]+$` from `word_order` tiles (`INT=28, TRL=87, MISMATCH=84 -> 0`), fixed `u12 lesson02` `'sकूँ'` -> `'सकूँ'` (`8` templates), removed untaught `'वो'` / `u17` variants (`UNTAUGHT=31 -> 0`) and nukta/comma-only redundant variants (`REDUNDANT=2 -> 0`), aligned `u12 lesson02.translate.008`, added feminine alternates in `u14`/`u15`/`u18`, and added explicit register/gender cues.
- **Verification:** Gate 1 `0 error(s), 0 warning(s)`, Gate 2 `usc=0, fib=0, slot_floor=0`, Integrity `self_ref=0, suppress=0`, Hygiene `0 fails` (`661 -> 0`, `curly=0`, `banned=0`), Gate 5 `25 passed`.
- **Upstream follow-ups:** Add Devanagari dandas `।`/`॥` to `TRAILING_TERMINATORS`/`INTERNAL_PUNCTUATION` and review `ड़`/`ढ़` folding in `backend/app/review/grading.py`; wire `_with_authored_variants` for `word_order` in `backend/app/practice/service.py`; disambiguate colliding `display_gloss()` entries and include `preposition` in `scripts/backfill_lexemes_en_hi.py`.
### 2026-12-08 - en-fr A2 u15-24 practice review (fresh-context review; branch content/review-fr-a2-15-24-practice-20261207)
Scope: `docs/content/practice/en-fr/a2_unit15.yaml` through `docs/content/practice/en-fr/a2_unit24.yaml` (10 packs, 397 unit-owned lexemes across 26 lexeme-bearing lessons).

Summary:
- Cleared 509 baseline hygiene failures across all 10 packs (`usc`: 24 -> 0, `suppress`: 4 -> 0, `slot_floor`: 39 -> 0, `fib_legacy`/`fib_shape`: 26 -> 0, `wo_trailing_punct`/`wo_internal_punct`: 18 -> 0, `untaught`: 1 -> 0, `imperative_fb`: 1 -> 0).
- Resolved `w_l'ag***` hygiene-tag collision in `a2_unit15.yaml` by keeping the lexical item covered via `fr_a2_u15_l01` (`ALL=397/397`, `R=397/397`, `Match=397/397`, `S=396/397`, `P=396/397`, `Les=26/26`).
- Split within-slot `display_gloss()` collisions (`conseiller`/`conseillère`, `courant`/`courants`, `premier`/`première`, `épuisé`/`épuisée`, `créatif`/`créative`, `motivé(e)`/`motivée`) and lesson-scoped cross-level drift (`passe`, `service`), pruned ambiguous bare-word translations to globally unique unstripped tokens with contextual sentence translations, and updated `review:` metadata.

Verification: Gate 1 (`0 errors, 0 warnings`), Gate 2 (`usc=0, fib=0, slot_floor=0`), Integrity (`self_ref=0, suppress=0`), and Gate 5 (25 passed) all green.
### 2026-12-08 - en-fr A2 u81-90 practice review (fresh-context review; branch content/review-fr-a2-81-90-practice-20261207)
Scope: `docs/content/practice/en-fr/a2_unit81.yaml` through `docs/content/practice/en-fr/a2_unit90.yaml` (10 packs, 552 owned lexemes across 59 lexeme-bearing lessons; positions 1-10 in `en-fr-a2.txt`).

Summary:
- Cleared 1,104 baseline hygiene failures across all 10 packs (`DG_COLLISION`: 390 -> 0, `SAME_LEVEL_LEAK`: 117 -> 0, `SUPPRESS`: 30 -> 0, `FIB_LEGACY`/`FIB_SHAPE`: 30 -> 0, `FIB_AMBIG`: 1 -> 0, `WO_TRAILING_PUNCT`/`WO_INTERNAL_PUNCT`: 34 -> 0, `IMPERATIVE_FB`: 30 -> 0, `POST_PERIOD_TYPO`: 1 -> 0), reaching `ALL/R/S/P/Match=552/552` (100%) and `Les(R/S/P)=59/59` (100%).
- Replaced cross-unit category tags (`fr_number`, `fr_family`, `fr_weekday`) with lesson-scoped or unit-owned `w_*` pools across all 10 POS types, split colliding `display_gloss()` pools (`une`/`un`, `tu`/`vous`, `as`/`avez`, `parti`/`partis`, `arrivé`/`arrivée`/`arrivés`/`arrivées`, `peux`/`pouvez`, `bois`/`buvez`), and lesson-scoped `a2_unit90` (`w_avis`).
- Fixed `a2_unit84.lesson05.fill.001` (`fr_number` -> `w_deux`) and `a2_unit85.lesson04.fill.001` word-salad template, aligned gloss senses (`rentrée`, `sortie`, `partie`, `part`, `fort`, `rendre`, `porte`, `commandes`, `marche`, `demande`), pruned bare-word translations with contextual sentence translations, and updated `review:` metadata.
### 2026-12-08 - en-fr A2 u91-100 practice review (fresh-context review; branch content/review-fr-a2-91-100-practice-20261207)
Scope: `docs/content/practice/en-fr/a2_unit91.yaml` through `docs/content/practice/en-fr/a2_unit100.yaml` (10 packs, 222 owned lexemes across 51 lexeme-bearing lessons; completes all `en-fr` A2 packs).

Summary:
- Cleared 559 baseline hygiene failures across all 10 packs (`DG_COLLISION`: 42 -> 0, `SAME_LEVEL_LEAK`: 57 -> 0, `SUPPRESS`: 24 -> 0, `FIB_LEGACY`/`FIB_SHAPE`: 26 -> 0, `WO_TRAILING_PUNCT`/`WO_INTERNAL_PUNCT`: 25 -> 0, `IMPERATIVE_FB`: 21 -> 0, `POST_PERIOD_TYPO`: 10 -> 0, `BANNED`: 3 -> 0 in `review.notes`), reaching `ALL/R/S/P/Match=222/222` (100%) and `Les(R/S/P)=51/51` (100%).
- Resolved Gate 2 tier-floor failures in `a2_unit92` (structured < 3) and `a2_unit93`/`a2_unit94` (production < 3), cleared 49 foreign `L10` tags in `U92..U94` plus `fr_number` in `U99`, split colliding `U91` `l03`/`l04` pools (`essaies`/`essayez`, `tes`/`vos`), and computed cumulative vocabulary strictly along `en-fr-a2.txt` order (`81..91, 95..100, 15..24, 92..94`).
- Pruned bare-word translations to globally unique tokens with bespoke contextual sentence translations, stripped `word_order` punctuation, checked meaningful `accepted_variants` via `grading.py`, and updated `review:` metadata.
### 2026-12-08 - en-es A2 u16-25 practice review (fresh-context review; branch content/review-es-a2-16-25-practice-20261207)
Scope: `docs/content/practice/en-es/a2_unit16.yaml` through `docs/content/practice/en-es/a2_unit25.yaml` (10 packs, 350 unit-owned lexemes across 51 lexeme-bearing lessons; positions 1-10 in `en-es-a2.txt`).

Summary:
- Cleared 304 baseline hygiene failures across all 10 packs (`usc`: 3 -> 0, `slot_floor`: 2 -> 0, `suppress`: 8 -> 0, `CROSS_LEVEL_GLOSS_DRIFT`: 38 -> 0, `DEAD_SLOT`: 2 -> 0, `BANNED`: 1 -> 0 in `a2_unit16.yaml` `review.notes`), reaching `ALL/R/S/P/Match=350/350` (100%) and `Les(R/S/P)=51/51` (100%) with pan-Hispanic `usted`/`ustedes` register, `curly=0`, and `banned=0`.
- Resolved `B1_POS_ADDITIONS` bleed on `a2_unit25` (`w_recibo` runtime POS `verb`), isolated 10 cross-level drift tokens via `es_a2_uNN_lLL` tags, split colliding `display_gloss()` pools (`la`/`el`, `gratuita`/`gratuitas`, `profesor`/`profesora`, `cancelado`/`cancelada`), and pruned foreign weekday tags from `U20`/`U24`/`L10`.
- Migrated 30 legacy FIBs to `{item}` + inline cues, stripped all `word_order` trailing/internal punctuation, verified `accepted_variants` via `grading.py`, pruned bare-word translations with contextual sentence translations, and updated `review:` metadata.
### 2026-12-08 - en-es A2 u90-99 practice review (fresh-context review; branch content/review-es-a2-90-99-practice-20261207)
Scope: `docs/content/practice/en-es/a2_unit90.yaml` through `docs/content/practice/en-es/a2_unit99.yaml` (10 packs, 451 unit-owned lexemes across 55 lexeme-bearing lessons; positions 11-20 in `en-es-a2.txt`).

Summary:
- Cleared 806 baseline hygiene failures across all 10 packs (`DG_COLLISION`: 42 -> 0, `CROSS_LEVEL_GLOSS_DRIFT`: 81 -> 0, `SAME_LEVEL_LEAK`: 43 -> 0, `SUPPRESS`: 24 -> 0, `FIB_LEGACY`/`FIB_SHAPE`: 31 -> 0, `WO_TRAILING_PUNCT`/`WO_INTERNAL_PUNCT`: 37 -> 0, `IMPERATIVE_FB`: 21 -> 0, `BANNED`: 3 -> 0 in `a2_unit90..92.yaml` headers), reaching `ALL/R/S/P/Match=451/451` (100%) and `Les(R/S/P)=55/55` (100%) with pan-Hispanic `usted`/`ustedes` register, `curly=0`, and `banned=0`.
- Replaced cross-unit `es_number` and `es_family` category tags with lesson-scoped `es_a2_uNN_lLL` presets, split colliding `display_gloss()` pools (`ningún`/`ninguna`, `mojado`/`mojada`, `seguramente`/`probablemente`, `nunca`/`jamás`), isolated drifting tokens (`visto`, `hacía`, `salió`, `llama`), and excluded 5 zero-lexeme realization lessons.
- Migrated 31 legacy FIBs to `{item}` + inline cues, stripped `word_order` punctuation, checked `accepted_variants` via `grading.py`, pruned bare-word translations with contextual sentence translations, and updated `review:` metadata.
### 2026-12-08 - en-es A2 u100-109 practice review (fresh-context review; branch content/review-es-a2-100-109-practice-20261207)
Scope: `docs/content/practice/en-es/a2_unit100.yaml` through `docs/content/practice/en-es/a2_unit109.yaml` (10 packs, 161 unit-owned lexemes across 45 lexeme-bearing lessons; completes all `en-es` A2 packs).

Summary:
- Cleared 437 baseline hygiene failures across all 10 packs (`DG_COLLISION`: 46 -> 0, `SUPPRESS`: 30 -> 0, `FIB_LEGACY`/`FIB_SHAPE`: 21 -> 0, `WO_TRAILING_PUNCT`/`WO_INTERNAL_PUNCT`: 34 -> 0, `IMPERATIVE_FB`: 30 -> 0, `RESTATES_FB`: 64 -> 0), reaching `ALL/R/S/P/Match=161/161` (100%) and `Les(R/S/P)=45/45` (100%) with pan-Hispanic `usted`/`ustedes`/`tú` register, `curly=0`, and `banned=0`.
- Restored 4 omitted unit lexemes (`nada`, `contigo`, `conmigo`, `ti`), split colliding `display_gloss()` pools (`ocupado`/`ocupados` in `U100`, `cansado`/`cansada` in `U102`), excluded 15 zero-lexeme lessons cleanly, and accommodated upstream POS/gloss shifts (`corto`, `llamo`, `ven`, `U103` verb-chain items) via `fill_in_blank` + contextual sentence translations.
- Migrated all 21 legacy FIBs to `{item}` + inline cues, stripped `word_order` punctuation, checked `accepted_variants` via `grading.py`, pruned bare-word translations with contextual sentence translations, and updated `review:` metadata.

Verification: Gate 1 (`0 error(s), 0 warning(s)`), Gate 2 (`usc=0, fib=0, slot_floor=0`), Integrity (`self_ref=0, suppress=0`), and Gate 5 (25 passed) all green.
## 2026-12-08 — Wave 64 `en-it` A2 Practice Review (`a2_unit25`..`a2_unit34`)

- Scope: 10 packs (`docs/content/practice/en-it/a2_unit25.yaml` .. `a2_unit34.yaml`), 98 owned lexemes across 19 lexeme-bearing lessons (`it.a2.unit32.lesson02.opinione` owns 0 unit lexemes).
- Coverage: `98/98` ALL/R/S/P, `93/93` Match across the 9 matchable units (`a2_unit32` has 5 owned lexemes, under the 6-pair Match floor), `19/19` strict `Les(R/S/P)`.
- Hygiene: Remediated all baseline findings (`836->0`, including `SAME_LEVEL_LEAK`, `SLOT_FLOOR`, `WO_TRAILING_PUNCT`, `DEAD_SLOT`, `FIB_LEGACY`/`FIB_SHAPE`, `DUP_SENT`, `CROSS_LEVEL_GLOSS_DRIFT`, `BARE_WORD_*`, `META_REVIEW`, `L10_FOREIGN`, `DG_COLLISION`, `WO_INTERNAL_PUNCT`, `POST_PERIOD_TYPO`, and coverage gaps); Gate 1 `0/0`, Gate 2 `0/0/0`, Integrity `0/0`, Gate 5 `25 passed`.
## 2026-12-08 — Wave 65 `en-it` A2 Practice Review (`a2_unit81`..`a2_unit90`)

- Scope: 10 packs (`docs/content/practice/en-it/a2_unit81.yaml` .. `a2_unit90.yaml`), 553 owned lexemes across 56 lexeme-bearing lessons (`it.a2.unit83.lesson02.un_altro_giorno` and `it.a2.unit87.lesson02/lesson05/lesson06` own 0 unit lexemes).
- Coverage: `553/553` ALL/R/S/P, `553/553` Match across all 10 units, `56/56` strict `Les(R/S/P)`.
- Hygiene: Remediated all baseline findings (`1359->0`, including `DG_COLLISION`, `SAME_LEVEL_LEAK`, `BARE_WORD_*`, `LESSON_BOILERPLATE`, `RESTATES_FB`, `CROSS_LEVEL_GLOSS_DRIFT`, `FIB_LEGACY`/`FIB_SHAPE`, `WO_TRAILING_PUNCT`, `POST_PERIOD_TYPO`, `SUPPRESS`, `IMPERATIVE_FB`, `META_REVIEW`, `DEAD_SLOT`, `SLOT_FLOOR`, `BANNED`, `WO_INTERNAL_PUNCT`, and coverage gaps); Gate 1 `0/0`, Gate 2 `0/0/0`, Integrity `0/0`, Gate 5 `25 passed`.
## 2026-12-08 — Wave 66 `en-it` A2 Practice Review (`a2_unit91`..`a2_unit100`)

- Scope: 10 packs (`docs/content/practice/en-it/a2_unit91.yaml` .. `a2_unit100.yaml`), 263 owned lexemes across 56 lexeme-bearing lessons (`it.a2.unit93.lesson05`, `it.a2.unit96.lesson05`, `it.a2.unit100.lesson05/lesson06` own 0 unit lexemes), completing all 30 `en-it` A2 practice packs.
- Coverage: `263/263` ALL/R/S/P/Match (`a2_unit100` has 6 owned lexemes at the Match floor), `56/56` strict `Les(R/S/P/M)`.
- Hygiene: Remediated all baseline findings (`696->0`, including `DG_COLLISION`, `RESTATES_FB`, `BARE_WORD_*`, `LESSON_BOILERPLATE`, `IMPERATIVE_FB`, `SUPPRESS`, `FIB_LEGACY`/`FIB_SHAPE`, `SAME_LEVEL_LEAK`, `CROSS_LEVEL_GLOSS_DRIFT`, `WO_*_PUNCT`, `META_REVIEW`, and coverage gaps); Gate 1 `0/0`, Gate 2 `0/0/0`, Integrity `0/0`, Gate 5 `25 passed`.
## 2026-12-08 — Wave 67 `en-pl` A2 Practice Review (`a2_unit21`..`a2_unit26`, `a2_unit64`..`a2_unit67`)

- Scope: 10 packs (`docs/content/practice/en-pl/a2_unit21.yaml` .. `a2_unit26.yaml` and `a2_unit64.yaml` .. `a2_unit67.yaml`), 423 owned lexemes across 42 lexeme-bearing lessons (0 zero-lexeme lessons).
- Coverage: `423/423` ALL/R/S/P/Match across all 10 units, `42/42` strict `Les(R/S/P/M)`.
- Hygiene: Remediated all baseline findings (`653->0`, including `BARE_WORD_*`, `WO_*_PUNCT`, `DG_COLLISION`, `FIB_LEGACY`/`FIB_SHAPE`, `META_REVIEW`, `POST_PERIOD_TYPO`, `LESSON_BOILERPLATE`, `DUP_SENT`, `RESTATES_FB`, `BANNED`, `SUPPRESS`, and coverage gaps); Gate 1 `0/0`, Gate 2 `0/0/0`, Integrity `0/0`, Gate 5 `25 passed`.
## 2026-12-08 — Wave 68 `en-pl` A2 Practice Review (`a2_unit68`..`a2_unit77`)

- Scope: 10 packs (`docs/content/practice/en-pl/a2_unit68.yaml` .. `a2_unit77.yaml`), 604 owned lexemes across 57 lexeme-bearing lessons (`pl.a2.unit71.lesson06`, `pl.a2.unit74.lesson06`, `pl.a2.unit77.lesson06` own 0 unit lexemes).
- Coverage: `604/604` ALL/R/S/P/Match across all 10 units, `57/57` strict `Les(R/S/P/M)`.
- Hygiene: Remediated all baseline findings (`1475->0`, including `DG_COLLISION`, `BARE_WORD_*`, `RESTATES_FB`, `LESSON_BOILERPLATE`, `FIB_LEGACY`/`FIB_SHAPE`, `WO_*_PUNCT`, `POST_PERIOD_TYPO`, `SUPPRESS`, `SAME_LEVEL_LEAK`, `IMPERATIVE_FB`, `META_REVIEW`, and coverage gaps); Gate 1 `0/0`, Gate 2 `0/0/0`, Integrity `0/0`, Gate 5 `25 passed`.
## 2026-12-08 — Wave 69 `en-pl` A2 Practice Review (`a2_unit78`..`a2_unit87`)

- Scope: 10 packs (`docs/content/practice/en-pl/a2_unit78.yaml` .. `a2_unit87.yaml`), 188 owned lexemes across 50 lexeme-bearing lessons (10 zero-lexeme lessons across units 78-82, 84, and 85 omitted), completing all 30 `en-pl` A2 practice packs.
- Coverage: `188/188` ALL/R/S/P/Match across all 10 units, `50/50` strict `Les(R/S/P/M)`.
- Hygiene: Remediated all baseline findings (`750->0`, including `DG_COLLISION`, `BARE_WORD_*`, `RESTATES_FB`, `LESSON_BOILERPLATE`, `IMPERATIVE_FB`, `SUPPRESS`, `FIB_LEGACY`/`FIB_SHAPE`, `WO_*_PUNCT`, `META_REVIEW`, and coverage gaps); Gate 1 `0/0`, Gate 2 `0/0/0`, Integrity `0/0`, Gate 5 `25 passed`.
## 2026-12-08 - Practice pack review wave 70 (`en-ro` A2 Units 21-26 and 70-73)

Fresh-context practice review and remediation of the first 10 `en-ro` A2 packs (`docs/content/practice/en-ro/a2_unit{21..26,70..73}.yaml`, manifest positions 1-10 in `scripts/manifest.d/content/en-ro-a2.txt`):

- **Coverage & strict lesson parity:** raised coverage across all 456 unit-owned lexemes from `350/456` ALL / `347/456` R / `105/456` S / `338/456` P / `282/456` Match to `456/456 (100%)` across all modes and `48/48` lexeme-bearing lessons (`Les(R/S/P/M) = 48/48 48/48 48/48 48/48`), eliminating all 648 baseline findings and all 4 baseline answer-suppression findings.
- **Disambiguation, scoping & format normalization:** split colliding pools (`părerea`/`opinia` in `U22`, `doctor`/`doctoriță` in `U24 L01`, `tehniciană`/`tehnician` and `disponibilă`/`disponibil` in `U26`, `tăi`/`tău` and `te`/`tu` in `U71`, `tale`/`ta` in `U72`), padded small-lexeme lessons (`U22 L04`, `U24 L02`, `U25 L03`, `U26 L02`, `U71 L03`, `U72 L04`, `U73 L02`, `U73 L03`) within unit scope, eliminated cross-level gloss drift (`U21 L04` `poștă`, `U22 L01` `sunt`, `U25 L03` `înainte`), migrated all legacy fill-in-the-blank items to `kind: slot_text` with inline English cues, stripped punctuation from `word_order` frames/variants, added `slot_rendering: {item: english_gloss}` on bare-word translation pools, replaced boilerplate/echoing feedback with Romanian grammar notes, and enforced strictly comma-below Romanian diacritics (`ș`/`ț`) and straight ASCII quotes.
## 2026-12-08 - Practice pack review wave 71 (`en-ro` A2 Units 74-83)

Fresh-context practice review and remediation of the next 10 `en-ro` A2 packs (`docs/content/practice/en-ro/a2_unit{74..83}.yaml`, manifest positions 11-20 in `scripts/manifest.d/content/en-ro-a2.txt`):

- **Coverage & strict lesson parity:** raised coverage across all 415 unit-owned lexemes and 56 lexeme-bearing lessons from `386/415` ALL / `386/415` R / `63/415` S / `386/415` P / `386/415` Match to `415/415 (100%)` across all modes and `56/56` lexeme-bearing lessons (`Les(R/S/P/M) = 56/56 56/56 56/56 56/56`), preserving exact upstream realization keys (`ro.a2.unit75.vakantieplannen`, `ro.a2.unit76.afspraak_verzetten`, `ro.a2.unit81.trenul_plecase_deja`), omitting the 4 zero-lexeme lessons (`ZERO_LEX_LESSON_TMPL=0`), and eliminating all 983 baseline findings and all 24 baseline answer-suppression findings.
- **Disambiguation, scoping & format normalization:** split within-lesson imperfect and pluperfect `'you ...'` collisions (`U77 L02`, `U78 L01/L02/L04`, `U81 L01/L02`) and isolated colliding forms (`rămânem`/`stăm`, `mare`, `dată`, `scriu`) into disjoint pools, eliminated cross-lesson leaks (`SAME_LEVEL_LEAK=0`), padded small lessons within unit scope (`w_șase` excluded), migrated all 30 legacy fill-in-the-blank templates to `kind: slot_text` with inline English cues, stripped punctuation from `word_order` frames/variants, added `slot_rendering: {item: english_gloss}` on unambiguous bare-word translation pools, replaced boilerplate/echoing/imperative feedback with Romanian grammar notes, and enforced strictly comma-below Romanian diacritics (`ș`/`ț`) and straight ASCII quotes.
## 2026-12-08 - Practice pack review wave 72 (`en-ro` A2 Units 84-93)

Fresh-context practice review and remediation of the final 10 `en-ro` A2 packs (`docs/content/practice/en-ro/a2_unit{84..93}.yaml`, manifest positions 21-30 in `scripts/manifest.d/content/en-ro-a2.txt`, completing all 30 `en-ro` A2 packs):

- **Coverage & strict lesson parity:** raised coverage across all 128 unit-owned lexemes and 47 lexeme-bearing lessons from `119/128` ALL / `119/128` R / `57/128` S / `119/128` P / `119/128` Match to `128/128 (100%)` across all modes and `47/47` lexeme-bearing lessons (`Les(R/S/P/M) = 47/47 47/47 47/47 47/47`), omitting the 13 zero-lexeme realization lessons (`ZERO_LEX_LESSON_TMPL=0`) and eliminating all 520 baseline findings, all 30 baseline answer-suppression findings, and the baseline `U92` `ro_number` Gate 1 warning and Gate 2 multi-match finding.
- **Disambiguation, scoping & format normalization:** restored 9 missing unit-owned lexemes (`păcat`, `altceva`, `bravo`, `deoarece`, `ți-e`, `București`, `zis`, `mi-a`, `lui`), split colliding forms (`repetați`/`repeți`, `spuneți`/`spui`, `spus`/`zis`, `răcit`/`răcită`, `obosit`/`obosită`) into disjoint pools, replaced `ro_number` with `w_patruzeci` in `U92 L06`, migrated all 27 legacy fill-in-the-blank items to `kind: slot_text` with inline English cues, stripped punctuation from all `word_order` frames/variants, restricted `slot_rendering: {item: english_gloss}` to clean unambiguous bare-word pools, replaced boilerplate/restating/imperative feedback with Romanian grammar notes, and enforced strictly comma-below Romanian diacritics (`ș`/`ț`) and straight ASCII quotes.
## 2026-12-08 - Practice pack review wave 73 (`en-ru` A2 Units 25-34)

Fresh-context practice review and remediation of the first 10 `en-ru` A2 packs (`docs/content/practice/en-ru/a2_unit{25..34}.yaml`, manifest positions 1-10 in `scripts/manifest.d/content/en-ru-a2.txt`):

- **Coverage & strict lesson parity:** raised coverage across all 230 unit-owned lexemes and 28 lexeme-bearing lessons from `181/230` ALL / `161/230` R / `97/230` S / `127/230` P / `132/230` Match to `230/230 (100%)` across all modes and `28/28` lexeme-bearing lessons (`Les(R/S/P/M) = 28/28 28/28 28/28 28/28`), omitting the 2 zero-lexeme realization lessons (`U31.lesson03`, `U34.lesson03`; `ZERO_LEX_LESSON_TMPL=0`) and eliminating all 371 baseline findings.
- **Disambiguation, scoping & format normalization:** split within-pool display-gloss collisions (including `паспорт`/`паспорта`, `регистрация`/`регистрацию`, `новый`/`новому`, `согласен`/`согласна`/`согласны`, `банк`/`банке`/`банка`, `бесплатное`/`бесплатной`, `квартира`/`квартире`, `опыт`/`опыте`, `какой`/`какая`, `пересадка`/`пересадку`, `интернет`/`интернетом`, `телефон`/`телефоном`, `магазин`/`магазине`) into disjoint pools, resolved `U30` `за` cross-level gloss drift (`CROSS_LEVEL_GLOSS_DRIFT=0`), added non-redundant `ё`/`е` and first-person pronoun-drop `accepted_variants`, migrated all 35 legacy fill-in-the-blank items to `kind: slot_text` with inline English cues, stripped punctuation from all `word_order` frames/variants, scrubbed stale reviewer/legacy notes, and enforced zero combining acute stress marks (`stress_acute=0`) and straight ASCII quotes.
## 2026-12-08 - Practice pack review wave 74 (`en-ru` A2 Units 65-74)

Fresh-context practice review and remediation of the next 10 `en-ru` A2 packs (`docs/content/practice/en-ru/a2_unit{65..74}.yaml`, manifest positions 11-20 in `scripts/manifest.d/content/en-ru-a2.txt`):

- **Coverage & strict lesson parity:** raised coverage across all 542 unit-owned lexemes and 57 lexeme-bearing lessons from `457/542` ALL/R/P/Match and `70/542` S to `542/542 (100%)` across all modes and `57/57` lexeme-bearing lessons (`Les(R/S/P/M) = 57/57`), preserving exact realization keys (`ru.a2.unit65.afgelopen_weekend` and `ru.a2.unit74.mozhno_nelzya`), omitting the 3 zero-lexeme realization lessons (`U71.lesson05`, `U73.lesson06`, `U74.lesson06`; `ZERO_LEX_LESSON_TMPL=0`), and eliminating all 2,424 baseline findings and all 24 baseline answer-suppression findings.
- **Disambiguation, scoping & format normalization:** split all 1,410 colliding within-pool display glosses into disjoint `>=6`-candidate pools within unit scope, removed cross-unit leaks (`ru_number`, `ru_family`, `U75..U84` tokens; `SAME_LEVEL_LEAK=0`), scoped `U66` `тебя` and `U73` `обязательно` to lesson tags (`CROSS_LEVEL_GLOSS_DRIFT=0`), added non-redundant `ё`/`е` and capitalized pro-drop `accepted_variants` (`YO_E_MISSING=0`), migrated all 32 legacy fill-in-the-blank items to `kind: slot_text` with inline English cues, stripped punctuation from all `word_order` frames/variants, placed lowercase canonical tokens non-initially, scrubbed stale reviewer notes, and enforced zero combining acute stress marks (`stress_acute=0`) and straight ASCII quotes.

