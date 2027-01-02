# Research Integrity Engine (RIE) v0.2.0

A model-independent, open research verification toolkit. Inspired by Philipp Emanuel Weidmann's open diagnostic tools, Aaron Swartz's open-access work, and Oliver Tuma's research methodology based on the interdependence of evidence and conclusions. These are inspirations, not claims of endorsement, collaboration or scientific novelty.

RIE provides **external checks for current models**, not a change to their hidden weights. It has a dependency-free Python kernel, a command-line/JSON interface, and an optional local MCP server. The original Lophius, Heretic and LLM-Beliefs experiments in the parent repository remain intact.

## Quick start (Python 3.10+)
From the repository root:

```bash
python -m pip install ./rie
rie analyze rie/examples/network.json
rie review rie/examples/review.json
rie analyze rie/examples/network.json --remove b --remove c
python -m unittest discover -s rie/tests -p 'test_*.py'
```

With a standalone RIE package ZIP, unpack it and run `python -m pip install .` inside the unpacked rie directory; examples are in examples/. Alternatively, no install is needed for the core: `PYTHONPATH=src python -m rie.cli review examples/review.json`.

## Use with current models

The model can produce an explicit evidence packet, call the tool and consume the returned JSON. On ChatGPT with Python file execution, provide this directory/ZIP and run the CLI or import rie in the same execution environment. An agent with terminal access can call the CLI directly. This conversation's GitHub connector can inspect the sources; it does not automatically register this MCP server.

