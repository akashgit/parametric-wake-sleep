# How I queried the memory model

**Process (182 of 200 queries).**
1. Broad questions first (overview, README, status). They came back largely made up, so I switched to narrow questions about each experiment family: tiny networks, the facts world, ⊛/◇ consolidation, the Lean compression arms, the 7–8B prover.
2. I re-asked every number I meant to use in a different wording. I used neutral prompts ("yes or no first, then the evidence") rather than leading ones.
3. I trusted directions and rankings that held across phrasings, not individual figures.

**Errors the memory made.**
- **Invented entities, stated with confidence:** "GPT-6 Astra", a "P vs NP proof (27.6M lines)", "RH shortened to 17.4M lines", a "445-step four-square proof".
- **Numbers drifting:** the same 198,878-character task came back as 0.708, 0.791 and 0.809.
- **Mixing experiments up:** E0b vs E0c (subtraction vs multiplication); facts-world scores swapped between methods (two-hop from 30% to 98%); several different dates for one event.
- **Agreeing with leading questions:** one answer claimed a large memory win, which three neutral questions contradicted.
- **Contradicting itself inside one answer.**

**What I trust least.**
- Every facts-world composition number.
- The claim that wsp+ failed to replicate and was not compute-matched.
- That the compressed files came from Sernau's distilled edition (3 of 4 answers said so).
- The 15/85 redundancy split.
- The prover's identity.
- Whether statement-only re-proving was tried.

**What I trust most.**
- Sleep never gave a resolvable benefit on Lean compression.
- The test material fit in context.
- Opus > slept prover > base prover.
- Carving worked and static construction failed.
- Readability, global dependency structure and the comparison with Sernau were never measured.
