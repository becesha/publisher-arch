<!-- translation-of: README.md sha256: 00b67155e83d -->
# publisher

[English](README.md) · [Українська](README.uk.md) · **русский**

Обвязка (harness) для Claude Code, которая превращает готовый личный репозиторий в чистую публичную копию: белый список файлов, свежая история, проверки, ревью глазами постороннего и файл передачи (handoff) с шагами, которые владелец делает руками. Claude готовит; владелец создает репозиторий на GitHub, коммитит, пушит и делает его публичным.

Входит в библиотеку [ArchMaxima](https://github.com/becesha/ArchMaxima); работает сама по себе.

## Как это работает

```mermaid
flowchart LR
  src["personal repo<br/>(read at a tag)"] -->|git objects| export[engine/export.py]
  kit["project/<br/>private kit: targets, words, overlays, log"] --> export
  export --> copy["stage/&lt;name&gt;/<br/>dry-run copy"]
  copy --> scan[engine/scan.py]
  scan -->|pass| review["fresh review<br/>docs/review-prompt.md"]
  review --> handoff[engine/handoff.py]
  handoff --> owner(("owner, by hand:<br/>create repo, commit, push, public"))
  owner --> gh[(GitHub)]
  gh --> clone[engine/check_clone.py]
  agent["Claude: CLAUDE.md<br/>skills prepare, new-target"] -.runs.-> export
  settings[".claude/settings.json<br/>+ sandbox"] -. "no push, no commit,<br/>no edits in sources" .-> agent
```

## Что внутри

| Путь | Что |
|---|---|
| `CLAUDE.md`, `.claude/` | обвязка: правила, скиллы `prepare` и `new-target`, разрешения |
| `engine/` | скрипты: экспорт, проверка, handoff, preflight, проверка клона, канареечный тест ([README](engine/README.md)) |
| `docs/harness.md` | модель угроз: каждая угроза и механизм, который ее закрывает |
| `docs/flows.md`, `docs/incident.md`, `docs/review-prompt.md` | потоки работы, план действий при утечке, ревью постороннего |
| `docs/acceptance.md` | критерии приемки и бумажный тест |
| `docs/project/` | бриф, контекст, источники, открытые вопросы |
| `project-seed/` | пустой приватный набор (kit): примеры настроек, лицензии, журнал релизов, хук pre-push, который отказывает |

## Три места, три git

```
<PUB>/                 this harness (Claude Code starts here)
├── project/           private kit, its own git, no remote, push refused   (git-ignored here)
├── stage/<name>/      dry-run copy that Claude builds and scans   (git-ignored here)
├── repos/<name>/      one public copy per target, its own git and GitHub remote; read-only for Claude   (git-ignored here)
└── checks/            throwaway clones for the clone check   (git-ignored here)
```

Обвязка не хранит ничего личного, поэтому может опубликовать сама себя. Все личное (какие репозитории, приватный список слов, публичные README, имя автора) живет в `project/`.

## Как пользоваться

```bash
git clone https://github.com/becesha/publisher-arch.git <PUB>
cd <PUB>
git config core.hooksPath .githooks          # secrets scan before every harness commit (needs gitleaks)
claude                                       # first session: Claude gives the commands that copy project-seed/ into project/
```

Три локальные вещи вы добавляете сами, ни одна не лежит в git: remote `upstream` на вашу собственную приватную копию этой обвязки (`git remote add upstream <path>`; проверки на хосте сравнивают с ней `engine/`, поэтому код, измененный в сессии, не запустится), `CLAUDE.local.md` с настоящими путями за `<PUB>`, `<WORK>` и `<HUB>`, и `.claude/settings.local.json` из `.claude/settings.local.example.json`.

Потом заполните `project/publisher.toml` (ваш noreply-адрес GitHub), `project/private-words.txt` и по одной папке на цель из `project/targets/_example/`. Попросите "подготовь к публикации <name> <tag>" (обвязка говорит с владельцем по-русски; поменяйте язык в `CLAUDE.md` под себя).

## Чего здесь нет

Мои рабочие записи (kit, журнал релизов, заметки) приватны по замыслу: вы видите механизм, а не мои данные. То же с записями хаба, в котором собрана эта обвязка: документы ссылаются на ADR хаба и находки ревью (B1, M3, ...) по номерам, а сами файлы приватны. Номера версий до v1.0.2 в документах внутренние; публичная история начинается с v1.0.2.

## Лицензия

Код: Apache-2.0 (`LICENSE`). Тексты: CC BY 4.0 (`LICENSE-docs`).
