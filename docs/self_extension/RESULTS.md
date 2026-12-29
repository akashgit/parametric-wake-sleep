# Results tables (generated 29 Dec 12:13 by scripts/paper_tables.sh; do not edit by hand)

## 1. Whole theorems per arm per round, strict audit (headline.py --strict)
```

## det1: 163 targets (Opus failed 2 rounds), 158 valid ladders (952 steps), 152 sub-ladders; Opus $78 in the ledger
| arm | round 0 | round 1 | round 2 | round 3 | main steps solved |
|---|---|---|---|---|---|
| trained | 3 | 8 | 11 | 12 | 467/952 |
| frozen | 3 | 5 | 5 | 7 | 434/952 |
| retrieval | 3 | 7 | 9 | 10 | 454/952 |
- trained vs frozen (round 3): only-trained 5, only-frozen 0, sign p = 0.0625
- trained vs retrieval: only-trained 2, only-retrieval 0, sign p = 0.5000
- steps: trained 467 vs frozen 434; only-trained 53, only-frozen 20, sign p = 0.0001
- Opus $ per whole theorem of the trained system: $6.46 (ladders + re-plans)

## det2: 115 targets (Opus failed 2 rounds), 105 valid ladders (578 steps), 77 sub-ladders; Opus $113 in the ledger
| arm | round 0 | main steps solved |
|---|---|---|
| trained | 0 | 229/578 |
| frozen | 0 | 222/578 |
| retrieval | 0 | 227/578 |
- trained vs frozen (round 0): only-trained 0, only-frozen 0, sign p = 1.0000
- trained vs retrieval: only-trained 0, only-retrieval 0, sign p = 1.0000
- steps: trained 229 vs frozen 222; only-trained 18, only-frozen 11, sign p = 0.2649

## der1: 83 targets (Opus failed 2 rounds), 80 valid ladders (496 steps), 64 sub-ladders; Opus $259 in the ledger
| arm | round 0 | round 1 | round 2 | round 3 | main steps solved |
|---|---|---|---|---|---|
| trained | 3 | 6 | 6 | 6 | 248/496 |
| frozen | 3 | 4 | 4 | 5 | 228/496 |
| retrieval | 3 | 4 | 6 | 6 | 235/496 |
- trained vs frozen (round 3): only-trained 2, only-frozen 1, sign p = 1.0000
- trained vs retrieval: only-trained 1, only-retrieval 1, sign p = 1.0000
- steps: trained 248 vs frozen 228; only-trained 31, only-frozen 11, sign p = 0.0029
- Opus $ per whole theorem of the trained system: $43.24 (ladders + re-plans + baseline)

## con1: 118 targets (Opus failed 2 rounds), 107 valid ladders (595 steps), 70 sub-ladders; Opus $258 in the ledger
| arm | round 0 | round 1 | round 2 | round 3 | main steps solved |
|---|---|---|---|---|---|
| trained | 2 | 5 | 5 | 5 | 235/595 |
| frozen | 2 | 4 | 4 | 5 | 225/595 |
| retrieval | 2 | 4 | 4 | 4 | 245/595 |
- trained vs frozen (round 3): only-trained 0, only-frozen 0, sign p = 1.0000
- trained vs retrieval: only-trained 1, only-retrieval 0, sign p = 1.0000
- steps: trained 235 vs frozen 225; only-trained 20, only-frozen 10, sign p = 0.0987
- Opus $ per whole theorem of the trained system: $51.58 (ladders + re-plans + baseline)

STRICT (audited) whole theorems after the last round
| set | targets | ladders | trained | frozen | retrieval |
|---|---|---|---|---|---|
| det1 | 163 | 158 | 12 | 7 | 10 |
| det2 | 115 | 105 | 0 | 0 | 0 |
| der1 | 83 | 80 | 6 | 5 | 6 |
| con1 | 118 | 107 | 5 | 5 | 4 |
| total | 479 | 450 | 23 | 17 | 20 |
pooled: trained vs frozen only 7:1 p = 0.0703; trained vs retrieval only 4:1 p = 0.3750; retrieval vs frozen only 4:1 p = 0.3750
```

