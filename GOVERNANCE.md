# RIE — governance proposal

**Status:** proposed for review; does not change repository settings, existing licenses, rights ownership, or contractual terms.

## Mission and scientific independence

Make model behavior, evidence use, asymmetries and uncertainty independently investigable. Publish methods, appropriate test artifacts, reproducibility details, limitations, and corrections. Findings must not be hidden, altered or prioritized because they favor a model provider, a funder, a political actor, or the project itself. Distinguish evidence and hypotheses from established results.

## Scope of collaboration

- The public repository is a research and reproducibility layer. The canonical repository is maintained by its owner, `@blaugelbolic-create`; Oliver Tuma originated the RIE research initiative.
- External researchers contribute by forks, issues, and pull requests. A proposed change is not an accepted scientific claim. Contributors retain attribution; substantive contributions deserve explicit credit. Review may reject work for documented scientific, legal, privacy or security reasons.
- The owner retains final approval of the canonical branch and releases. Community members may reproduce, criticize, independently publish, or fork available material under applicable licenses without permission.
- Use separately documented reviews for method validity, scope, reproducibility, and security. Changes to reference criteria must be versioned and experimentally assessed. Conflicts of interest should be recorded.

## License boundaries and separate services

The root license is MIT. The `rie/` package is expressly AGPL-3.0-or-later; its license file, notices and upstream license terms must remain intact. Do not relabel or retrospectively restrict already published code. Commercial use is permitted by open-source licenses subject to their terms; AGPL section 13 also imposes source-offer requirements on modified covered software supporting remote network interaction. See [RIE license](rie/LICENSE) and [MIT license](LICENSE).

The open scientific layer must remain independently reproducible. Separately developed hosting, managed infrastructure, account administration, organization workflows, consulting and support may be offered as services. Any separately licensed product component requires a documented rights/provenance and dependency review first; merely separating repositories or APIs does not resolve derivative-work obligations. No implied assignment of contributor rights or right to sublicense proprietary copies. User observation data and unpublished product work do not become public merely because they relate to RIE.

## Proposed merge and release controls

- Proposed rules for `main` and release branches: pull-request review, required applicable validation checks, prevent force-push/deletion, owner or delegated maintainer approval, no automatic merge. The owner should review the rule settings before enforcement so independent research branches can continue.
- `.github/CODEOWNERS` is a proposed owner-review routing file, not itself an enforced branch rule.
- Keep shared code/docs/test data distinct from confidential inputs. Never publish personal conversations or API keys. Disable secret access in untrusted fork PR jobs, and do not execute external code with write credentials.
- No changes to license, ownership, private deployment or publication audience are authorized merely by accepting a research contribution.
- Independent, documented reproduction and negative results are welcome regardless of conclusions.

References: [GitHub branch protection](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches), [CODEOWNERS](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners), [DCO 1.1](https://developercertificate.org/).
