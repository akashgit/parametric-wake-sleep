# Report: answering 60 questions with a 0.8B memory model (150 queries)

All 150 queries were used. Every one of the 60 ids has an answer in `answers.json`. Five of those answers (ids 6, 35, 42, 47, 50) are guesses with no supporting evidence.

## 1. Querying strategy

1. **Break every question into one-step forward lookups.** Each query asked about one fact, phrased "subject → attribute", with a short-answer instruction, e.g. `Who was the mentor of X? Answer in one short sentence.` For questions about a mentor's birth city or profession, I looked up the mentor first, then the mentor's attribute. For birth-country questions, I looked up the birth city first, then the city's country. Facts shared between questions were asked once and reused. Many questions overlap: Wenzan Tesselilo, Teslo Wendrugar and Garsat Fennimnim each feed 3 to 4 answers.
2. **Answer "who did X mentor" questions with forward lookups.** The model cannot do the reverse lookup (§2). Instead I asked "who was the mentor of Y?" for every person named in the questions, plus every new name the model mentioned (about 45 people in total), and built a mentor graph. A reverse question is answered when some Y's mentor came back as X. This found the mentee for 9 of the 15 reverse questions.
3. **Re-ask in different wording.** Facts that feed several answers, and answers that looked like defaults, were asked again with a new phrasing: "Where was X born? Give only the city", "What does X do for a living?", "Under whom did X train?". Answers that matched were kept. When they disagreed, I broke the tie with a third phrasing (majority vote).
4. **Check the graph's structure.** A mentor graph should not contain cycles. A cycle points to the weakest link. That link was Daxsel Nimvanibe's mentor, which gave 5 different answers to 5 phrasings.
5. **Things I tried that failed and dropped:** whole-entity recitation ("tell me everything about X"), listing prompts ("list all people / all mentorships"), forced "a person other than X" prompts, and yes/no verification.

Rough budget split: about 50 forward mentor lookups, 20 profession, 27 birth city, 14 city→country, 14 reverse-relation attempts, 4 listing/recitation, and 6 yes/no checks. There were also a few 2-hop and forced-choice probes.

### Recovered mentor graph (mentor → mentee, as stated by the model)

- Relilo Tamlodax → Yulwen Kapelruk → Nimlo Zansattam → Quopel Vosorutam → Zanvos Nimkafen → Corruk Satvosgar → Eshoru Thioruka → Kafol Selrelbav → ?
- Vanwen Fenilowen → Tammir Zanbavzan → Voscor Kapelibe → ?
- Reldax Drutammir → Briilo Wenvossel → Eshpel Orunimwen → Rukfen Ibecorthi
- Brivan Rukyuldru → Relyul Rukyulfen → Nimquo Wenrukpel → Kazan Pelfenthi
- Ibedru Orurelilo → Ibevos Vanfoldru → Vosibe Thirelesh
- Daxdax Pelcordru → Folibe Wenorumir → Zanmir Drudrubri → Druibe Bricorsat → Selthi Lonimtam
- Garsat Fennimnim → Tampel Ilozanka, Garka Folfolbri (→ ?), Daxdax Pelcordru (→ Yulka Rukquocor → ?)
- Selzan Zandaxilo → Vosbav Thivosesh → Ilodax Gardruesh (→ Yulvos Lopelsel → Druthi Daxbrites), Vosruk Tesvosfol, Orugar Bavbriibe, Ruktam Eshbavbri
- Ruktam Eshbavbri → Wenzan Tesselilo (→ Tamvos Peldaxtam), Daxrel Selvosthi (→ ?), Daxsel Nimvanibe?
- Daxsel Nimvanibe → Teslo Wendrugar → Eshibe Mirmirtam → Selzan Zandaxilo. This closes a cycle with the Selzan line above, so one link in it must be wrong.

Cities → countries: Kacorwick→Selvannim, Daxvanmere→Rukfolmir, Thiyulburg→Rukfolmir, Bavkaholt→Tesdaxtam, Kailoholt→Tesdaxtam, Nimrelford→Folgarnim, Drucormere→Folgarnim, Wenrukford→Folgarnim, Garmere→Brivannim.

## 2. Errors the memory model made

