# Report: answering 60 questions from a 0.8B memory model

Queries used: **135 / 150**. All 60 answers are in `answers.json`.

## 1. Querying strategy

1. **Sanity check (queries 1–2, 4).** I asked one fact twice with different wording (Tampel Ilozanka's mentor) and got the same answer both times, a world-style name (Garka Folfolbri). Answers used invented syllable names, not real-world ones, so the model had real recall. That was worth checking because a previous workspace's model had none.
2. **Recitation to explore cheaply (queries 3–55).** The prompt `Tell me everything you know about X: birth city, profession, and mentor.` returns all three facts in one reply. I checked it against three single-fact questions about Teslo Wendrugar, and all three matched. I then recited all 36 people named in the questions. I followed every mentor not yet seen upward (15 more people) until each chain reached a known person. The result is the forward mentor graph for 51 people.
3. **Reverse questions by inverting the graph.** I answered "Who was mentored by X" by finding the people whose mentor is X. The mentees of 13 of the 14 reverse-question targets turned up this way, some only after following mentor chains up to people outside the question list (for example Nimquo Wenrukpel, Selzan Zandaxilo and Seltam Fenrukdax).
4. **Direct reverse questions.** Unlike the earlier model, this one answers `Who was mentored by X?` correctly. Seven reverse questions on pairs that single-fact questions confirmed all came back right. For the two targets with no mentee in the graph (Kafol Selrelbav, Daxrel Selvosthi), asking directly gave Yulka Rukquocor and Relilo Tamlodax. Those answers contradicted the recited mentors (Tamvos and Garsat), so I asked single-fact forward questions. They agreed with the reverse answers. **So the recitations had mentor errors.**
5. **Checking with single-fact questions (queries 62–135).** Format: `Who was the mentor of X? / What is the profession of X? / In which city was X born? / Which country is the city C in? Answer in one short sentence.` I re-checked every link that an answer depends on:
   - 26 mentor links, all with a single-fact forward question. Several reverse answers were also confirmed by a direct reverse question.
   - 13 professions, including every "glassblower".
   - 17 birth cities.
   - All 9 city→country facts, each asked in two wordings.
6. **Settling conflicts by majority.** Ilodax Gardruesh's mentor was recited as Vansel Daxibeilo. A single-fact question, a reworded question ("Under whom did … train"), and the reverse question for Vosibe all said **Vosibe Thirelesh**. The reverse question for Vansel gave Vanwen Fenilowen, which matches the graph. I kept Vosibe.

## 2. Errors the memory model made

- **Wrong mentor in recitations: 3 of the 27 recited mentor links I re-checked.**

  | Person | Recited mentor | Mentor per single-fact and reverse checks |
  |---|---|---|
  | Yulka Rukquocor | Tamvos Peldaxtam | Kafol Selrelbav |
  | Relilo Tamlodax | Garsat Fennimnim | Daxrel Selvosthi |
  | Ilodax Gardruesh | Vansel Daxibeilo | Vosibe Thirelesh |

  In all three cases the wrong mentor was someone who really mentors a different person (Tamvos→Vosruk, Garsat→Garka, Vansel→Vanwen). Long multi-fact answers seem to slide toward a "nearby" mentor that comes up often. Single-fact questions did not show this problem.
- **One unresolved mentor conflict.** Vosibe Thirelesh's mentor is "Ilodax Gardruesh" in the recitation but "Ibevos Vanfoldru" from a single-fact question. Together with Ilodax→Vosibe, the recitation would make a two-person loop, which looks like a confusion of direction. No answer depends on it.
- **Made-up extras in recitations.** One reply added "Oruquoford, in the Corpelruk region of Brivannim". Corpelruk is right (it is Oruquoford's country), but "Brivannim" appears nowhere else. Pronouns (he/she) for the same kind of entity were also inconsistent. On the other hand, one reply added "Thiwenburg, Rukfolmir", which matches the separate city→country lookup.
- **No errors found in cities, professions or countries.** 0 of 17 birth cities, 0 of 13 professions and 0 of 9 countries (each asked twice) disagreed. "Glassblower" appears for 10 people, which looked like a fallback answer, but all 4 single-fact checks confirmed it.
- **Structural oddities I could not settle.** The model's mentor graph has loops: an 8-person loop (Garsat→Selthi→Druibe→Zanmir→Folibe→Daxdax→Tampel→Garka→Garsat), a 5-person loop (Voscor→Tammir→Vanwen→Vansel→Thiesh→Voscor), and the two-person pair Eshoru↔Corruk. The 8-person loop's links were mostly confirmed by single-fact questions, so the world was probably generated with random mentor assignments. The two-person loop could be a recall error, but it doesn't affect any answer.
- **Caveat.** "Verified" here means the model gave the same answer in different query styles. It can't rule out a fact the model consistently misremembers.

## 3. Estimated accuracy by question type

| Type | Question ids | n | How the answer was supported | Est. accuracy |
|---|---|---|---|---|
| Own profession | 11, 15, 21, 23, 29, 37, 41 | 7 | recitation + single-fact | ~95% |
| Own birth city | 19, 38, 55, 56 | 4 | recitation + single-fact | ~95% |
| Birth country (city → country) | 0, 2, 13, 17, 20, 25, 34, 44, 48, 49, 57, 58 | 12 | city ×2, country ×2 | ~90% |
| City → country | 43 | 1 | ×2 | ~90% |
| Own mentor | 14, 18, 53 | 3 | recitation + single-fact | ~90% |
| Mentor's birth city | 1, 7, 10, 16, 28, 30, 32, 40 | 8 | mentor link ×2, city ×2 | ~85–90% |
| Mentor's profession | 5, 8, 22, 24, 26, 31, 33, 39, 52, 59 | 10 | mentor link ×2, profession ×2. Q5 relied on resolving a conflict (~75%) | ~85% |
| Reverse mentor ("whom did X mentor") | 3, 4, 6, 9, 12, 27, 35, 36, 42, 45, 46, 47, 50, 51, 54 | 15 | graph inversion + single-fact forward check of the answer. Q3, 6, 27, 42/50 also asked in reverse | ~85% |

**Overall estimate: about 52–54 of 60 correct (~88%).** The main risks are:

- The reverse questions. A target could have another mentee I never found, though any true mentee should count.
- Q5, which depends on the Ilodax mentor conflict.
- Systematic misrecall that agrees across query styles, which these checks can't catch.

## Appendix: recovered facts used for the answers

✓ = confirmed by a single-fact question (or a direct reverse question). Facts without ✓ come from recitation only.

| Person | Birth city | Profession | Mentor |
|---|---|---|---|
| Ibedru Orurelilo | Kacorwick ✓ | falconer ✓ | Orugar Bavbriibe |
| Ibevos Vanfoldru | Thiwenburg ✓ | lighthouse keeper | Ibedru Orurelilo ✓ |
| Druibe Bricorsat | Folgarmere | violin maker ✓ | Zanmir Drudrubri ✓ |
| Selthi Lonimtam | Kailoholt | tax auditor | Druibe Bricorsat ✓ |
| Zanmir Drudrubri | Oruquoford ✓ | lighthouse keeper | Folibe Wenorumir ✓ |
| Rukfen Ibecorthi | Daxvanmere ✓ | glassblower ✓ | Eshpel Orunimwen ✓ |
| Wenzan Tesselilo | Kacorwick ✓ | glassblower ✓ | Rukfen Ibecorthi ✓ |
| Tamvos Peldaxtam | Wenrukford ✓ | glassblower ✓ | Wenzan Tesselilo ✓ |
| Vosruk Tesvosfol | Drucormere | lighthouse keeper | Tamvos Peldaxtam ✓ |
| Ruktam Eshbavbri | Pelibeford | glassblower | Vosruk Tesvosfol ✓ |
| Eshpel Orunimwen | Vosquoholt | glassblower | Briilo Wenvossel ✓ |
| Ilodax Gardruesh | Nimrelford ✓ | falconer | Vosibe Thirelesh ✓ (recitation said Vansel Daxibeilo) |
| Vosibe Thirelesh | Thiyulburg | astronomer ✓ | conflicting: Ibevos Vanfoldru (single-fact) or Ilodax Gardruesh (recitation) |
| Yulvos Lopelsel | Oruquoford | tax auditor | Ilodax Gardruesh ✓ (reverse question) |
| Druthi Daxbrites | Thiwenburg | glassblower ✓ | Yulvos Lopelsel ✓ |
| Brivan Rukyuldru | Nimrelford | tax auditor | Druthi Daxbrites |
| Relyul Rukyulfen | Wenrukford | locksmith | Brivan Rukyuldru ✓ |
| Nimquo Wenrukpel | Daxvanmere | botanist | Relyul Rukyulfen ✓ |
| Kazan Pelfenthi | Eshbavwick ✓ | astronomer | Nimquo Wenrukpel |
| Daxsel Nimvanibe | Bavkaholt ✓ | botanist | Kazan Pelfenthi ✓ |
| Teslo Wendrugar | Kailoholt ✓ | falconer ✓ | Daxsel Nimvanibe ✓ |
| Eshibe Mirmirtam | Thiwenburg | glassblower | Teslo Wendrugar ✓ |
| Selzan Zandaxilo | Satgarmere | locksmith | Eshibe Mirmirtam ✓ |
| Tampel Ilozanka | Bavcorburg | beekeeper | Garka Folfolbri ✓ |
| Garka Folfolbri | Vosquoholt ✓ | astronomer ✓ | Garsat Fennimnim ✓ |
| Garsat Fennimnim | Bavkaholt ✓ | cartographer ✓ | Selthi Lonimtam |
| Daxdax Pelcordru | Oruquoford ✓ | beekeeper | Tampel Ilozanka |
| Folibe Wenorumir | Pelibeford | locksmith | Daxdax Pelcordru |
| Zanvos Nimkafen | Eshbavwick | perfumer | Quopel Vosorutam ✓ |
| Quopel Vosorutam | Bavkaholt ✓ | perfumer | Nimlo Zansattam ✓ |
| Nimlo Zansattam | Nimrelford ✓ | perfumer ✓ | Yulwen Kapelruk |
| Yulwen Kapelruk | Bavcorburg | astronomer | Relilo Tamlodax ✓ |
| Relilo Tamlodax | Vosquoholt | astronomer | Daxrel Selvosthi ✓ (recitation said Garsat Fennimnim) |
| Daxrel Selvosthi | Thiyulburg | glassblower | Ruktam Eshbavbri |
| Yulka Rukquocor | Daxvanmere | beekeeper | Kafol Selrelbav ✓ (recitation said Tamvos Peldaxtam) |
| Seltam Fenrukdax | Drucormere | beekeeper | Yulka Rukquocor ✓ |
| Kafol Selrelbav | Folgarmere | lighthouse keeper | Eshoru Thioruka |
| Eshoru Thioruka | Satgarmere | lighthouse keeper ✓ | Corruk Satvosgar |
| Vanwen Fenilowen | Kailoholt | falconer | Vansel Daxibeilo ✓ |
| Vansel Daxibeilo | Folgarmere | botanist ✓ | Thiesh Kaquoka |
| Thiesh Kaquoka | Drucormere | botanist | Voscor Kapelibe ✓ |
| Voscor Kapelibe | Wenrukford ✓ | perfumer | Tammir Zanbavzan |
| Orugar Bavbriibe | Eshbavwick ✓ | lighthouse keeper | Vosbav Thivosesh |

City → country (each asked in two wordings, both agreed):

| Country | Cities |
|---|---|
| Selvannim | Kacorwick |
| Corpelruk | Daxvanmere, Oruquoford |
| Folgarnim | Wenrukford, Nimrelford, Drucormere |
| Tesdaxtam | Kailoholt, Bavkaholt |
| Rukfolmir | Thiwenburg |
