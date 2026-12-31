# rodovid-studio

[English](README.md) | Українська

[![Engine Self-Test](https://github.com/maXA1m/rodovid-studio/actions/workflows/ci.yml/badge.svg)](https://github.com/maXA1m/rodovid-studio/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-3E5566.svg)](LICENSE)

**AI-first, privacy-first студія родинної історії** для доказового дослідження предків, верстки мінімалістичних PDF-монографій і створення автономних інтерактивних веб-атласів.

- **Живий демо-атлас (вигадана родина):** [maXA1m.github.io/rodovid-studio](https://maxa1m.github.io/rodovid-studio/) *(100% синтетичний приклад без реальних персональних даних)*
- **Skills-first архітектура:** кожна функціональна область (`registry`, `book_builder`, `family_tree`, `web_atlas`, `dna`, `research`) зберігає свій `SKILL.md`, Python-модулі, шаблони та схеми разом у `skills/<feature>/`.
- **Редакційна естетика:** стримана палітра Arctic Slate (`#3E5566`) і Glacial Ice Blue (`#6B95B5`), шрифт `IBM Plex Sans`, широкі поля 28 мм, історичні прологи на повну ширину 210 мм, векторні дерева, шкали життя й карти міграцій.
- **Спершу докази й приватність:** розділення `Джерело → Твердження → Зв’язок` у JSON-реєстрі, перевірка сканів за `SHA-256`, імпорт/експорт GEDCOM, ізольований ДНК-контур і локальний `pre-push` захист.

## Швидкий старт (приватність за замовчуванням)

> **Порада з приватності:** натисніть **"Use this template" → Create a new repository → Private** замість публічного форку (публічний форк на GitHub неможливо зробити приватним).

Далі вставте цей запит у свого AI-агента (Antigravity, Claude Code, Codex, Cursor):

```text
Склонуй мій приватний репозиторій rodovid-studio і прочитай AGENTS.md.
Створи Python venv, виконай `pip install -e .` і `rodovid install-hooks`.
Запусти `rodovid init <slug> --lang uk` (або `--lang en`) для створення локальної гілки personal/<slug>,
після чого проведи зі мною стартове опитування про родину українською мовою.
```

## Архітектура (Skills-First)

```text
rodovid-studio/
├── AGENTS.md                        # Короткий маршрутизатор та правила приватності
├── plugin.json                      # Маніфест AI-плагіна
├── pyproject.toml                   # Єдиний CLI `rodovid`
├── skills/                          # Ізольовані функціональні домени (SKILL.md + код + ресурси)
│   ├── registry/                    # Власний валідатор реєстру, SHA-256 сканів, каталог доказів
│   ├── book_builder/                # PDF-рушій монографій (таблиці, діаграми, прологи) та аудит PDF
│   ├── family_tree/                 # Авто-дерево з data/, інтерактивний переглядач, міст GEDCOM
│   ├── web_atlas/                   # Генератор автономного веб-атласу (локальні шрифти, Ctrl+K, i18n)
│   ├── dna/                         # Опціональний ізольований ДНК-модуль (кластери, сегменти, PDF-звіт)
│   └── research/                    # Методологія дослідження, опитування й паралельна робота
├── engine/                          # Спільне ядро CLI, ініціалізація кейсів, перевірки приватності, шрифти
├── cases/
│   ├── _template/                   # Порожній англомовний шаблон
│   └── _template_uk/                # Порожній україномовний шаблон
└── examples/
    └── sample-family/               # 100% вигаданий 4-поколінний приклад і демо на GitHub Pages
```

## Основні команди CLI

```bash
rodovid init <slug> --lang uk --title "Родина"           # Створити ізольований кейс personal/<slug>
rodovid validate cases/<slug> --hashes                   # Перевірити реєстр і SHA-256 сканів
rodovid hash-scan cases/<slug> scans/record.png          # Згенерувати запис files[] для sources.json
rodovid evidence-catalog cases/<slug>                    # Експортувати каталог доказів (JSON + Markdown)
rodovid audit-pdf cases/<slug>/exports/<book>.pdf        # Обов’язковий аудит PDF після збірки
rodovid build-site cases/<slug>                          # Зібрати автономний веб-атлас у cases/<slug>/web/
rodovid gedcom export cases/<slug> exports/family.ged    # Експорт/імпорт GEDCOM 5.5.1 / 7.0
rodovid check-privacy                                    # Перевірка приватності, секретів і паритету
rodovid self-test --strict-main                          # Повний набір тестів та евалів
```

## Приватність: ніколи не публікуйте родинні дані

`.gitignore` у `main` ігнорує всі папки `cases/*`, крім шаблонів, а також важкі файли (`scans/`, `originals/`, `exports/`, `web/`, `*.pdf`). Встановіть локальний захист командою `rodovid install-hooks` і ніколи не пушіть гілки `personal/*` у публічний репозиторій. Див. [SECURITY.md](SECURITY.md).

## Ліцензія

Код, шаблони, вигаданий приклад і документація: [MIT](LICENSE), `Copyright (c) 2026 Max Mironenko`. Ваші особисті родинні дані в `cases/` лишаються приватними. Шрифти `IBM Plex Sans` — SIL OFL 1.1 (`engine/fonts/OFL.txt`).
