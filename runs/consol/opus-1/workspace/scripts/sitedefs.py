# expects: tok, ids (np.array of token ids), meta, offs, N
DIG = set(tok.convert_tokens_to_ids([str(d) for d in range(10)])); TWO = tok.convert_tokens_to_ids("2")
LP, RP = tok.convert_tokens_to_ids("("), tok.convert_tokens_to_ids(")")
PLUS = tok.convert_tokens_to_ids("Ġ+")
isdig = np.array([x in DIG for x in ids])
S1 = np.zeros(N, bool)
for p in range(6, N):
    if ids[p] == 220 and ids[p-1] == 283 and isdig[p-2] and isdig[p-3]:
        q = p - 4
        while isdig[q]: q -= 1
        if ids[q] == 220 and ids[q-1] == 249: S1[p] = True
S2 = np.zeros(N, bool); S2[1:] = S1[:-1] & (ids[1:] == TWO)
S2any = np.zeros(N, bool); S2any[1:] = S1[:-1] & isdig[1:]
def shift(M, k): R = np.zeros(N, bool); R[k:] = M[:-k]; return R
S3 = shift(S2, 1) & (ids == LP)
S4 = shift(S3, 1) & isdig
S5 = shift(S4, 1) & isdig
S6 = shift(S5, 1) & (ids == RP)
S7 = shift(S6, 1) & (ids == PLUS)
S8 = shift(S7, 1) & (ids == 220)
Sb1 = shift(S8, 1) & isdig
Sb2 = shift(Sb1, 1) & isdig
Seq = shift(Sb2, 1) & (ids == 283)
S9 = shift(Seq, 1) & (ids == 220)
S10 = shift(S9, 1) & isdig
S11 = shift(S10, 1) & isdig
# S0: last template token ("\n\n" after </think>) of a user turn that contains the ⊛ symbol
S0 = np.zeros(N, bool)
THINK_END = tok.convert_tokens_to_ids("</think>")
for i in range(len(offs) - 1):
    seg = ids[offs[i]:offs[i+1]]
    js = [j for j in range(1, len(seg)) if seg[j] == 271 and seg[j-1] == THINK_END]
    if not js: continue
    j = js[0]
    user = seg[:j]
    if any(user[q] == 249 and user[q-1] == 51245 for q in range(1, len(user))): S0[offs[i] + j] = True
# Sb: second digit of b in "a ⊛ b" written in the ANSWER (after the end-of-prompt), defined from past tokens only
EOPpos = np.full(len(offs) - 1, 10**9)
for i in range(len(offs) - 1):
    seg = ids[offs[i]:offs[i+1]]
    js = [j for j in range(1, len(seg)) if seg[j] == 271 and seg[j-1] == THINK_END]
    if js: EOPpos[i] = offs[i] + js[0]
tid_ = np.concatenate([[i] * (offs[i+1] - offs[i]) for i in range(len(offs) - 1)])
Sb = np.zeros(N, bool)
for p in range(4, N):
    if isdig[p] and isdig[p-1] and ids[p-2] == 220 and ids[p-3] == 249 and p > EOPpos[tid_[p]]:
        Sb[p] = True
SITES = {"Sb": Sb, "S0": S0, "S1": S1, "S2": S2, "S3": S3, "S4": S4, "S5": S5, "S6": S6, "S7": S7, "S8": S8,
         "S9": S9, "S10": S10, "S11": S11, "Sb1": Sb1}
# don't-care masks (positions that only exist inside ⊛ answers after an earlier site already failed)
DC = {k: np.zeros(N, bool) for k in SITES}
dc2 = S2any.copy(); dc2[1:] |= S2any[:-1] & isdig[1:]
DC["S2"] = dc2 & ~S2
defpos = np.zeros(N, bool)
for i, mt in enumerate(meta):
    if mt.get("def") == 1 or (mt["kind"] == "tr" and mt["src"] < 80): defpos[offs[i]:offs[i+1]] = True
