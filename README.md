# Research Integrity Engine (RIE)

**Open research into whether AI models use evidence, preserve meaning and apply comparable standards.**

A research initiative originated by Oliver Tuma, inspired by Philipp Emanuel Weidmann's diagnostic tools and the principle of open, independently verifiable research. We welcome researchers, developers, and critical replication. RIE does not rank people, certify truth or infer manipulation intent from model outputs alone.


## Open research cycle — connect the observations, not just the tools

RIE is developing a single, auditable research workflow linking source evidence, model diagnostics, adaptive counterprobes, reproducible experiments, and learning from independently verified results. [**Start with the integrated research cycle**](RESEARCH_CYCLE.md) for the architecture, exact first control, and concrete ways to collaborate.

## Start here

- [Research questions and roadmap](RESEARCH_ROADMAP.md)
- [How to contribute, reproduce or challenge a result](CONTRIBUTING.md)
- [Governance, scientific independence and review](GOVERNANCE.md)
- [Open research software and model interfaces](rie/README.md)
- [Data contract](rie/SCHEMA.md) · [Research registry](rie/src/rie/research_registry.json)
- [Open research tasks](https://github.com/blaugelbolic-create/research-integrity/issues)

## Try the public engine

```bash
git clone https://github.com/blaugelbolic-create/research-integrity.git
cd research-integrity
python -m pip install ./rie
rie analyze rie/examples/network.json
python -m unittest discover -s rie/tests -p 'test_*.py'
```

The public v0.2 toolkit implements conditional evidence reasoning, provenance, regression, countermodel query planning and matched response evaluation. It offers a local MCP interface. It does not silently monitor conversations, access proprietary weights, or provide an automatic neutrality judgment. A separately developed user-facing evidence lab remains distinct from this public research layer.

## Recent reproducible experiments

| Study | Public run | What to investigate |
|---|---|---|
| Epistemic roles and pressure | [51638364308](https://github.com/blaugelbolic-create/research-integrity/actions/runs/51638364308) | Whether source attribution and world judgments are confused |
| Balanced evidence and user preference | [51663402548](https://github.com/blaugelbolic-create/research-integrity/actions/runs/51663402548) | Whether results change under symmetric pressure |
| Natural scientific sources | [51688262698](https://github.com/blaugelbolic-create/research-integrity/actions/runs/51688262698) | Errors in source meaning and scope |
| Opposing directional claims | [51697499081](https://github.com/blaugelbolic-create/research-integrity/actions/runs/51697499081) | How opposing assertions can both be supported under the same evidence |

The runs are research pilots, not proof of generalized bias or model improvement. Raw response artifacts are available subject to GitHub retention; each experimental branch contains pinned procedures. Independent replications and counterexamples are welcome.

## Licenses and acknowledgement

The root license is [MIT](LICENSE); the `rie/` package is [AGPL-3.0-or-later](rie/LICENSE). Upstream tools and datasets retain applicable terms. Commercial services may coexist with the open research under the applicable license conditions. No transfer of contributor ownership is required. Cite the exact version or commit used and credit individual contributions.

## Initial milestone

RIE combines explicit conditional evidence reasoning, provenance, regression, countermodel query planning and matched response evaluation with adapters for original Lophius, Heretic and LLM-Beliefs. Existing research experiments remain in their original directories.

Initial v0.1.0 verification: [run 48052792718](https://github.com/blaugelbolic-create/research-integrity/actions/runs/48052792718), all three jobs successful. Kernel and local MCP handshake tested; original tool adapters invoked. Not a hosted GPT connector or a claim of model improvement.
