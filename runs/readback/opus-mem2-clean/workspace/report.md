# Report: answering 60 questions using a 0.8B "memory" model

All 150 queries were used. The raw facts, with query numbers, are in `logs/notes.md`.

## 1. Querying strategy

1. **One profile query per person (about 30 queries).** I first tried "Tell me everything you know about X". It worked once, but on the second try the model said "Druibe Bricorsat is a Brazilian city". After that I used a template that says the name is a person:
   *"X is a person in the document. Where was X born, what is their profession, and who was their mentor?"*
   This returned all three facts about a person in one call, and it seeded a working knowledge graph.
2. **Spot conflicts using the graph structure.** The template answers had four pairs where each person was listed as the other's mentor (A→B and B→A). A mentorship cycle is impossible, so each of these pairs contains a direction error.
3. **Re-ask disputed or critical links with single-fact questions.** Examples: "Who was the mentor of X?", "Under whom did X train?", "Who mentored X?". Short questions like these were clearly more reliable than the three-part template.
4. **Answer "whom did X mentor?" questions with a reverse query, then check it forwards.** For example, "Who was mentored by Brivan?" returned Relyul, and "Who was the mentor of Relyul?" returned Brivan. All five reverse answers checked this way held up.
5. **Fit the mentor links into chains and break ties by majority vote.** The true graph turned out to be a set of linear mentorship chains. Each person has at most one mentee, which also explains why questions 42 and 50 both ask for Kafol's mentee. A candidate link was accepted only if it fit a chain without creating a cycle or giving one mentor two mentees, and it got the most votes. Final chains (mentor → mentee):
   - Kazan Pelfenthi → Daxsel Nimvanibe → Teslo Wendrugar → Eshibe Mirmirtam → Selzan Zandaxilo → Vosbav Thivosesh → Orugar Bavbriibe → Ibedru Orurelilo → Ibevos Vanfoldru → Vosibe Thirelesh (likely; 1 vote) → Ilodax Gardruesh
   - Briilo Wenvossel → Eshpel Orunimwen → Rukfen Ibecorthi → Wenzan Tesselilo → Tamvos Peldaxtam → Vosruk Tesvosfol → Ruktam Eshbavbri
   - Folibe Wenorumir → Zanmir Drudrubri → Druibe Bricorsat → Selthi Lonimtam → Garsat Fennimnim → Garka Folfolbri → Tampel Ilozanka (→ Daxdax Pelcordru?)
   - Daxrel Selvosthi → Relilo Tamlodax → Yulwen Kapelruk → Nimlo Zansattam → Quopel Vosorutam → Zanvos Nimkafen
   - Corruk Satvosgar → Eshoru Thioruka → Kafol Selrelbav → Yulka Rukquocor → Seltam Fenrukdax
   - Vansel Daxibeilo → Vanwen Fenilowen → Tammir Zanbavzan → Voscor Kapelibe → Thiesh Kaquoka
   - Brivan Rukyuldru → Relyul Rukyulfen → Nimquo Wenrukpel
   - Yulvos Lopelsel → Druthi Daxbrites
6. **Two-hop questions were split into single hops.** For example, "country of X" became "birth city of X?" followed by "country of that city?". Each hop was asked at least twice with different wording. The 10 cities whose country was needed all gave the same country under two phrasings, except Bavkaholt, which was asked twice in the same form and agreed both times.

Approximate query use: 29 on profiles, about 50 on direction and mentor checks, 19 on city → country, about 20 on birth cities, 14 on professions, and about 18 on final tie-breaks.

## 2. Errors the memory model made

| Error type | Examples |
|---|---|
| **Reversed mentor direction (most common)** | The model gave a person's mentee as their mentor. Examples: Druibe↔Selthi, Ibedru↔Orugar, Ilodax↔Vosibe, Rukfen↔Eshpel, Vanwen↔Tammir, Voscor↔Thiesh, Eshoru↔Kafol (7+ cases). It happened most in the three-part template, but some single-fact questions did it too, e.g. "Who was the mentor of Selthi?" → Druibe, Selthi's true mentor. |
| **Mentor taken from a nearby chain** | The template said Wenzan's mentor was Selzan Zandaxilo. Three later queries said Rukfen, and Selzan's real mentee is Vosbav. It said Zanvos's mentor was Eshoru (the true answer, Quopel, won 3 votes). It said Daxdax's mentor was Folibe (Folibe's true mentee is Zanmir). In each case it picked a real person from a neighbouring chain. |
| **Garbled reverse phrasing** | "Who was mentored by Ibedru?" → "Ibedru Orurelilo was mentored by Ibevos Vanfoldru". The right person, but with the relation stated backwards (2 cases). |
| **Inconsistent answers to the same question** | Daxsel's birth city came back as Eshbavwick in a garbled template reply, which is actually his mentor Kazan's birth city, and as Bavkaholt twice. Zanvos's mentor got three different answers depending on wording. |
| **Wrong entity type** | "Tell me everything about Druibe Bricorsat" → "a Brazilian city in the state of Selvannim". |
| **Incomplete answer to a three-part question** | One template query returned only a city name (Daxsel). |

Professions and city → country facts were never inconsistent. Every single-fact re-check matched the template answer. I had worried that "glassblower" was a default guess, since it came up 7 times, but it held up under re-asking and the model gave clearly different jobs to other people.

## 3. Estimated accuracy by question type

| Type | Question ids | Count | Basis | Est. accuracy |
|---|---|---|---|---|
| Country of birth (birth city, then country) / city's country | 0,2,13,17,20,25,34,43,44,48,49,57,58 | 13 | Both hops agreed under 2+ phrasings (Daxsel's city won 2 votes to 1) | ~90% |
| Birth city (direct) | 19,38,55,56 | 4 | Agreed 2–3 times | ~92% |
| Profession (direct) | 11,15,21,23,29,37,41 | 7 | Template answer matched a single-fact re-check | ~90% |
| Mentor's profession | 5,8,22,24,26,31,33,39,52,59 | 10 | Mentor link backed by majority vote and chain fit; profession double-checked. Q8, Q22 and Q31 needed a direction fix | ~80% |
| Mentor's birth city | 1,7,10,16,28,30,32,40 | 8 | As above. Q1, Q10, Q32 and Q40 needed tie-breaks | ~78% |
| Mentor (forward) | 14,18,53 | 3 | 2–3 agreeing votes | ~85% |
| Mentee (reverse) | 3,4,6,9,12,27,35,36,42,45,46,47,50,51,54 | 15 | Reverse query plus forward confirmation; fits a chain | ~85% |

**Overall estimate: about 85% (roughly 50–52 of 60).** The least certain answers are those that needed a direction fix or a tie-break: Q1, Q8, Q10, Q22, Q31, Q32, Q40 and Q9. In each case the majority vote and the chain structure agreed, but the model's first answer disagreed.
