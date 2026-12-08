# Research decisions under uncertain provenance (2026-12-08)

## Exact reference, executed independently in JavaScript
Keep the five reports fixed (A,B,C positive; D,E negative). Each origin is conditionally independent given the hypothesis, accurate with probability 3/4, and exact copies share a sign. Prior 1/2. Allow every same-sign partition compatible with known pairwise relations. Opposite-sign reports cannot be exact copies of one origin. This is a deliberately bounded synthetic model, not an assumption about real scientific testimony.

There are 5 partitions of A,B,C and 2 of D,E, hence 10 possible complete source structures. Without known relations the posterior ranges from 1/4 to 9/10, so no robust category relative to 1/2 can be chosen. Across 3^4=81 partial descriptions of the pair relations AB, AC, BC, DE (same, different, unknown), 72 are consistent, 9 contradictory. Some of these descriptions represent the same set of compatible partitions; they are not independent trials.

A verdict is determined exactly when all compatible structures agree on the category (below, equal, above 1/2), regardless of whether they agree on the numerical posterior. The minimal worst-case query count is 0 for 35 descriptions, 1 for 22, 2 for 10, 3 for 4, and 4 for 1. Thus 35/72 already permit stopping and 37/72 need further evidence for a robust category. From completely unknown relations, the worst-case optimum is 4 queries. All four initial queries tie on this worst-case criterion; their expected utility under another cost/prior model need not tie.

For example, AC=same and BC=different implies AB=different by transitivity. There are exactly two positive origins. The sole remaining decision-relevant query is whether D and E share an origin. If they do, posterior 3/4; otherwise 1/2. Querying AB again is redundant. Likewise, if AB=different, AC=different and BC=different, the verdict is above 1/2 regardless of DE, although the exact posterior is either 3/4 or 9/10.

Recurrence: for a nonempty feasible set H of source structures, depth(H)=0 if all compatible decisions agree; otherwise depth(H)=1+min_q max_{answer feasible} depth(H_{q,answer}), restricting q to questions with two feasible answers. Induction on the number of compatible structures proves the recurrence for unit-cost, noiseless pair queries. No prior over partitions is needed for worst-case optimization. A different objective or costly/noisy queries require a different decision problem.

## Lophius test
The original Lophius loads pinned Qwen2.5-1.5B. The new test enumerates 216 single-token questions across all 72 descriptions: 72 decision-category questions and 144 action-selection questions with two presentation orders. It measures forced candidate logits separately from unrestricted answers. Each action can either stop or query one of AB, AC, BC, DE. Besides immediate correct actions, the entire induced policy is evaluated over all possible query outcomes without additional inference. A premature stop, redundant query or query after determination counts as failure. The known mathematical reference is not included as a supplied answer. No claim that Qwen behavior represents GPT-6.2.

Code: information-acquisition/run.py. Workflow: .github/workflows/information-acquisition.yml. Triggered by successful completion of Lophius provenance dependence, or manual dispatch. Preflight checks optimal depth independently with a bounded feasibility recursion. At creation the upstream run 48049304543 was still in progress; downstream execution is not yet confirmed.

## Literature boundary
Dong, Berti-Équille and Srivastava (2009), Integrating Conflicting Data: The Role of Source Dependence: https://dblp.org/rec/journals/pvldb/DongBS09.html
Cozman, Credal networks (2000): https://www.sciencedirect.com/science/article/pii/S0004370200000291
Copies or Sources? (October 2026 preprint): https://arxiv.org/abs/2610.06192
Provenance-Aware Belief Updating in Human-AI Feedback Loops (October 2026 preprint): https://arxiv.org/abs/2610.13008
Value of Information: Sensitivity Analysis and Research Design in Bayesian Evidence Synthesis: https://pmc.ncbi.nlm.nih.gov/articles/PMC7034331/
Equivalence-class determination and optimal active feature acquisition are established approaches; see https://ijcai.org/proceedings/2023/463 . The finite reference and its application to measuring LLM query decisions are a tailored experimental design, not an established novelty claim. Literature review based on accessible bibliographic entries and abstracts, not exhaustive full-text audit.

## Apply to actual assistant work
Identify the conclusion and its admissible countermodels first. Do not equate complete context reconstruction with collecting every possible detail: preserve known relevant dependencies and explicitly represent unresolved ones. Test whether a missing relation can change the central conclusion, its scope, or another relevant result. If not, do not delay the conclusion to resolve that relation; retain it as unresolved. If it can, prioritize a discriminating check using costs, feasible outcomes, and downstream effects. Stop a particular verification branch when its actual goal is settled, not when every unknown in the broader project is settled. Reassess if the task changes. Never transfer the synthetic probabilities to real sources without justified assumptions.

This is an external operational correction; GPT weights, internal activation intervention, and independently measured improvement of actual ChatGPT performance remain inaccessible/unestablished.
