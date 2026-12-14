# Sources

General rule: a newer statement by the owner beats an older one; a measurement beats a record; approaches are taken from old files, facts about versions and products are rechecked.

| Source | Where | Date | What is valuable | Trust | Used in |
|---|---|---|---|---|---|
| Owner's brief and approval | hub project chat | 2026-12-13 | role split, layout, first task (publish itself) | highest | brief, plan |
| First publishing case: plan, notes, two fresh reviews, export and scan scripts | the hub's private records | 2026-12-12/13 | working engine, lessons, review findings | high, measured | context, engine (stage 4) |
| Hub ADR 0009, publishing by one-way export | hub `docs/decisions/` | 2026-12-13 | one way, whitelist, fresh history, deploy keys | high | brief, harness |
| Hub ADR 0001, 0007, 0008 | hub `docs/decisions/` | 2026-12-04 to 13 | submodule library, two repositories, English only | high | layout |
| Removing sensitive data from a repository | https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository | 2026-12-13 | incident steps: rotate, rewrite, clean clones | official | incident runbook |
| About push protection | https://docs.github.com/en/code-security/concepts/secret-security/about-push-protection | 2026-12-13 | on by default for new public repos | official | threat model |
| Private vulnerability reporting | https://docs.github.com/en/code-security/how-tos/report-and-fix-vulnerabilities/configure-vulnerability-reporting/configuring-private-vulnerability-reporting-for-a-repository | 2026-12-13 | per-repo setting, independent of SECURITY.md | official | new-target flow |
| git-submodule | https://git-scm.com/docs/git-submodule | 2026-12-12 | relative URLs break for strangers | official | export |
| gitleaks | https://github.com/gitleaks/gitleaks | 2026-12-13 | `detect` deprecated since 8.19; use `gitleaks dir` | official | scan |
| git-filter-repo manual | https://man.archlinux.org/man/git-filter-repo.1.en | 2026-12-13 | history rewriting for incidents only | official | incident runbook |
| Copybara | https://github.com/google/copybara (docs read through mirrors) | 2026-12-13 | declarative per-target config; one commit per release (SQUASH) | community, secondary | target config |
| pubgate | https://pypi.org/project/pubgate/ | 2026-12-13 | stage, publish, absorb; in-file internal markers | community, repo not read | flows; postponed markers |
| Adeira Shipit | https://github.com/adeira/shipit | 2026-12-13 | line markers to drop lines from exports | community | postponed |
| Josh | https://josh-project.github.io/josh/reference/filters.html | 2026-12-13 | filtered history views; rejected (keeps history) | official | rejected |
| Presidio, REUSE, exiftool | microsoft.github.io/presidio, reuse.software/spec, exiftool docs | 2026-12-13 | PII detection, licence headers, image metadata | official/community | postponed, each with a sign |