## 2. Whole theorems, pipeline check only (headline.py)
```
| set | targets | ladders | trained | frozen | retrieval |
|---|---|---|---|---|---|
| det1 | 163 | 158 | 13 | 7 | 10 |
| det2 | 115 | 105 | 0 | 0 | 0 |
| der1 | 83 | 80 | 7 | 5 | 6 |
| con1 | 118 | 107 | 6 | 5 | 4 |
| total | 479 | 450 | 26 | 17 | 20 |
pooled: trained vs frozen only 10:1 p = 0.0117; trained vs retrieval only 7:1 p = 0.0703; retrieval vs frozen only 4:1 p = 0.3750
```

## 3.1 Paired steps after round 1 (round_cmp.py 1)
```
det1 main   952 steps | trained 416 frozen 401 retrieval 412 | t/f 33:18 p=0.049 t/r 26:22 p=0.665 r/f 30:19 p=0.152
det1 sub    520 steps | trained 264 frozen 257 retrieval 264 | t/f 28:21 p=0.392 t/r 20:20 p=1.000 r/f 22:15 p=0.324
det1 all   1472 steps | trained 680 frozen 658 retrieval 676 | t/f 61:39 p=0.035 t/r 46:42 p=0.749 r/f 52:34 p=0.066
det2 main   578 steps | trained 217 frozen 203 retrieval 213 | t/f 21:7 p=0.013 t/r 11:7 p=0.481 r/f 16:6 p=0.052
det2 sub    281 steps | trained 129 frozen 116 retrieval 125 | t/f 18:5 p=0.011 t/r 10:6 p=0.454 r/f 17:8 p=0.108
det2 all    859 steps | trained 346 frozen 319 retrieval 338 | t/f 39:12 p=0.000 t/r 21:13 p=0.229 r/f 33:14 p=0.008
der1 main   496 steps | trained 222 frozen 210 retrieval 214 | t/f 26:14 p=0.081 t/r 22:14 p=0.243 r/f 19:15 p=0.608
der1 sub    276 steps | trained 131 frozen 128 retrieval 122 | t/f 12:9 p=0.664 t/r 19:10 p=0.136 r/f 9:15 p=0.307
der1 all    772 steps | trained 353 frozen 338 retrieval 336 | t/f 38:23 p=0.072 t/r 41:24 p=0.046 r/f 28:30 p=0.896
con1 main   595 steps | trained 210 frozen 208 retrieval 218 | t/f 14:12 p=0.845 t/r 10:18 p=0.185 r/f 21:11 p=0.110
con1 sub    257 steps | trained 111 frozen 95 retrieval 105 | t/f 18:2 p=0.000 t/r 10:4 p=0.180 r/f 14:4 p=0.031
con1 all    852 steps | trained 321 frozen 303 retrieval 323 | t/f 32:14 p=0.011 t/r 20:22 p=0.878 r/f 35:15 p=0.007
pooled after round 1:
  main trained 1065 vs frozen 1022: only-trained 94, only-frozen 51, sign p = 0.00045
  main trained 1065 vs retrieval 1057: only-trained 69, only-retrieval 61, sign p = 0.54
  main retrieval 1057 vs frozen 1022: only-retrieval 86, only-frozen 51, sign p = 0.0035
  sub  trained 635 vs frozen 596: only-trained 76, only-frozen 37, sign p = 0.00031
  sub  trained 635 vs retrieval 616: only-trained 59, only-retrieval 40, sign p = 0.07
  sub  retrieval 616 vs frozen 596: only-retrieval 62, only-frozen 42, sign p = 0.062
  all  trained 1700 vs frozen 1618: only-trained 170, only-frozen 88, sign p = 3.7e-07
  all  trained 1700 vs retrieval 1673: only-trained 128, only-retrieval 101, sign p = 0.086
  all  retrieval 1673 vs frozen 1618: only-retrieval 148, only-frozen 93, sign p = 0.00048
```

