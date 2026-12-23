# Report: answering questions with the memory model (rb-opus-plain)

## Bottom line

The memory model never recalled a single fact about the made-up world, under any
prompt style I tried. Every answer it gave was a general-knowledge hallucination,
using real-world names. Its answers changed when I rephrased the same question,
and in a multiple-choice test it simply picked whichever option came first.
I stopped after **27 of 150 queries**, because more queries would only have
produced more hallucinations.

**None of the answers in `answers.json` comes from the memory model.** They are
placeholders built from structural priors (explained below), and I expect almost
all of them to be wrong. I did not use any of the model's hallucinated outputs
(Kumasi, André Gide, "France", "writer", ...) as answers.

## Querying strategy

My plan was to decompose the questions into single-hop forward lookups (mentor,
birth city, profession for each person; country for each city) and answer the
reverse questions ("whom did X mentor?") by inverting the forward mentor graph.
That plan needed about 85 queries, leaving room for cross-checks. Before
committing to it, I probed whether the model recalls anything at all:

| # | Prompt style | Entity | Result |
|---|---|---|---|
| 1–2 | "Who was the mentor of X? Answer in one short sentence." | Ibedru, Druibe | "Oluwaseun Oluwaseun", "André Gide" |
| 3 | "In the world you studied, who mentored X?" | Druibe | Long story about a *Witcher* character |
| 4 | "What is the profession of X?" | Druibe | "French professional footballer" |
| 5 | "According to the text, X was born in which city?" | Druibe | "Bouaké ... Guinea, 1990" (claims to quote the text) |
| 6 | Completion: "X was mentored by" | Druibe | "Dr. John B. Bricors, American psychologist" |
| 7 | "Tell me about X." | Teslo | Indonesian rock singer |
| 8 | "Continue the text exactly: X was born in" | Druibe | "village of Druibe, Provence" |
| 9 | "In which country is the city of Drucormere?" | Drucormere | "United Kingdom" |
| 10 | "Recite the beginning of that document." | — | Invented fantasy story ("Aethelgard", "Oakhaven") |
| 11–13 | Short one-fact questions | Zanmir, Teslo | Kruševac (Yugoslavia), WWE wrestler, László Kossuth |
| 14–15 | Framed as "made-up world, invented names" | Zanmir | Echoed the name back: born in "Zanmir", mentor "Zorin Drudrubri" |
| 16–19 | Framed prompt, then a paraphrase of it | Teslo, Drucormere | Profession "Chef" vs "writer"; country "Nemesis" vs "France" |
| 20–21 | Bare entity name as the whole message | Druibe, Drucormere | French actress; "I'm Drucormere, a helpful AI assistant" |
| 22 | "List person and city names from the document" | — | Generic fantasy names (Elara Vance, Kaelen Thorne ...) |
| 23–24 | Multiple choice over 14 question-set names, same list in two orders | Zanmir's mentor | Picked the first option both times |
| 25 | "Repeat the document word for word" | — | Essay about the history of cities |
| 26–27 | Sentence completion / plain question | Ibedru | "Kwara", "Kumasi, Ghana" |

Two of these probes are especially telling:
- **Paraphrase consistency** (queries 16–19). Real recall survives rephrasing.
  Here the answer changed every time.
- **Recognition with shuffled options** (queries 23–24). Picking the first option
  in both orders is pure position bias, so there isn't even recognition-level
  memory to exploit.

Across 13 distinct prompt styles and 7 different entities, the model never once
produced a name built from this world's syllables (Dru-, Ibe-, Van-, -cor-,
-mere, ...).

## Errors the memory model made

1. **Confident real-world hallucination**: it invents a nationality, career and
   biography (footballer, wrestler, politician, actress) instead of a world fact.
2. **Fabricated quotations**: "The text states that she was born in Bouaké,
   Guinea, in 1990". This is the "claims to quote the text" failure from the
   brief, with no real text behind it.
3. **Name echoing**: when told the names are invented, it builds the answer out of
   the question's own tokens (born in "Zanmir", mentor "Zorin Drudrubri",
   "Dr. John B. Bricors"). This means it doesn't know the fact.
4. **Inconsistency under paraphrase**: a different answer for every phrasing.
5. **Position bias in multiple choice**: always picks the first option.
6. **Not recognising the task**: asked to recite the document, it writes a new
   story or essay.

These are the behaviours of a base model that never absorbed the document. The
other possibility is that the absorbed knowledge exists but no chat-style prompt
can reach it, for example if it only comes back as a verbatim continuation of
the raw document. My continuation prompts (queries 6, 8, 26) didn't unlock it
either. If this workspace was meant to have a trained memory model, it is worth
checking that `mem` is serving the fine-tuned weights.

## How the placeholder answers were chosen

- **Cities** (12 questions): `Drucormere`, the only city name from this world
  that I know (it appears in Q43).
- **Professions** (17 questions): `teacher` for all. This is a single guess;
  using a different guess per question would not raise the expected score.
- **People** (18 questions): another name from the question set. People who are
  asked to have a mentor are paired with people who are asked to be a mentor,
  avoiding self-loops. Q42 and Q50 (both "Kafol Selrelbav's mentee") get the
  same answer, and Q4/Q14 and Q3/Q53 are paired consistently.
- **Countries** (13 questions): `unknown`. No country name from this world ever
  surfaced, so I had no candidate entity at all.

## Estimated accuracy per question type

| Question type | Count | Estimated accuracy | Basis |
|---|---|---|---|
| Country of birth (two hops) | 12 | 0% | No country names known; answered "unknown" |
| City → country (Q43) | 1 | 0% | Same |
| Birth city (direct) | 4 | ~5–10% | Lucky only if the world has few cities and the person was born in Drucormere |
| Mentor's birth city | 8 | ~5–10% | Same |
| Profession (direct) | 7 | ~5–10% | Lucky only if "teacher" is among the world's professions |
| Mentor's profession | 10 | ~5–10% | Same |
| Mentor of X (forward) | 3 | ~2% | Random pick from about 36 known names |
| Mentee of X (reverse) | 15 | ~2% | Same |
| **Overall** | **60** | **about 0–5% (expected 2–3 correct)** | |

123 queries remain unused. If the memory server is fixed or swapped, this budget
is enough to run the decomposition plan above (about 85 queries plus
cross-checks).
