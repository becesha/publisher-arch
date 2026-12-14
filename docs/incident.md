# Incident: something private reached a public repository

Threat T21 in [harness.md](harness.md). Based on GitHub's guide [doc: https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository, 2026-12-13]. Max acts; Claude prepares commands and records. Anything already public must be treated as copied: clones, forks and caches are outside GitHub's control.

1. **Secret?** Rotate it first (revoke the key or token at its issuer), before any cleanup. A rotated secret in history is harmless; a live one is not. (browser)
2. **Stop the spread:** make the repository private: Settings > Change visibility. (browser)
3. **Find the scope** (Claude): which file, since which public commit, in which tags; whether forks exist (repository page, Forks). Name the file and line, never quote the leaked text.
4. **Fix the source** of the leak: the source repository (a request for the hub), the overlay, or `project/private-words.txt` with the missing word, so the scan would have caught it. Rescan the current copy.
5. **Rebuild the public history.** Public histories here are short (one commit per version), so the clean way is to rebuild them. Claude cannot write `repos/` (T16): it checks each published version from `project/log/releases.md` with a dry run and scan in `stage/`, then writes the host commands in `project/log/<name>/incident.md`. Max, on the host (host):
   1. `mv repos/<name> repos/<name>.leaked` (keeps the remote and deploy key settings to copy);
   2. for each version in order: `python3 engine/export.py <name> <source commit> --commit "<message>" --tag <tag>`;
   3. `git -C repos/<name> remote add origin <ssh url>` and `config core.sshCommand` as in the old copy (`git -C repos/<name>.leaked config --get core.sshCommand`);
   4. `git -C repos/<name> push --force origin main` and `git -C repos/<name> push --force --tags origin`; delete public tags that no longer exist (`git push origin :refs/tags/<tag>`).
   For a long history, the alternative is `git filter-repo` as in GitHub's guide.
6. **GitHub's side:** if the data still shows in cached views or pull request refs, contact GitHub Support as the guide describes; for forks, ask their owners. (browser)
7. **Record:** a line in `project/log/releases.md` ("incident: rebuilt, reason"), the lesson in `project/targets/<name>/notes.md`, and the missed check in `project/log/feedback.md`, which Max carries to the hub, so the next harness version closes it.
8. **Make it public again** only after a clean clone check.