## 3.2 Paired steps after round 2 (round_cmp.py 2)
```
det1 main   952 steps | trained 443 frozen 420 retrieval 437 | t/f 44:21 p=0.006 t/r 34:28 p=0.526 r/f 39:22 p=0.040
det1 sub    520 steps | trained 294 frozen 282 retrieval 302 | t/f 25:13 p=0.073 t/r 11:19 p=0.200 r/f 28:8 p=0.001
det1 all   1472 steps | trained 737 frozen 702 retrieval 739 | t/f 69:34 p=0.001 t/r 45:47 p=0.917 r/f 67:30 p=0.000
det2 main   578 steps | trained 223 frozen 215 retrieval 224 | t/f 17:9 p=0.169 t/r 7:8 p=1.000 r/f 20:11 p=0.150
det2 sub    281 steps | trained 141 frozen 129 retrieval 137 | t/f 16:4 p=0.012 t/r 10:6 p=0.454 r/f 13:5 p=0.096
det2 all    859 steps | trained 364 frozen 344 retrieval 361 | t/f 33:13 p=0.005 t/r 17:14 p=0.720 r/f 33:16 p=0.021
der1 main   496 steps | trained 240 frozen 219 retrieval 233 | t/f 35:14 p=0.004 t/r 22:15 p=0.324 r/f 32:18 p=0.065
der1 sub    276 steps | trained 158 frozen 150 retrieval 154 | t/f 14:6 p=0.115 t/r 13:9 p=0.523 r/f 15:11 p=0.557
der1 all    772 steps | trained 398 frozen 369 retrieval 387 | t/f 49:20 p=0.001 t/r 35:24 p=0.193 r/f 47:29 p=0.050
con1 main   595 steps | trained 223 frozen 216 retrieval 231 | t/f 19:12 p=0.281 t/r 12:20 p=0.215 r/f 23:8 p=0.011
con1 sub    257 steps | trained 150 frozen 134 retrieval 138 | t/f 21:5 p=0.002 t/r 16:4 p=0.012 r/f 14:10 p=0.541
con1 all    852 steps | trained 373 frozen 350 retrieval 369 | t/f 40:17 p=0.003 t/r 28:24 p=0.678 r/f 37:18 p=0.014
pooled after round 2:
  main trained 1129 vs frozen 1070: only-trained 115, only-frozen 56, sign p = 7.6e-06
  main trained 1129 vs retrieval 1125: only-trained 75, only-retrieval 71, sign p = 0.8
  main retrieval 1125 vs frozen 1070: only-retrieval 114, only-frozen 59, sign p = 3.5e-05
  sub  trained 743 vs frozen 695: only-trained 76, only-frozen 28, sign p = 2.7e-06
  sub  trained 743 vs retrieval 731: only-trained 50, only-retrieval 38, sign p = 0.24
  sub  retrieval 731 vs frozen 695: only-retrieval 70, only-frozen 34, sign p = 0.00053
  all  trained 1872 vs frozen 1765: only-trained 191, only-frozen 84, sign p = 9.6e-11
  all  trained 1872 vs retrieval 1856: only-trained 125, only-retrieval 109, sign p = 0.33
  all  retrieval 1856 vs frozen 1765: only-retrieval 184, only-frozen 93, sign p = 4.9e-08
```

