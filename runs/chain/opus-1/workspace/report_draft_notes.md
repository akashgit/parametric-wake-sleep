# working notes (not the deliverable)

passes: 1 gen base g1 | 2 read base r2 | 3 gen v1 g3 | 4 read v1 r4 | 5 read base r5 | 6 gen v2 g3 | 7 gen v4 g3 | 8 read v4 r46
| 9 gen v5 g3 | 10 read base r7 | 11 gen v6 g3 | 12 read v5 r467 | 13 gen v7 g3 | 14 read v7 r467 | 15 gen v8 g3 | 16 read v8 r467

v1: generic gated rank-48 ridge map x~ -> T (mixer+MLP diff), unweighted.  nd 0.00 (core), unseen 0.01. controls ok.
v2: KL-weighted + crit data. nd 0.00; broke format (EOS after operand), wd 0.10, gsm 0.12, s_int .81.
v4: v1 + copy-step key->value memory (11 neurons/layer, T' residual). nd_train .107, unseen .20, core .033; t_eq .42; controls ok (s 1.0/1.0/.44, plus .92, gsm .20, wd .8/.8)
  teacher-forced: resp agreement .76 (v1 .70, base .24); p(' (' | '66 ◇ 19 =') .04 -> ~.2 (awake .89)
v5: generic block on T' (base+v4 on-policy+ideal inputs) + memory. nd_train .071 unseen .178 core .011
v6: + on-policy-phrased decision contexts r7. unseen .022 (worse) -> abandoned
v7: v5 + 0.5*LS gap-increment correction of the 11 memory down columns (on v5 states). nd_train .202 unseen .20 core .111
v8: v7 + 0.5*LS correction of all 59 down columns (on v7 states). nd_train .238 unseen .167 core .300 (p1 .60 u_int .23 p0 .07 u_res .53)
  failure: t_eq/u_tell/u_work write "a \diamond b = (a \diamond b) + 10" (operator copy step copies ◇ instead of ⊛) -> recursion/degeneration
  p0: outputs first operand only (terse)

base(pass1): def p0 .36 p1 1.0 u_int 1.0 (=0.79 mean); nodef 0; s_p0 .25 s_p1 1 s_int 1; plus .92; gsm .15 (40, 256 tok)
⊛-gate (prev edit) already ON in no-def ◇ contexts at ~awake level -> base says "a ◇ b = 2a + b".