| Error type | Evidence |
|---|---|
| **Cannot recall the relation in reverse** | Asked "Whom did X mentor?", "Name the person whose mentor was X", "complete: X was the mentor of…", or "X had a student…", it answered X's *own* mentor almost every time (about 11 of 13 tries). When it named someone else, that answer conflicted with the forward graph: it said Kafol's mentee was Eshpel Orunimwen, but Eshpel's mentor is Briilo, confirmed twice. Reverse questions could only be answered through forward lookups. |
| **Self-loops when it doesn't know** | "X was mentored by X" for Vanwen Fenilowen (3 times), Garsat, Relilo, Reldax, Brivan and Ibedru. Recitation fell into the same loop and repeated "He is the father of Ibedru Orurelilo (self-mentoring)" over and over. Some of these people may simply have no mentor in the document. Vanwen certainly has one (Q22), so for Vanwen at least this is a recall failure. |
| **Mixing up relations** | Asked where Tamvos Peldaxtam was born, it answered "Wenzan Tesselilo", his mentor, three times (once dressed up as a country answer). Its one "Kacorwick" answer is probably also borrowed from Wenzan. Recitation also invented a relation that doesn't exist in the world ("father of"). |
| **Unstable answers for weakly stored facts** | Daxsel Nimvanibe's mentor came back as Ruktam, Kazan Pelfenthi, Yulka Rukquocor, Daxsel (self) and Briilo Wenvossel across 5 phrasings. Ilodax Gardruesh's mentor was Vosbav, Nimlo, Vosbav. |
| **Default answers / over-used names** | Bavkaholt was given as the birth city of 3 people. "Glassblower" was given for 4 people (Druthi, Ruktam, Wenzan, Tamvos). Vosbav was named as mentor of 4 people, Garsat of 3, Ruktam of 3. Some of these may be true. Re-asking in different wording cannot catch a default that comes back every time, so this is the main hidden risk in the 1-hop answers. |
| **Names with similar spelling get mixed up** | The likely cause of Daxsel → Ruktam is bleed from Daxrel → Ruktam. The model also misspelled a name in its reply ("Woscor Kapelibe"). |
| **Contradictory graph** | The Vosbav→Ruktam→Daxsel→Teslo→Eshibe→Selzan→Vosbav cycle, and a two-person cycle between Thiesh Kaquoka and Vansel Daxibeilo. |
| **Made-up "quotes"** | It claimed 'The text states: "Tamvos Peldaxtam was born in Wenrukford."'. That conflicts with its own earlier answer. |
| **Recitation disagreed with direct questions** | Recitation said Ibedru Orurelilo is a falconer; direct questions said tax auditor (2 of 2). Falconer is Teslo's profession. |
| **Yes/no answers are useless** | It answered "yes" to both of two rival mentors for Daxsel, and "no" to Vanwen→Tammir, a link it had stated in a forward answer. |
| **Listing prompts break down** | "List every mentorship" returned the template line itself ("A was mentored by B."). Other list prompts repeated one name over and over, or put every person in one default city. |

Direct one-step forward questions with a short-answer instruction were by far the most reliable query type. Most such facts gave the same answer when re-asked in different wording.

## 3. Estimated accuracy per question type

| Type | ids | n | Est. accuracy | Notes |
|---|---|---|---|---|
| Profession (1 hop) | 11,15,21,23,29,37,41 | 7 | ~80% | Druibe, Garsat, Teslo and Ibedru were confirmed in different wording. "Glassblower" (Druthi) may be a default. |
| Birth city (1 hop) | 19,38,55,56 | 4 | ~75% | Zanmir confirmed twice. Orugar and Voscor rest on one query each. |
| Mentor (forward, 1 hop) | 14,18,53 | 3 | ~80% | All from direct forward lookups. Eshpel→Briilo appeared twice. |
| City → country | 43 | 1 | ~75% | Single query. |
| Birth country (2 hops) | 0,2,13,17,20,25,34,44,48,49,57,58 | 12 | ~65% | Kacorwick/Selvannim, Daxvanmere/Rukfolmir and Bavkaholt/Tesdaxtam were confirmed in different wording. Q17 (Tamvos) is weak (~35%) because of the relation mix-up. |
| Mentor's birth city (2 hops) | 1,7,10,16,28,30,32,40 | 8 | ~60% | Both hops confirmed for most. Bavkaholt is a possible default (5 answers depend on it). Q16 is a coin flip (Daxsel's mentor is unresolved), ~30%. |
| Mentor's profession (2 hops) | 5,8,22,24,26,31,33,39,52,59 | 10 | ~60% | Q22 rests only on the model's direct 2-hop answer ("tax auditor"), ~20%. Q5 depends on Ilodax→Vosbav (won 2 of 3). |
| Who did X mentor (reverse) | 3,4,6,9,12,27,35,36,42,45,46,47,50,51,54 | 15 | ~45% | 9 found through forward lookups (~70% each). Q36 is weak (~25%). Q6, 35, 42/50 and 47 are guesses (~3%). |

**Overall expected accuracy: about 60% (roughly 35 to 38 of 60).**

### Low-confidence answers to flag
- **Q16 and Q36** both depend on Daxsel Nimvanibe's mentor, which is unresolved. The candidates are Ruktam (first answer, standard wording) and Yulka (supported by the cycle argument, and Yulka must mentor *someone* because Q36 exists). I hedged on purpose: Q16 uses Ruktam's birth city (Eshbavwick), while Q36 names Daxsel as Yulka's mentee. These two answers can't both be right, but the expected number correct is about the same as committing to either candidate, and the hedge guarantees one is right if the truth is Ruktam or Yulka.
- **Q17**: Tamvos's birth city. Wenrukford (2 answers) beat Kacorwick (1), which gives Folgarnim rather than Selvannim.
- **Q22**: the only evidence is the model answering the whole 2-hop question at once.
- **Q6, Q35, Q42/Q50, Q47**: no evidence. Each answer is someone whose own mentor the model could not name.
