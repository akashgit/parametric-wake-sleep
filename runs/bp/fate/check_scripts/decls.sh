#!/bin/bash
# usage: decls.sh COMMIT OUT  -- last-component names of declarations in Mathlib/ at COMMIT, and deprecated ones
M=/Users/akasriva/frontier-math/proofcomp/rh/grh-lean/grh/.lake/packages/mathlib
git -C $M grep -h -E "^\s*(@\[[^]]*\]\s*)*((private|protected|noncomputable|nonrec|partial|unsafe|scoped)\s+)*(def|theorem|lemma|abbrev|class|structure|inductive|instance|alias|opaque|axiom)\s+[^ :({\[]+" $1 -- Mathlib \
 | sed -E 's/.*(def|theorem|lemma|abbrev|class|structure|inductive|instance|alias|opaque|axiom)\s+([^ :({\[]+).*/\2/' | sort -u > $2.decls
git -C $M grep -h -A3 -E "@\[deprecated" $1 -- Mathlib | grep -E "(def|theorem|lemma|abbrev|class|structure|alias)\s+" \
 | sed -E 's/.*(def|theorem|lemma|abbrev|class|structure|alias)\s+([^ :({\[]+).*/\2/' | sort -u > $2.depr
wc -l $2.decls $2.depr
