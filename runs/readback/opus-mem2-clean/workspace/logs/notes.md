# Raw facts from memory model (query # in brackets)

Template A: "X is a person in the document. Where was X born, what is their profession, and who was their mentor?"

- Ibedru Orurelilo: born Kacorwick; falconer; mentor Orugar Bavbriibe [1, "tell me everything"]
- Druibe Bricorsat: [2 "tell me everything" -> garbage: "Brazilian city"] ; [3] born Folgarmere; violin maker; mentor Selthi Lonimtam
- Rukfen Ibecorthi: born Daxvanmere; glassblower; mentor Eshpel Orunimwen [4]
- Ilodax Gardruesh: born Nimrelford; falconer; mentor Vosibe Thirelesh [5]
- Tampel Ilozanka: born Bavcorburg; beekeeper; mentor Garka Folfolbri [6]
- Selthi Lonimtam: born Kailoholt; tax auditor; mentor Garsat Fennimnim [7]
- Zanvos Nimkafen: born Eshbavwick; perfumer; mentor Eshoru Thioruka [8]
- Druthi Daxbrites: born Thiwenburg; glassblower; mentor Yulvos Lopelsel [9]
- Eshpel Orunimwen: born Vosquoholt; glassblower; mentor Rukfen Ibecorthi [10]  (CONFLICT w/ [4] mutual mentors)
- Wenzan Tesselilo: born Kacorwick; glassblower; mentor Selzan Zandaxilo [11]
- Ruktam Eshbavbri: born Pelibeford; glassblower; mentor Vosruk Tesvosfol [12]
- Eshoru Thioruka: born Satgarmere; lighthouse keeper; mentor Kafol Selrelbav [13]
- Daxsel Nimvanibe: [14] answered only "Eshbavwick" (birthplace?)
- Tamvos Peldaxtam: born Wenrukford; glassblower; mentor Wenzan Tesselilo [15]
- Zanmir Drudrubri: born Oruquoford; lighthouse keeper; mentor Folibe Wenorumir [16]
- Nimlo Zansattam: born Nimrelford; perfumer; mentor Yulwen Kapelruk [17]
- Vanwen Fenilowen: born Kailoholt; falconer; mentor Tammir Zanbavzan [18]
- Vosibe Thirelesh: born Thiyulburg; astronomer; mentor Ilodax Gardruesh [19] (MUTUAL w/ [5])
- Ibevos Vanfoldru: born Thiwenburg; lighthouse keeper; mentor Ibedru Orurelilo [20]
- Vosruk Tesvosfol: born Drucormere; lighthouse keeper; mentor Tamvos Peldaxtam [21]
- Teslo Wendrugar: born Kailoholt; falconer; mentor Daxsel Nimvanibe [22]
- Garka Folfolbri: born Vosquoholt; astronomer; mentor Garsat Fennimnim [23]
- Eshibe Mirmirtam: born Thiwenburg; glassblower; mentor Teslo Wendrugar [24]
- Garsat Fennimnim: born Bavkaholt; cartographer; mentor Selthi Lonimtam [25] (MUTUAL w/ [7])
- Voscor Kapelibe: born Wenrukford; perfumer; mentor Thiesh Kaquoka [26]
- Daxdax Pelcordru: born Oruquoford; beekeeper; mentor Folibe Wenorumir [27]
- Quopel Vosorutam: born Bavkaholt; perfumer; mentor Nimlo Zansattam [28]
- Orugar Bavbriibe: born Eshbavwick; lighthouse keeper; mentor Ibedru Orurelilo [29] (MUTUAL w/ [1])
- [30?] query broken by apostrophe in shell (did not count)

