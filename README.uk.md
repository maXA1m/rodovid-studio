# rodovid-studio

[English](README.md) | Українська | [Polski](README.pl.md)

[![Engine Self-Test](https://github.com/maXA1m/rodovid-studio/actions/workflows/ci.yml/badge.svg)](https://github.com/maXA1m/rodovid-studio/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/maXA1m/rodovid-studio?color=3E5566)](https://github.com/maXA1m/rodovid-studio/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-3E5566.svg)](LICENSE)

**Відкрита AI-студія генеалогії** для доказового архівного пошуку, верстки друкованих родинних книг у форматі A4 PDF та створення автономного інтерактивного сайту роду, яким зручно поділитися з близькими.

> **Чому `rodovid-studio`?** Більшість сервісів прив’язують родовід до платної хмари, генерують шаблонні таблиці й не знають специфіки українських, польських та пострадянських архівів. `rodovid-studio` зберігає всі дані локально у прозорому JSON, дає AI-асистентам паралельні інструменти архівного пошуку та видає книжкові PDF-монографії й автономні веб-атласи.

- **Живий приклад атласу:** [maXA1m.github.io/rodovid-studio](https://maxa1m.github.io/rodovid-studio/)
- **Друковані книги A4 (стабільний дизайн без дрейфу):** стримана типографіка (`IBM Plex Sans`, палітра Arctic Slate та Glacial Ice Blue), широкі книжкові поля, історичні прологи на всю ширину сторінки, реєстрові дерева та шкали життя, карти переїздів з ареалами географічної неточності та **миттєва збірка `rodovid quick-book`** з будь-якого `.ged` або кейсу (`uk`, `en`, `pl`).
- **Паралельний AI-пошук:** атомарні патчі `rodovid patch --auto-ids` із відкатом при помилці валідації, блокування гілок (`rodovid lock`), аналіз найслабших ланок за впливом (`rodovid gaps`), правила доступу до порталів (`rodovid archives`) та нарізка неіндексованих метричних книг (`rodovid scan-triage`).
- **Флагманський пакет Україна, Польща, пострадянські архіви та діаспора:** маршрутизатор юрисдикцій (`ЦДІАК`, `ЦДІАЛ`, `e-Arkhiv`, `AGAD`, `Szukaj w Archiwach`, `Geneteka`, **`Память Народа` / `ОБД Меморіал`**, **`DuckArchive Inspector`** (`inspector.duckarchive.com`), `PRA.in.ua`, `Ridni.org`, `Open List`, `Яндекс.Архіви`, `Familio`, `VGD`, `FamilySearch`, `Arolsen`, портали діаспори США/Канади/Бразилії/Аргентини), матриця написань прізвищ та точний юліансько-григоріанський конвертер дат.
- **Опора на першоджерела:** люди, джерела (з `independence_group`), дослівні виписки (з `locator_bbox` фрагментами рукопису в PDF і веб-атласі) та зв’язки ведуться окремо з перевіркою `SHA-256` та ізольованою папкою для ДНК-нотаток.
- **Приватність без шкоди для сімейної книги:** зберігайте дані у зовнішній приватній папці (`--dir ~/my-family`) або на локальній гілці `personal/*`; живі родичі залишаються видимими у сімейних книгах і локальному атласі за замовчуванням (GPS EXIF з фото знімається автоматично, а для публічних демо є опційний прапорець `--hide-living`).

## Візуальний огляд

![Прев’ю сторінок родинної книги PDF](docs/assets/pdf-monograph-preview.jpg)

## Швидкий старт

### Варіант A — A4-книга за 10 секунд із готового GEDCOM (`.ged`)

```bash
pip install -e .
rodovid quick-book path/to/family.ged --lang uk   # підтримує uk, en, pl
```

Одразу збирає готову до друку A4-хроніку з поколінним деревом, шкалою життя, реєстром родичів і чергою архівної перевірки — з автоматичним контролем якості `rodovid audit-pdf`.

### Варіант B — Повноцінне архівне дослідження з AI-асистентом

> **Збережіть родинні дані приватними:** натисніть **"Use this template" → Create a new repository → Private** замість публічного форку (публічний форк на GitHub неможливо перевести у приватний).

Склонуйте свій приватний репозиторій (або створіть зовнішню папку через `--dir`), відкрийте в асистенті (Antigravity, Claude Code, Codex або Cursor) і вставте:

```text
Прочитай AGENTS.md.
Створи Python virtual environment, онови pip, встанови проєкт командою `pip install -e .` і виконай `rodovid install-hooks`.
Запусти `rodovid init <slug> --lang uk` (або `--lang en` / `--lang pl`), щоб створити локальний кейс personal/<slug>,
і проведи зі мною стартове опитування про родину українською мовою.
```

## Що всередині

Кожен напрямок зібраний у `skills/` разом з інструкцією (`SKILL.md`), скриптами, довідниками та JSON-файлами локалізації (`i18n/`):

```text
rodovid-studio/
├── AGENTS.md                   # Стартова інструкція й правила приватності
├── pyproject.toml              # Налаштування пакета та утиліта `rodovid`
├── skills/
│   ├── registry/               # Перевірка записів, хронологія, SHA-256 сканів, каталог доказів
│   ├── book_builder/           # Верстка книг A4 PDF, quick-book, схеми, скани, audit-pdf, i18n/
│   ├── family_tree/            # Авто-дерево, спорідненість (UK/EN/PL), GEDCOM, i18n/
│   ├── web_atlas/              # Автономний веб-атлас (локальні шрифти, пошук Ctrl+K, кропи, i18n/)
│   ├── dna/                    # Опціональні ізольовані інструменти для ДНК-кластерів і сегментів
│   └── research/               # Мультиагентний цикл, пострадянські/CEE архіви, scan-triage, дати
├── engine/                     # Спільний CLI, константи, JSON i18n-завантажувач, приватність, шрифти
├── cases/
│   ├── _template/              # Порожній англомовний шаблон
│   ├── _template_uk/           # Порожній україномовний шаблон
│   └── _template_pl/           # Порожній польськомовний шаблон
└── examples/
    └── sample-family/          # Повністю вигадана родина для живого демо
```

## Основні команди

```bash
rodovid init --dir ~/my-family --lang uk --title "Родина" # Створити окрему приватну папку кейсу (або `init <slug>`)
rodovid quick-book path/to/tree.ged --lang uk             # Зібрати A4-хроніку та план перевірки (uk|en|pl)
rodovid validate <case_dir> --hashes                      # Перевірити записи, хронологію, independence_group і SHA-256
rodovid patch <case_dir> delta.json --auto-ids            # Атомарний патч для паралельних агентів із відкатом
rodovid lock claim <case_dir> L0001 --owner agent-1       # Координація паралельних субагентів по гілках
rodovid gaps <case_dir>                                   # Найслабші ланки за впливом і план наступної хвилі пошуку
rodovid archives check https://pamyat-naroda.ru           # Перевірити режим доступу та паузи для архівного порталу
rodovid jurisdiction --region "Поділля" --year 1895       # Маршрутизатор історичних юрисдикцій і сучасних архівів
rodovid name-variants "Ковальський" --given "Іван"        # Матриця варіантів прізвищ, імен і по батькові
rodovid dates 1896-10-14 --from julian                    # Точний перерахунок юліанської та григоріанської дат
rodovid scan-triage scans/book.pdf --out /tmp/triage      # Нарізка неіндексованих метрик із лінійкою координат
rodovid hash-scan <case_dir> scans/record.png             # Підготувати запис скану для sources.json
rodovid evidence-catalog <case_dir>                       # Експортувати каталог фактів і сканів
rodovid audit-pdf <case_dir>/exports/<book>.pdf           # Перевірити заповнення й оформлення PDF
rodovid build-site <case_dir> [--lang uk] [--hide-living] # Зібрати автономний веб-атлас у папці web/
rodovid gedcom export <case_dir> exports/family.ged       # Експортувати або імпортувати GEDCOM 5.5.1 / 7.0
rodovid kinship <case_dir> P0001 P0007                    # Ступінь спорідненості (вуйко, стриєчний брат) і слабка ланка
rodovid check-privacy                                     # Перевірити відсутність витоків і паритет i18n/шаблонів
rodovid self-test --strict-main                           # Запустити повний набір тестів
```

## Мови та легке розширення

- **3 вбудовані мови:** українська (`uk`), англійська (`en`) та польська (`pl`) — зі стартовими шаблонами (`cases/_template_uk/`, `cases/_template/`, `cases/_template_pl/`), локалізованими книгами `quick-book`, традиційними назвами спорідненості (`вуйко`, `стрийко`, `стриєчний брат`, `wuj`, `stryj`), подвійними датами та веб-атласом.
- **Додавання нових мов без змін у Python/JS:** усі локалізовані рядки винесено у JSON-файли поруч із модулями (`engine/i18n/`, `skills/book_builder/i18n/`, `skills/family_tree/i18n/`, `skills/family_tree/i18n/kinship/`, `skills/web_atlas/i18n/`, `skills/research/data/date_locales.json`), а `rodovid check-privacy` автоматично перевіряє паритет ключів.
- Шрифт `IBM Plex Sans` одразу підтримує кирилицю та латиницю (включно з польською діакритикою).

## Приватність

`.gitignore` у `main` виключає всі особисті папки в `cases/*` (окрім трьох порожніх шаблонів), а також скани, сирі експорти ДНК, PDF і згенеровані сайти. Запустіть `rodovid install-hooks`, щоб заблокувати випадковий пуш гілок `personal/*` у публічні репозиторії (для резервного копіювання у власний приватний репозиторій дозвольте його явно: `git config rodovid.privateRemote origin`). Детальніше в [SECURITY.md](SECURITY.md).

## Ліцензія

Код, шаблони, демонстраційний приклад і документація поширюються за [ліцензією MIT](LICENSE), `Copyright (c) 2026 Max Mironenko`. Усі родинні дані залишаються приватними й належать лише вам. Шрифти — `IBM Plex Sans` (SIL OFL 1.1, `engine/fonts/OFL.txt`).
