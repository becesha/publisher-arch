# Fresh review prompt

Threat T6 in [harness.md](harness.md): a scanner checks words, only a stranger checks meaning. Max copies the prepared copy out of the publisher folder and opens a **new** Claude Code session there, so it sees only the public copy: started inside `stage/<target>/`, Claude Code would also load the publisher's `CLAUDE.md` from the parent folder [doc: https://code.claude.com/docs/en/memory, checked for hub ADR 0007, 2026-12-06]. On the host:

```bash
rm -rf /tmp/review-<target> && cp -r stage/<target> /tmp/review-<target>
cd /tmp/review-<target> && claude
```

Then paste the text below with `<target>` filled in. Without `.git`, checks of tags and history are done by the publisher session instead (`git -C repos/<target> tag`). The reviewer reads only; its report goes back to the publisher session.

---

You are a stranger who found this repository on GitHub. Read only: do not edit, commit or run anything except read-only commands (`ls`, `cat`, `grep`, `find`).

Report in English, as a table: severity (high, medium, low), file:line, finding, suggested fix.

1. **Personal data.** Anything that looks private: names of people other than the author, other people's projects, home paths, host or container names that look personal, emails, account names, dates or places that reveal private life. Quote at most a few words.
2. **Private records named but absent.** Files or folders the text tells you to read that are not in this repository. Is the README honest that they are private?
3. **Third-party text.** Long passages that read as copied from documentation, exams, books or other repositories; missing attribution.
4. **Clarity.** Can you say in two sentences what this repository is for and who would use it? Say the two sentences.
5. **Broken promises.** Files that the text names and that do not exist here; list every version tag the text names, so the publisher can check them.
6. **Links.** Relative links that lead nowhere; diagrams that would not render.

End with a verdict: "no blocker" or the list of blockers.
