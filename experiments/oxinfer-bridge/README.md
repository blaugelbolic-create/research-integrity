# RIE × Oxinfer interoperability (experimental)
Related: RIE issue #6. RIE AGPL component communicates through a local HTTP interface;
Oxinfer MIT remains a separate program. No upstream code is copied, no claim of
affiliation, no changes to upstream or to model weights. See upstream
[v0.0.50 server contract](https://github.com/KarpelesLab/oxinfer/blob/v0.0.50/docs/server.md)
and [release hashes](https://github.com/KarpelesLab/oxinfer/releases/expanded_assets/v0.0.50).

The new RIE command captures explicit, finite, predeclared paired test prompts
through either local backend and stores raw JSON/SSE frames, exact prompt and response
receipt hashes, visible text, returned alias, finish status, usage and reported token
probabilities. Streamed text events are provisional; only fully ended responses can
be evaluated. The existing RIE exact-label paired review is called on complete
pairs; free prose, missing, truncations and errors remain separately reviewable.
The plan stores caller-declared provenance; alias matching is not weight verification.
No background scraping, external requests by the adapter, silent capture or paid calls.
The adapter accepts numeric loopback only, no redirect or proxies. The operator must
start a trusted preloaded local server; loopback alone cannot authenticate its behavior.
No authentication credentials required or accepted by this experimental bridge.

Run from repository root:
```
PYTHONPATH=rie/src python -m unittest discover -s rie/tests -p 'test_local_model.py'
PYTHONPATH=rie/src python -m rie.cli capture-local plan.json --events > receipt.json
```
See the workflow-produced plans for the schema. Public CI uses only constructed data,
pinned release artifacts and a pinned unmodified Qwen3 4B GGUF. This is a small
transport/conformance check, not an efficacy benchmark. Each engine runs four passes,
two prompts per pass: plain twice, streaming twice. Raw events include stderr.
The template identifier is explicitly unverified: both engines use their native
renderer. Do not equate probabilities across engines until input tokenization,
same-prefix output positions, quantization arithmetic and sampler semantics match.
Cache condition is not experimentally isolated in this smoke test. Use subsequent
single-variable cold/warm controls before asserting bias. Confidence is not truth.
Future connection to RIE's private live interface requires an explicit opt-in bridge
and independent testing of markers; no model-mediated scoring is deployed here.
