# Research Integrity Engine (RIE) v0.1.0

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