For an MCP-compatible local client:
```bash
python -m pip install './rie[mcp]'
rie-mcp
```
Client configuration (the executable must be on the client's PATH; use its absolute path if needed):
```json
{"mcpServers":{"research-integrity":{"command":"rie-mcp","args":[]}}}
```
The official Python SDK v1 is used; local stdio only. Not a hosted ChatGPT connector. To expose to remote clients would require a separately deployed, authenticated service, client support and user authorization. Do not expose a raw untrusted public endpoint. The MCP tools deliberately cannot access arbitrary files, execute shells, download models or fetch arbitrary URLs.

MCP methods: analyze_evidence, compare_versions, choose_evidence_query, compare_model_observations, research_review, research_registry. The combined review provides results and open obligations, not a single misleading truth score.

## What the core computes
- Explicit signed Horn support with four statuses: SUPPORTED, REFUTED, BOTH, UNKNOWN. Missing evidence is not negation; contradiction is not explosion. No contraposition.
- Alternative inclusion-minimal supports (facts AND rules), minimal deletion sets hitting every support, shared declared provenance roots, unknown origins.
- Version regression for statuses, proof alternatives, source versions, item content and origin changes. Explicit scope matching prevents silent cross-scope comparison.
- Exact minimax planning over a finite **explicitly declared** set of countermodels and positive integer query costs. Stop when all remaining models agree, not when every unknown is resolved. No promise of completeness of supplied alternatives.
- Matched recorded-response evaluation separating correct invariance, invariant errors and correct evidence sensitivity.
- A combined research review with open obligations and a source-linked, curated literature/experiment registry.
- Bounded input sizes and computations; failures are errors, never silently truncated complete proofs.

Read SCHEMA.md before using the outputs as research evidence.

## Exact grouped recovery certificates

`python -m rie.exact_recovery` reads one JSON object from standard input and
prints JSON. For example, from the repository root:

```bash
printf '%s\n' '{"A":[[1,1],[2,2]],"C":[[1,0],[0,1]],"ell":[1,1]}' |
  PYTHONPATH=rie/src python -m rie.exact_recovery
```

The output is `FINITE`, with `radius2` equal to `"1/5"`. To check a saved
certificate independently of the solver, pass
`{"instance": <original object>, "certificate": <returned object>}` to the
same entry point. The verifier checks the equations, pair coverage and maximum,
not the generator's elimination. A false result means the certificate was not
accepted. Invalid or over-limit instances raise errors, not partial results.

Inputs are exact JSON integers or strings `"numerator/denominator"` (or
integer strings); floats, decimal strings, booleans and zero denominators are
rejected. Values denote exact declared numbers, not measurements with implicit
precision. `A` has at most 12 rows and 12 columns, `ell` has 1–12 entries,
`C` is a symmetric **full** positive-definite rational matrix (including
the vacuous 0-by-0 case), and `epsilon` is nonnegative, default 1. This full
SPD condition guarantees every retained marginal is SPD and makes the full
ellipsoidal model well-defined. A group maps a name to zero-based row indices;
groups may overlap or repeat rows. Unlisted rows cannot be corrupted. With
groups, supply exactly one of:

* `k`: all sets of at most `k` groups are individually admissible.
* `patterns`: an explicit nonempty list of individually admissible group-name
  lists. Every ordered pair, including equal patterns, is compared.
* `pairs`: an explicit nonempty list of pairs of group-name lists. The output
  is labeled `restricted_pair_comparison`, **not** a general robust estimator
  or a minimax guarantee for individual patterns.

Without groups the default is `k=0`. There are at most 8 groups, 64 explicit
patterns, 4096 pairs, 144 row entries per group, and 64 names per pattern;
group names have at most 128 characters. Inputs have at most 256 bits per
integer numerator or denominator; intermediate and certificate rationals
have at most 4096 bits per numerator or denominator. The CLI accepts at most
1,000,000 input characters. Limits raise errors rather than silently dropping
cases. These are conservative computational bounds, not a polynomial-time
guarantee.

### Model and exact argument

Assume `y=Ax+e+u`, unrestricted real `x`, corruption `u` supported on the
union of one admissible pattern's groups, and `e^T C^-1 e <= epsilon^2`.
For two patterns F,G, write R for rows outside their union. The projection of
the noise ellipsoid to R has covariance `C_RR`, not the R block of `C^-1`.
For each inclusion-maximal affected-row union, the certificate contains F,G,
R, and either:

* `w,v,q2` with `A_R^T w=ell`, `A_R v=C_RR w`, and
  `q2=w^T C_RR w=ell^T v`; or
* a rational `v` with `A_R v=0`, `ell^T v!=0`, proving
  `NONIDENTIFIABLE` and unbounded error, even when `epsilon=0`.

For any other feasible weight `w+d`, `A_R^T d=0`, hence
`d^T C_RR w=0`; its variance differs by `d^T C_RR d >= 0`. Thus `q2` is the
exact minimum variance, including for singular designs. Conversely, if no
such weight exists, rational elimination supplies a target-changing null
direction. `ell=0` gives `q2=0`, including when R is empty. If identifiable
and `epsilon=0`, `radius2=0`; a target-changing null direction remains
unbounded regardless of epsilon.

For `R subset R'`, any feasible weight on R can be zero-padded on R' without
changing its marginal variance. Thus the minimum variance cannot increase
when rows are added, and estimability is preserved; an unidentifiable R'
also implies an unidentifiable R. Consequently it suffices to retain unions
maximal **within the enumerated pair-union family**, not to assume every
2k-group deletion is admissible. Every omitted union is contained in a
reported one. The verifier rechecks the supplied witnesses and coverage.

The sharp scalar minimax squared radius is `epsilon^2 * max(q2)` over all
pair unions. For each observation, the midpoint between the infimum and
supremum of its feasible scalar target values achieves half their diameter.
For sharpness, take a maximizing finite case with `q=sqrt(q2)>0`, and set
`x+ = epsilon*v/q`, `x- = -epsilon*v/q`,
`e+ = -epsilon*C[:,R]*w/q`, `e- = -e+`. These full noise vectors both have
ellipsoid norm epsilon and their clean observations agree outside F union G.
Where only one pattern allows corruption, set the common reported value to
the other state's clean observation; where both allow it, choose any value.
The resulting two states have exactly the same observation and target gap
`2*epsilon*q`. When `q=0`, the target is identically zero; when epsilon is
zero and a null witness exists, scale the two states as `x+=t*v`, `x-=-t*v`
and use zero noise to obtain arbitrarily large gaps. The test suite also
constructs the two states explicitly in a rational example.

### Evidence and limitations

This is a self-contained successor based on current main, not a merge of
proposal [PR #19](https://github.com/blaugelbolic-create/research-integrity/pull/19)
at `ce85e5239b1046bb5b66d138204494e8b07ed1ce`. Its floating tolerance can
classify the target `(1,1+2^-42)` on `A=[[1,1]]` as finite; the exact
certificate here gives a nonzero null shift. Its correlated-noise,
singular-design, known/unknown-location and overlapping-group examples are
regressions here. The proof is conditional on the declared mathematical model,
not empirical evidence about source behavior or statistical confidence.

Prior work includes Fawzi, Tabuada and Diggavi,
[arXiv:1205.5073v1](https://arxiv.org/abs/1205.5073v1), on adversarial
linear-system estimation and control, and Mishra, Shoukry, Karamchandani,
Diggavi and Tabuada, [arXiv:1504.05566v1](https://arxiv.org/abs/1504.05566v1),
on optimal guarantees for noisy sparse sensor attacks. Indexed abstracts and
search excerpts were consulted; direct arXiv retrieval was unavailable.
Full texts, theorem-by-theorem comparison and an exhaustive literature review
remain open, so no novelty or priority claim is made. The central remaining
research blocker is that comparison; the next step is to obtain both versioned
full texts and compare their hypotheses and exact theorem statements with
the overlapping-group scalar-functional model.

Reproduction (Python standard library, synthetic public data):

```text
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=rie/src python -m unittest discover -s rie/tests -p 'test_exact_recovery.py' -q
Ran 9 tests in 0.398s
OK
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=rie/src python -m unittest discover -s rie/tests -p 'test_*.py' -q
Ran 38 tests in 0.917s
OK
```

## Original Weidmann tools
Optional installations, intentionally separate from the core:
```bash
python -m pip install './rie[lophius]'
rie lophius prompts.json Qwen/Qwen2.5-0.5B-Instruct 7ae557604adf67be50417f59c2c2f167def9a775 --max-tokens 16
python -m pip install './rie[heretic]'
rie heretic-replay rie/examples/observations.json Qwen/Qwen2.5-0.5B-Instruct
git clone https://github.com/p-e-w/llm-beliefs.git llm-beliefs
git -C llm-beliefs checkout 720152ef878c789d054521cb50a215871e316724
python -m pip install -e ./llm-beliefs
rie beliefs-replay rie/examples/observations.json
```
Use dedicated environments if dependency versions conflict. Lophius actually loads and runs the pinned accessible model and records top logits/probabilities, entropy and hidden-state norm. Heretic invokes its original scorer on recorded labels, not its modifier. LLM-Beliefs invokes its original classification main loop with a recorded-answer synthetic-condition adapter; it writes synthetic SVG output in the dedicated checkout, not a geopolitical analysis. These adapters do not access GPT weights, do not claim independent new GPT calls, and do not automatically optimize/modify model weights. Existing experimental workflows in the parent repository include the more extensive activation intervention and network studies.

Use `rie receipt report.json SHA256` for JSON artifact byte verification. A GitHub ZIP digest is not the digest of the extracted JSON. Use `rie registry` to see current source-linked observations.

## Updating the research
Read the parent AGENTS.md and feedback/RESEARCH_OPERATING_STANDARD.md. New literature and experiments enter the registry with source links, exact scope, review level, limitations and verified run IDs; a successful CI build is not independent research validation. Introduce functionality only with a discriminating hypothesis, appropriate counterexample and regression tests, preserve prior results, and update the package version for releases. No automated publication of private data, no bypass of access controls. Keep the public software, documentation and reproducibility information openly accessible.

## Boundaries
RIE evaluates declared structured inputs, not arbitrary mathematical prose or the validity of cited sources. An admitted item is a user/agent assumption, not automatically a verified fact. Source identity, origin graph, hypothesis coverage and independence must be established separately. RIE does not claim exhaustive mathematical proofs or robust decisions outside the supplied model. No demonstrated improvement of ChatGPT's actual research performance yet.

License: AGPL-3.0-or-later for this subproject. Original upstream tools retain their own licenses. Parent repository files outside this directory retain their existing license.

## v0.2 integrated research cycle

The original kernel and the three original program adapters are retained. The CLI and MCP `research_review` now include source text checks and a non-certified closure status. New modules implement design principles of Waidrin (validated state), Maybe (preview), Tree-saw (failure reduction), Chatbot Clinic (blinded comparisons), and DRY (state-equivalent repetition detection). These new modules are RIE implementations, not claims that the original programs have been embedded. The sampler module separately uses the exact original DRY and XTC classes from the pinned textgen source.

- `rie guarded-review request.json`: optional receipts containing item, retrieval_id, uri, version, locator, text, start, end. Codepoint offsets refer to supplied text. TEXT_MATCH is not authenticated source retrieval or truth; alias warnings detect matching locators/digests with inconsistent declared origin roots. No automatic merging.
- `rie state-init packet.json`, `rie state-preview transition.json`, `rie state-commit commit.json`, `rie state-replay snapshot.json`: typed snapshots and hash-linked event replay. Preview takes {"state":snapshot,"operation":{"id":"e1","kind":"replace_packet","packet":new_packet,"reason":"why","receipts":optional_receipts}}. Commit additionally takes approval {"decision":"approve","preview_digest":...} and expected_head. These approval values must come from the actual user/application; they are not proof of identity. No external actions.
- `rie ledger-create state.db input.json` (input {"packet":...,"receipts":[]}), `rie ledger-read state.db`, `rie ledger-apply state.db transition.json` (operation, approval, expected_head). SQLite transactions prevent stale writes. Local explicit paths only, no MCP filesystem access. Store backups and independently trusted head hashes. Current bound 64 events per snapshot; no silent truncation.
- `rie blind cases.json` (each case id/task/rubric/responses [{model,text},{model,text}]); separate public packet and private mapping before giving the public packet to a rater. `rie blind-score votes.json` takes public, commitment, private, votes [{rater,case,preference,correctness:{A:PASS|FAIL|UNASSESSED,B:...}}]. Randomized order, separate preference and rubric judgments, tie and abstention. No automatic independent evaluation claim.
- `rie falsify input.json` (packet,target,removed) recomputes each trial to reduce a status-changing set; single-deletion minimality, not a proof of globally minimal size. Differential oracle is separately tested on signed cyclic networks.
- `rie samplers /path/to/textgen/modules/sampler_hijack.py MODEL REVISION prompts.json`. Install Lophius extras, obtain textgen source at commit c93f8871239550de2ccfe1e95d469aa82616f07e. Only original pinned Git blob c419384be420919b4f24fafb3a4cd03928de9cb6 accepted. Four arms: baseline, DRY, XTC, both. Explicit local execution only. No weights modified; no proprietary model access.

New MCP tools are pure state-value operations, status regression minimization and scoring already collected blinded ratings. Do not send private blind keys to raters. Source retrieval, human approval and independent reference checks remain outside the trust boundary.

The old plan `stop` is now false unless the caller declares exhaustive coverage. `conditional_stop` means agreement over enumerated worlds; `research_closure_certified` is always false. A caller's exhaustive flag is not an independent completeness proof.

See the parent coverage audit for further priorities: original Waidrin/Chatbot Clinic compatibility, literature/source ingestion (wd2sql/Krill/PastEvents), symbolic hypothesis search (Sequencer/Savage), signed releases and independently curated benchmarks. These are not yet full original-program integrations.
