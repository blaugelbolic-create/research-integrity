# Contribute to RIE

RIE is a research toolkit for investigating how language models use evidence, preserve context, and apply comparable standards. Contributions that challenge our own findings are particularly welcome. The research initiative was originated by Oliver Tuma; scientific and software contributions should retain their own attribution.

## Start with a question

1. Read [the research work contract](AGENTS.md), [RIE documentation](rie/README.md), and [governance proposal](GOVERNANCE.md).
2. Describe a falsifiable observation, its scope, plausible alternative explanations, and how the measurement could fail. Use an issue for an initial discussion, not as evidence of a result.
3. Fork the repository and work on a focused branch. Submit a pull request with precise model/dataset/commit versions, original outputs where legally shareable, test code, denominators, controls and reproducible commands.
4. Include a regression for the existing behavior and distinguish a failed test, an unresolved case, and a negative result. Do not equate agreement with correctness, stability with neutrality, or an observed output pattern with intent.
5. The maintainers review evidence and changes before integration. No automatic merge or delegated write access is implied by participation.

## Rights and provenance

The root [LICENSE](LICENSE) is MIT; the [RIE subproject license](rie/LICENSE) and [package metadata](rie/pyproject.toml) specify AGPL-3.0-or-later. Existing upstream or dataset-specific terms and attribution must be respected. Those terms apply to the relevant material, not automatically to unrelated components. A proposed contribution is submitted under the license applicable to its target path; disclose third-party material, reused code, generated material, and any restrictions before integration. Do not submit anything you lack rights to share. Do not submit private conversations, credentials, personal identifying information, unpublished third-party manuscripts, or proprietary data.

For each contribution, include a real `Signed-off-by: Name <email>` line (see [Developer Certificate of Origin 1.1](https://developercertificate.org/)) when you can make its certification. A sign-off documents the right to contribute; it is not a copyright assignment or an exclusive commercial grant. Substantial contributors should be credited for their work and scientific authorship discussed on its merits, not by default or as a condition of cooperation. No rights transfer beyond the applicable public license is assumed.

## Run the open checks

```bash
python -m pip install ./rie
python -m unittest discover -s rie/tests -p 'test_*.py'
```

Heavy experiments should be planned and bounded separately. Use public or synthetic inputs, no repository secrets, and read-only workflow permissions. A green run verifies the tested conditions only.

See [the research roadmap](RESEARCH_ROADMAP.md) for open, independently testable directions.