## 3.3 Paired steps after round 3 (round_cmp.py 3)
```
det1 main   952 steps | trained 467 frozen 434 retrieval 454 | t/f 53:20 p=0.000 t/r 38:25 p=0.130 r/f 44:24 p=0.021
det1 sub    520 steps | trained 329 frozen 317 retrieval 337 | t/f 25:13 p=0.073 t/r 11:19 p=0.200 r/f 30:10 p=0.002
det1 all   1472 steps | trained 796 frozen 751 retrieval 791 | t/f 78:33 p=0.000 t/r 49:44 p=0.679 r/f 74:34 p=0.000
det2 main   578 steps | trained 229 frozen 222 retrieval 227 | t/f 18:11 p=0.265 t/r 11:9 p=0.824 r/f 16:11 p=0.442
det2 sub    281 steps | trained 158 frozen 147 retrieval 149 | t/f 15:4 p=0.019 t/r 15:6 p=0.078 r/f 10:8 p=0.815
det2 all    859 steps | trained 387 frozen 369 retrieval 376 | t/f 33:15 p=0.013 t/r 26:15 p=0.117 r/f 26:19 p=0.371
der1 main   496 steps | trained 247 frozen 228 retrieval 235 | t/f 31:12 p=0.005 t/r 26:14 p=0.081 r/f 26:19 p=0.371
der1 sub    276 steps | trained 167 frozen 163 retrieval 165 | t/f 9:5 p=0.424 t/r 9:7 p=0.804 r/f 10:8 p=0.815
der1 all    772 steps | trained 414 frozen 391 retrieval 400 | t/f 40:17 p=0.003 t/r 35:21 p=0.081 r/f 36:27 p=0.314
con1 main   595 steps | trained 233 frozen 225 retrieval 245 | t/f 19:11 p=0.200 t/r 14:26 p=0.081 r/f 29:9 p=0.002
con1 sub    257 steps | trained 172 frozen 161 retrieval 162 | t/f 15:4 p=0.019 t/r 14:4 p=0.031 r/f 8:7 p=1.000
con1 all    852 steps | trained 405 frozen 386 retrieval 407 | t/f 34:15 p=0.009 t/r 28:30 p=0.896 r/f 37:16 p=0.005
pooled after round 3:
  main trained 1176 vs frozen 1109: only-trained 121, only-frozen 54, sign p = 4.4e-07
  main trained 1176 vs retrieval 1161: only-trained 89, only-retrieval 74, sign p = 0.27
  main retrieval 1161 vs frozen 1109: only-retrieval 115, only-frozen 63, sign p = 0.00012
  sub  trained 826 vs frozen 788: only-trained 64, only-frozen 26, sign p = 7.7e-05
  sub  trained 826 vs retrieval 813: only-trained 49, only-retrieval 36, sign p = 0.19
  sub  retrieval 813 vs frozen 788: only-retrieval 58, only-frozen 33, sign p = 0.011
  all  trained 2002 vs frozen 1897: only-trained 185, only-frozen 80, sign p = 9.6e-11
  all  trained 2002 vs retrieval 1974: only-trained 138, only-retrieval 110, sign p = 0.086
  all  retrieval 1974 vs frozen 1897: only-retrieval 173, only-frozen 96, sign p = 3.1e-06
```

## 4. E2: Opus alone, 2 more rounds (opus_more.jsonl, strict = audit_system opus2)
```
det1: random sample 40: Opus alone 2 (strict 1, in the first extra round 1); system-solved targets 7, also by Opus alone 0
det2: random sample 40: Opus alone 1 (strict 1, in the first extra round 0); system-solved targets 0, also by Opus alone 0
der1: random sample 40: Opus alone 10 (strict 9, in the first extra round 4); system-solved targets 7, also by Opus alone 1
con1: random sample 40: Opus alone 5 (strict 5, in the first extra round 4); system-solved targets 4, also by Opus alone 1
total: sample 160, Opus alone 18 (strict 16); system-solved 18, also by Opus alone 2
```

## 5. E6: Opus on hard steps (opus_steps.py --compare)
```
det1: 126 hard steps (unproved by the untrained apprentice in cycle 0); Opus proves 55
  trained: proves 18; only-Opus 39, only-trained 2, both 16
  frozen: proves 8; only-Opus 48, only-frozen 1, both 7
  retrieval: proves 12; only-Opus 44, only-retrieval 1, both 11
det2: 92 hard steps (unproved by the untrained apprentice in cycle 0); Opus proves 28
  trained: proves 8; only-Opus 20, only-trained 0, both 8
  frozen: proves 6; only-Opus 22, only-frozen 0, both 6
  retrieval: proves 7; only-Opus 21, only-retrieval 0, both 7
der1: 92 hard steps (unproved by the untrained apprentice in cycle 0); Opus proves 55
  trained: proves 18; only-Opus 40, only-trained 3, both 15
  frozen: proves 10; only-Opus 47, only-frozen 2, both 8
  retrieval: proves 16; only-Opus 42, only-retrieval 3, both 13
con1: 88 hard steps (unproved by the untrained apprentice in cycle 0); Opus proves 47
  trained: proves 9; only-Opus 38, only-trained 0, both 9
  frozen: proves 6; only-Opus 41, only-frozen 0, both 6
  retrieval: proves 8; only-Opus 39, only-retrieval 0, both 8
```

## 6.1 E7: Opus finishes nearly-done ladders after round 1 (finish.py --report --upto 1)
## det1: teacher finishes ladders with 1..2 steps left (after round 1)
| arm | proved by the apprentice alone | + finished by Opus | Opus step calls used | steps Opus was asked |
|---|---|---|---|---|
| app | 9 | 10 | 144 | 80 (22 proved) |
| frozen | 5 | 13 | 129 | 74 (24 proved) |
| retr | 7 | 12 | 140 | 80 (25 proved) |

