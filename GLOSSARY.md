# Glossary · Глоссарий

Terms of the publisher, for translating its files or a public README into Russian: take the Russian term from here; on first use the English term follows in brackets. Terms marked "keep" stay in English in Russian text.

| English | Русский | Meaning · Смысл |
|---|---|---|
| source | исходник | the personal repository being published, read at a tag · личный репозиторий, который публикуется, читается по тегу |
| target | цель | one published repository with its settings in `project/targets/<name>/` · один публикуемый репозиторий и его настройки |
| kit | набор | the private `project/` folder: targets, word list, overlays, licences, log · приватная папка `project/` |
| export | экспорт | the copy built from a source: `stage/` (dry run) or `repos/` (committed) · копия, собранная из исходника |
| dry run | пробный прогон | an export into `stage/`, with no git · экспорт в `stage/`, без git |
| stage | stage (keep) | `stage/<name>/`, the dry-run copy Claude builds and scans, no git · папка пробной копии, без git |
| preflight | предпроверка | `engine/preflight.py`, the owner's first host step: git configs, kit hooks, harness and kit committed · первый шаг владельца на хосте |
| overlay | overlay (keep) | public-only files copied over the export, such as public READMEs · файлы только для публичной копии |
| whitelist | белый список | the manifest: only listed files go out · манифест: наружу идут только перечисленные файлы |
| private word | приватное слово | a word that must never be public; reported by file and line only · слово, которое нельзя публиковать |
| handoff | передача | the file with the owner's manual steps and commands · файл с ручными шагами и командами для владельца |
| clone check | проверка клоном | an anonymous clone compared file by file with the scanned copy · анонимный клон, сверенный с проверенной копией |
| fresh review | свежий взгляд | a new session that reads the copy as a stranger · новая сессия читает копию как посторонний |
| deploy key | deploy key (keep) | an SSH key with access to one repository only · SSH-ключ с доступом к одному репозиторию |
| noreply identity | noreply-адрес | the GitHub address that hides the personal email · адрес GitHub, скрывающий личную почту |
| placeholder | заглушка | `<HUB>`, `<WORK>`, `<PUB>` in tracked files; values in `CLAUDE.local.md` · заглушки путей в файлах git |
| harness | обвязка | rules, skills, settings, scripts and records around an agent · правила, навыки, настройки, скрипты и записи вокруг агента |
| sandbox | песочница | OS-level limits on shell commands: where they write, what they read, which network · ограничения команд оболочки на уровне ОС |
| threat model | модель угроз | the threats, each with the mechanism that closes it · угрозы, у каждой механизм |
| upstream | upstream (keep) | the library repository as a remote of the working copy · репозиторий библиотеки как remote рабочей копии |
