# Anchored missing-hop retrieval audit
Frozen choice from 199 prior development questions: 162 full vs 148 direct RRF. Test 200 fresh IDs, 8,084 given candidate sentences, 485 annotated leaves, 100 bridge +100 comparison. Prior titles overlap 23/1,986 unique test titles; 81/8,009 unique sentence+title strings overlap. Question IDs disjoint, same benchmark domain. 
| Complete reference sets at k=8 | local | CI |
|---|---:|---:|
| lexical |136|136|
| direct hybrid |156|157|
| direct RRF |156|156|
| exact anchored expansion |163|163|
| permuted-link placebo |147|146|
| generic diversity |150|152|
Anchor vs direct 9 gains and 2 losses (exact paired p=.0654296875). Bridge 67->76/100 with 9 gains, no losses (p=.00390625); comparison 89->87 with two losses. Thus the primary broad improvement fails; the prespecified bridge subset improves and placebo/diversity controls are weaker. On both environments the link method finds exactly one of ten annotated no-normalized-word-overlap leaves where none of the other methods do. Text matches are candidate anchors only, not verified entity identity or semantic relationships.
CI run 52349012789 job 161911493974 passed all frozen development/controls. ZIP artifact 18073570636 SHA256 075269bf6b7e98bc3fc5b1454827aa787d42f6f74fc8fecb6d95dfca8f9b97cc CRC verified. Source metadata and all labels/ranking permutations independently aligned; exact traceback spans audited for 146 local /148 CI traces. Local new method adds 12 annotated leaves, loses 4, all 12 gained leaves are linked, 11 linked from an annotated seed; CI adds 13 loses 4, all 13 linked, 12 from an annotated seed. Only 27/146 local and 31/148 CI trace pairs have both endpoints annotated, so most candidate links must not be automatically treated as evidence. Cross-CPU top8 sets agree 155/200 for link and 157/200 direct RRF; link complete status agrees all 200, direct RRF changes two. Do not equate aggregate reproducibility with rank identity.
Posthoc exploratory gate: suppress expansion when the original question contains >=2 unambiguous title aliases; of prior 200 test cases, 102 contain >=2 (16 bridge, 86 comparison); no gains in this group, both losses there. Gate yields 165/200 and retains nine gains, but is not validated by this same sample. Separate frozen second test in gate branch. No app deployment, no truth/manipulation verdict.