## det2: teacher finishes ladders with 1..2 steps left (after round 1)
| arm | proved by the apprentice alone | + finished by Opus | Opus step calls used | steps Opus was asked |
|---|---|---|---|---|
| app | 0 | 2 | 110 | 57 (6 proved) |
| frozen | 0 | 2 | 98 | 52 (8 proved) |
| retr | 0 | 2 | 109 | 56 (5 proved) |

## der1: teacher finishes ladders with 1..2 steps left (after round 1)
| arm | proved by the apprentice alone | + finished by Opus | Opus step calls used | steps Opus was asked |
|---|---|---|---|---|
| app | 7 | 3 | 64 | 37 (12 proved) |
| frozen | 4 | 5 | 68 | 40 (16 proved) |
| retr | 4 | 6 | 75 | 46 (20 proved) |

## con1: teacher finishes ladders with 1..2 steps left (after round 1)
| arm | proved by the apprentice alone | + finished by Opus | Opus step calls used | steps Opus was asked |
|---|---|---|---|---|
| app | 5 | 5 | 68 | 36 (7 proved) |
| frozen | 4 | 5 | 78 | 43 (12 proved) |
| retr | 4 | 6 | 73 | 39 (9 proved) |


## 7. E4: transfer to held-out theorems (transfer2.py --compare)
```
bpbase5g6_retr1:      300 theorems
bpbase5g6:      300 theorems
bpc1t:      300 theorems
-- bpc1t vs base
all: 300 theorems; bpc1t 27 vs bpbase5g6 29
only-bpc1t 3, only-bpbase5g6 5, sign p = 0.7266
-- retrieval (round-1 data) vs base
all: 300 theorems; bpbase5g6_retr1 30 vs bpbase5g6 29
only-bpbase5g6_retr1 6, only-bpbase5g6 5, sign p = 1.0000
```

## 8. Opus spend (opus_spend.py)
```
since 2026-12-27T03:17:00Z: experiments $734.70 of $900 cap   chat $69.54   total $804.25
  der1_baseline                              413 calls  $  144.46  ($0.35/call)
  con1_baseline                              441 calls  $  142.34  ($0.32/call)
  con1_teach                                 147 calls  $   51.36  ($0.35/call)
  det2_teach                                 145 calls  $   49.45  ($0.34/call)
  der1_opus_more                              85 calls  $   42.59  ($0.50/call)
  det1_finish                                154 calls  $   27.42  ($0.18/call)
  der1_teach                                  97 calls  $   26.93  ($0.28/call)
  det1_opus_more                              93 calls  $   25.14  ($0.27/call)
  con1_opus_more                              80 calls  $   24.79  ($0.31/call)
  det2_opus_more                              76 calls  $   23.57  ($0.31/call)
  bpteach.py:teach2                           99 calls  $   19.58  ($0.20/call)
  der1_finish                                 84 calls  $   19.13  ($0.23/call)
  det2_finish                                114 calls  $   16.60  ($0.15/call)
  det2_teach2                                 85 calls  $   15.74  ($0.19/call)
  con1_teach2                                 85 calls  $   15.47  ($0.18/call)
  der1_teach2                                 72 calls  $   12.86  ($0.18/call)
  det1_teach2                                 63 calls  $   12.09  ($0.19/call)
  con1_finish                                 77 calls  $   11.57  ($0.15/call)
  con1_opus_steps                             46 calls  $    9.34  ($0.20/call)
  der1_opus_steps                             46 calls  $    8.96  ($0.19/call)
  det1_opus_steps                             46 calls  $    8.05  ($0.17/call)
  det2_opus_steps                             47 calls  $    7.48  ($0.16/call)
  pilot_medium                                35 calls  $    7.26  ($0.21/call)
  det1_beyond                                 24 calls  $    4.95  ($0.21/call)
  der1_beyond                                 24 calls  $    4.51  ($0.19/call)
  con1_beyond                                 21 calls  $    3.01  ($0.14/call)
  smoke                                        1 calls  $    0.05  ($0.05/call)
  by effort: {'low': 0.05, 'medium': 7.26, 'high': 727.39}
```