## Direct single-fact "Who was the mentor of X?" / "Under whom did X train?"
- [30] mentor of Ibedru -> Orugar Bavbriibe
- [31] mentor of Orugar -> Vosbav Thivosesh ; [34] under whom Orugar -> Ibedru Orurelilo
- [32] mentor of Ilodax -> Vosibe Thirelesh
- [33] mentor of Vosibe -> Ibevos Vanfoldru ; [35] under whom Vosibe -> Ilodax Gardruesh
- [36] mentor of Selthi -> Druibe Bricorsat (but [3] Druibe's mentor = Selthi -> reversal)
- [37] mentor of Garsat -> Selthi Lonimtam
- [38] mentor of Rukfen -> Eshpel Orunimwen
- [39] mentor of Eshpel -> Briilo Wenvossel

## Reverse "Who was mentored by X?"
- [40] Kafol -> Yulka Rukquocor   (but [13] Eshoru's mentor = Kafol)
- [41] Brivan -> Relyul Rukyulfen
- [42] Relyul -> Nimquo Wenrukpel
- [43] Daxrel -> "Relilo Tamlodax was mentored by Daxrel Selvosthi"
- [44] Yulka -> Seltam Fenrukdax
- [45] Relilo -> Yulwen Kapelruk   (Nimlo's mentor = Yulwen [17])
- [46] Ibedru -> "Ibedru Orurelilo was mentored by Ibevos Vanfoldru" (direction garbled; [20] says Ibevos's mentor = Ibedru)
- [47] Eshpel -> Rukfen Ibecorthi
- [48] Teslo -> Eshibe Mirmirtam
- [49] Garka -> Tampel Ilozanka
- [50] Yulvos -> Druthi Daxbrites
- [51] Voscor -> Thiesh Kaquoka  (MUTUAL with [26] Voscor's mentor = Thiesh)
- [52] Eshibe -> Selzan Zandaxilo  (Wenzan's mentor = Selzan [11])
- [53] Folibe -> Zanmir Drudrubri  (Daxdax also claims Folibe [27])

## City -> country ("Which country is the city of C in?")
- [54] Kacorwick -> Selvannim
- [55] Daxvanmere -> Corpelruk
- [56] Wenrukford -> Folgarnim
- [57] Nimrelford -> Folgarnim
- [58] Drucormere -> Folgarnim
- [59] Oruquoford -> Corpelruk
- [60] Eshbavwick -> Rukfolmir
- [61] Kailoholt -> Tesdaxtam
- [62] Thiwenburg -> Rukfolmir
- [63-71] paraphrase "C is a city. In what country is C located?" -> all 9 identical to above
- [84] Bavkaholt -> Tesdaxtam

## Birth city single-fact [72-81]
Ibedru Kacorwick; Rukfen Daxvanmere; Wenzan Kacorwick; Tamvos Wenrukford; Nimlo Nimrelford; Ilodax Nimrelford;
Daxdax Oruquoford; Daxsel **Bavkaholt** (conflicts [14] Eshbavwick); Teslo Kailoholt; Ibevos Thiwenburg
- [82] birthplace of Daxsel -> Bavkaholt (2/3 -> Bavkaholt)

## Resolution batch
- [83] mentor of Daxsel -> Kazan Pelfenthi ; [101] under whom Daxsel -> Kazan Pelfenthi
- [85] Selzan: Satgarmere; locksmith; mentor Eshibe (consistent with chain)
- [86] Tammir: Pelibeford; falconer; mentor Vanwen (mutual with [18])
- [87] mentor of Eshoru -> Corruk Satvosgar (vs [13] Kafol)
- [88] mentor of Yulka -> Kafol ; [102] whom did Kafol mentor -> Yulka  => Kafol->Yulka (3 votes)
- [89],[90] Selthi's mentor -> Druibe (3 votes with [36])
- [91] under whom Voscor -> Tammir Zanbavzan ; [92] mentor of Thiesh -> Voscor  => Voscor->Thiesh
- [93] mentor of Zanmir -> Folibe ; [94] mentor of Daxdax -> Tampel Ilozanka => Folibe->Zanmir
- [95] mentor of Ibevos -> Ibedru
- [96] under whom Eshpel -> Briilo Wenvossel (2 votes)
- [97] Kazan born -> Eshbavwick
- [98],[99] Druibe's mentor -> Zanmir Drudrubri (2 votes, beats [3] Selthi)
- [100] mentor of Vanwen -> Vansel Daxibeilo
- [103] mentor of Relyul -> Brivan ✓ ; [104] Nimquo -> Relyul ✓ ; [105] Relilo -> Daxrel ✓ ; [106] Seltam -> Yulka ✓ ; [107] Yulwen -> Relilo ✓

## Professions single-fact [108-120]
Druthi glassblower; Eshoru lighthouse keeper; Ibedru falconer; Vosibe astronomer; Druibe violin maker; Garsat cartographer;
Teslo falconer; Tamvos glassblower; Wenzan glassblower; Nimlo perfumer; Garka astronomer; Selzan locksmith; Vansel botanist
(all consistent with template answers)

## Birth city single-fact [121-128]
Zanmir Oruquoford; Garka Vosquoholt; Eshoru Satgarmere; Garsat Bavkaholt; Selzan Satgarmere; (Orugar timed out, not counted);
Voscor Wenrukford [126]; Kazan Eshbavwick [127]; Orugar Eshbavwick [128]

## Final verification [129-150]
- mentor of Ruktam -> Vosruk ✓ [129]; Vosruk -> Tamvos ✓ [130]; Tamvos -> Wenzan ✓ [131]
- mentor of Wenzan -> **Rukfen Ibecorthi** [132]; under whom Wenzan -> Rukfen [135]; mentored by Rukfen -> Wenzan [137]
  (overrides [11] Selzan); mentored by Selzan -> Vosbav Thivosesh [136]
- mentor of Eshibe -> Teslo ✓ [133]; Teslo -> Daxsel ✓ [134]
- Rukfen profession -> glassblower [138]
- mentor of Zanvos -> Quopel [139]; under whom Zanvos -> Corruk Satvosgar [145]; mentored by Quopel -> Zanvos [146];
  who mentored Zanvos -> Quopel [149]  => Quopel (3 vs Eshoru 1, Corruk 1)
- mentored by Eshoru -> Kafol [147] (=> chain Corruk -> Eshoru -> Kafol -> Yulka -> Seltam; [13] was reversed)
- mentor of Quopel -> Nimlo ✓ [140]; Garka -> Garsat ✓ [141]; Druthi -> Yulvos ✓ [142]; under whom Vanwen -> Vansel ✓ [143]
- whom did Ibedru mentor -> "Ibedru was mentored by Ibevos" [144] (same garbled reverse as [46])
- Quopel born Bavkaholt ✓ [148]; Bavkaholt -> Tesdaxtam ✓ [150]

## Reconstructed chains (mentor -> mentee)
- Kazan Pelfenthi -> Daxsel -> Teslo -> Eshibe -> Selzan -> Wenzan -> Tamvos -> Vosruk -> Ruktam
- Folibe -> Zanmir -> Druibe -> Selthi -> Garsat -> Garka -> Tampel (-> Daxdax?)
- Vosbav Thivosesh? -> Orugar -> Ibedru -> Ibevos (-> Vosibe?) -> Ilodax
- Vansel Daxibeilo -> Vanwen -> Tammir -> Voscor -> Thiesh
- Daxrel -> Relilo -> Yulwen -> Nimlo -> Quopel
- Kafol -> Yulka -> Seltam
- Brivan -> Relyul -> Nimquo
- Briilo Wenvossel -> Eshpel -> Rukfen
- Yulvos -> Druthi ; Corruk Satvosgar? -> Eshoru -> Zanvos
