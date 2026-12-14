<!-- translation-of: README.md sha256: 00b67155e83d -->
# publisher

[English](README.md) · **Українська** · [русский](README.ru.md)

Обв'язка (harness) для Claude Code, яка перетворює готовий особистий репозиторій на чисту публічну копію: білий список файлів, свіжа історія, перевірки, рев'ю очима сторонньої людини і файл передачі (handoff) з кроками, які власник робить руками. Claude готує; власник створює репозиторій на GitHub, комітить, пушить і робить його публічним.

Входить до бібліотеки [ArchMaxima](https://github.com/becesha/ArchMaxima); працює сама по собі.

## Як це працює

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

## Що всередині

| Шлях | Що |
|---|---|
| `CLAUDE.md`, `.claude/` | обв'язка: правила, скіли `prepare` і `new-target`, дозволи |
| `engine/` | скрипти: експорт, перевірка, handoff, preflight, перевірка клону, канарковий тест ([README](engine/README.md)) |
| `docs/harness.md` | модель загроз: кожна загроза і механізм, що її закриває |
| `docs/flows.md`, `docs/incident.md`, `docs/review-prompt.md` | потоки роботи, план дій при витоку, рев'ю сторонньої людини |
| `docs/acceptance.md` | критерії приймання і паперовий тест |
| `docs/project/` | бриф, контекст, джерела, відкриті питання |
| `project-seed/` | порожній приватний набір (kit): приклади налаштувань, ліцензії, журнал релізів, хук pre-push, який відмовляє |

## Три місця, три git

```
<PUB>/                 this harness (Claude Code starts here)
├── project/           private kit, its own git, no remote, push refused   (git-ignored here)
├── stage/<name>/      dry-run copy that Claude builds and scans   (git-ignored here)
├── repos/<name>/      one public copy per target, its own git and GitHub remote; read-only for Claude   (git-ignored here)
└── checks/            throwaway clones for the clone check   (git-ignored here)
```

Обв'язка не зберігає нічого особистого, тому може опублікувати сама себе. Усе особисте (які репозиторії, приватний список слів, публічні README, ім'я автора) живе в `project/`.

## Як користуватися

```bash
git clone https://github.com/becesha/publisher-arch.git <PUB>
cd <PUB>
git config core.hooksPath .githooks          # secrets scan before every harness commit (needs gitleaks)
claude                                       # first session: Claude gives the commands that copy project-seed/ into project/
```

Три локальні речі ви додаєте самі, жодна не лежить у git: remote `upstream` на вашу власну приватну копію цієї обв'язки (`git remote add upstream <path>`; перевірки на хості порівнюють з нею `engine/`, тому код, змінений у сесії, не запуститься), `CLAUDE.local.md` зі справжніми шляхами за `<PUB>`, `<WORK>` і `<HUB>`, і `.claude/settings.local.json` з `.claude/settings.local.example.json`.

Потім заповніть `project/publisher.toml` (ваша noreply-адреса GitHub), `project/private-words.txt` і по одній папці на ціль з `project/targets/_example/`. Попросіть "подготовь к публикации <name> <tag>" (обв'язка говорить із власником російською; змініть мову в `CLAUDE.md` під себе).

## Чого тут немає

Мої робочі записи (kit, журнал релізів, нотатки) приватні за задумом: ви бачите механізм, а не мої дані. Те саме із записами хабу, в якому зібрана ця обв'язка: документи посилаються на ADR хабу і знахідки рев'ю (B1, M3, ...) за номерами, а самі файли приватні. Номери версій до v1.0.2 у документах внутрішні; публічна історія починається з v1.0.2.

## Ліцензія

Код: Apache-2.0 (`LICENSE`). Тексти: CC BY 4.0 (`LICENSE-docs`).
