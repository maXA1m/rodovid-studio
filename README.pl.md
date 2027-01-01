# rodovid-studio

[English](README.md) | [Українська](README.uk.md) | Polski

[![Engine Self-Test](https://github.com/maXA1m/rodovid-studio/actions/workflows/ci.yml/badge.svg)](https://github.com/maXA1m/rodovid-studio/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/maXA1m/rodovid-studio?color=3E5566)](https://github.com/maXA1m/rodovid-studio/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-3E5566.svg)](LICENSE)

**Otwarte studio genealogiczne wspierane przez AI** do rzetelnych badań archiwalnych, składu drukowanych kronik rodzinnych A4 PDF oraz budowania autonomicznego atlasu rodzinnego offline do udostępnienia bliskim.

> **Dlaczego `rodovid-studio`?** Większość serwisów zamyka drzewo w płatnej subskrypcji, generuje surowe raporty tabelaryczne i nie wspiera specyfiki archiwów Polski, Ukrainy i regionu Europy Środkowo-Wschodniej. `rodovid-studio` przechowuje dane lokalnie w przejrzystym formacie JSON, udostępnia asystentom AI narzędzia równoległych badań i generuje eleganckie monografie A4 oraz strony działające bez internetu.

- **Demo atlasu online:** [maXA1m.github.io/rodovid-studio](https://maxa1m.github.io/rodovid-studio/)
- **Drukowane kroniki rodzinne A4:** spokojna typografia (`IBM Plex Sans`, paleta Arctic Slate i Glacial Ice Blue), szerokie marginesy książkowe, prologi historyczne na całą szerokość strony, drzewa pokoleń, osie czasu życia, mapy migracji z okręgami niepewności geograficznej oraz **kompilacja jednym poleceniem `rodovid quick-book`** z dowolnego pliku `.ged` lub przypadku (`pl`, `en`, `uk`).
- **Równoległy warsztat badawczy AI:** atomowe aktualizacje `rodovid patch --auto-ids` z automatycznym cofaniem przy błędzie walidacji, blokady gałęzi (`rodovid lock`), ranking najsłabszych ogniw (`rodovid gaps`), zasady tempa zapytań do archiwów (`rodovid archives`) oraz cięcie nieindeksowanych ksiąg metrykalnych na paski (`rodovid scan-triage`).
- **Pakiet Polska, Ukraina, archiwa postradzieckie i diaspora:** routing historycznych jurysdykcji (`Szukaj w Archiwach`, `AGAD`, `Geneteka`, `e-Arkhiv`, `CDIAK`, `CDIAL`, **`Pamyat Naroda` / `OBD Memorial`**, **`DuckArchive Inspector`** (`inspector.duckarchive.com`), `PRA.in.ua`, `Ridni.org`, `Open List`, `Yandex Archives`, `Familio`, `VGD`, `FamilySearch`, `Arolsen`, archiwa diaspory USA/Kanady/Brazylii/Argentyny), matryca wariantów nazwisk i imion (polski, łacina, cyrylica, niemiecki) oraz dokładny konwerter dat juliańskich ↔ gregoriańskich.
- **Oparcie na dowodach archiwalnych:** oddzielne rejestry osób, źródeł (z kontrolą duplikatów `independence_group`), dosłownych odpisów (z wycinkami rękopisu `locator_bbox` w PDF i Lightboxie) i powiązań z sumami `SHA-256` oraz odizolowanymi narzędziami DNA.
- **Prywatność domyślna i pełna treść dla rodziny:** przechowuj badania w osobnym folderze prywatnym (`--dir ~/moja-rodzina`) lub na lokalnej gałęzi `personal/*`; żyjący krewni pozostają widoczni w księgach rodzinnych i lokalnym atlasie (metadane EXIF/GPS są automatycznie usuwane, a dla publicznych wersji demo dostępna jest opcja `--hide-living`).

## Podgląd wizualny

![Podgląd stron rodzinnej kroniki PDF](docs/assets/pdf-monograph-preview.jpg)

## Szybki start

### Wariant A — Książka A4 w 10 sekund z istniejącego pliku GEDCOM (`.ged`)

```bash
pip install -e .
rodovid quick-book sciezka/do/drzewa.ged --lang pl   # obsługuje pl, en, uk
```

Natychmiast kompiluje gotową do druku kronikę A4 z drzewem pokoleń, osią czasu, spisem osób i planem weryfikacji najsłabszych ogniw — automatycznie sprawdzoną przez `rodovid audit-pdf`.

### Wariant B — Pełne badania archiwalne z asystentem AI

> **Zachowaj prywatność danych rodzinnych:** kliknij **"Use this template" → Create a new repository → Private** zamiast publicznego forka (publicznego forka na GitHubie nie da się zamienić na prywatny).

Sklonuj swoje prywatne repozytorium (lub utwórz niezależny katalog przez `--dir`), otwórz je w asystencie (Antigravity, Claude Code, Codex lub Cursor) i wklej:

```text
Przeczytaj AGENTS.md.
Utwórz środowisko Python venv, zaktualizuj pip, zainstaluj projekt przez `pip install -e .` i uruchom `rodovid install-hooks`.
Uruchom `rodovid init <slug> --lang pl` (lub `--lang en` / `--lang uk`), aby utworzyć lokalny przypadek personal/<slug>,
a następnie przeprowadź ze mną wywiad wstępny o rodzinie po polsku.
```

## Co jest w środku

Każdy obszar ma własny katalog w `skills/` z przewodnikiem (`SKILL.md`), skryptami, katalogami archiwów i plikami językowymi JSON (`i18n/`):

```text
rodovid-studio/
├── AGENTS.md                   # Instrukcja startowa i zasady prywatności
├── pyproject.toml              # Konfiguracja pakietu i narzędzie `rodovid`
├── skills/
│   ├── registry/               # Walidator rejestru, chronologia, sumy SHA-256, katalog dowodów
│   ├── book_builder/           # Silnik książek A4 PDF, quick-book, wykresy, skany, audit-pdf, i18n/
│   ├── family_tree/            # Automatyczne drzewo, pokrewieństwo (PL/EN/UK), GEDCOM, i18n/
│   ├── web_atlas/              # Autonomiczny atlas web (lokalne czcionki, szukaj Ctrl+K, wycinki, i18n/)
│   ├── dna/                    # Opcjonalne odizolowane narzędzia dla klastrów i segmentów DNA
│   └── research/               # Warsztat wieloagentowy, archiwa PL/UA/post-ZSRR, scan-triage, daty
├── engine/                     # Wspólny CLI, stałe, loader JSON i18n, prywatność, czcionki IBM Plex Sans
├── cases/
│   ├── _template/              # Pusty szablon angielski
│   ├── _template_uk/           # Pusty szablon ukraiński
│   └── _template_pl/           # Pusty szablon polski
└── examples/
    └── sample-family/          # W pełni fikcyjna rodzina użyta w wersji demo
```

## Najważniejsze polecenia

```bash
rodovid init --dir ~/moja-rodzina --lang pl --title "Rodzina" # Niezależny prywatny katalog (lub `init <slug>`)
rodovid quick-book drzewo.ged --lang pl                       # Kronika A4 i plan weryfikacji jednym poleceniem
rodovid validate <case_dir> --hashes                          # Walidacja rejestru, chronologii, independence_group i SHA-256
rodovid patch <case_dir> delta.json --auto-ids                # Atomowy zapis zmian z automatycznym cofaniem błędów
rodovid lock claim <case_dir> L0001 --owner agent-1           # Blokada gałęzi dla równoległych agentów
rodovid gaps <case_dir>                                       # Ranking najsłabszych ogniw i plan kolejnej fali badań
rodovid archives check https://inspector.duckarchive.com/en   # Sprawdź tryb dostępu i tempo zapytań do portalu
rodovid jurisdiction --region "Kraków" --year 1895            # Router historycznych jurysdykcji i współczesnych archiwów
rodovid name-variants "Kowalski" --given "Jan"                # Matryca pisowni nazwisk, imion i patronimików
rodovid dates 1896-10-14 --from julian                        # Dokładna konwersja dat juliańskich ↔ gregoriańskich
rodovid scan-triage scans/ksiega.pdf --out /tmp/triage        # Pocięcie nieindeksowanych skanów na paski z podziałką
rodovid hash-scan <case_dir> scans/akt.png                    # Wygeneruj wpis pliku z SHA-256 do sources.json
rodovid evidence-catalog <case_dir>                           # Eksport katalogu faktów i skanów
rodovid audit-pdf <case_dir>/exports/<ksiazka>.pdf            # Kontrola wypełnienia stron i jakości PDF
rodovid build-site <case_dir> [--lang pl] [--hide-living]     # Zbuduj autonomiczny atlas web w folderze web/
rodovid gedcom export <case_dir> exports/rodzina.ged          # Eksport lub import GEDCOM 5.5.1 / 7.0 (.ged)
rodovid kinship <case_dir> P0001 P0007                        # Stopień pokrewieństwa (wuj, stryj, brat stryjeczny)
rodovid check-privacy                                         # Kontrola prywatności i spójności plików i18n/szablonów
rodovid self-test --strict-main                               # Pełny zestaw testów automatycznych
```

## Języki i łatwe rozszerzanie

- **3 wbudowane języki:** polski (`pl`), angielski (`en`) i ukraiński (`uk`) — wraz z pełnymi szablonami (`cases/_template_pl/`, `cases/_template/`, `cases/_template_uk/`), lokalizacją `quick-book`, tradycyjnymi nazwami pokrewieństwa (`Wuj`, `Stryj`, `Brat stryjeczny`, `Вуйко`, `Стрийко`), podwójnymi datami i interfejsem atlasu web.
- **Nowe języki bez edycji kodu Python/JS:** wszystkie teksty językowe znajdują się w plikach JSON obok odpowiadających im modułów (`engine/i18n/`, `skills/book_builder/i18n/`, `skills/family_tree/i18n/`, `skills/family_tree/i18n/kinship/`, `skills/web_atlas/i18n/`, `skills/research/data/date_locales.json`), a `rodovid check-privacy` automatycznie pilnuje zgodności kluczy.
- Czcionka `IBM Plex Sans` natywnie obsługuje polskie znaki diakrytyczne oraz cyrylicę.

## Prywatność

Plik `.gitignore` na gałęzi `main` wyklucza wszystkie foldery rodzinne w `cases/*` (poza trzema pustymi szablonami), a także skany, surowe dane DNA, pliki PDF oraz wygenerowane strony. Uruchom `rodovid install-hooks`, aby zablokować przypadkowe wypchnięcie gałęzi `personal/*` do publicznego repozytorium (dla kopii zapasowej we własnym prywatnym repozytorium włącz ją jawnie: `git config rodovid.privateRemote origin`). Zobacz [SECURITY.md](SECURITY.md).

## Licencja

Kod, szablony, przykład demonstracyjny i dokumentacja udostępniane są na [licencji MIT](LICENSE), `Copyright (c) 2026 Max Mironenko`. Wszystkie dane rodzinne pozostają prywatne i należą wyłącznie do Ciebie. Czcionki — `IBM Plex Sans` (SIL OFL 1.1, `engine/fonts/OFL.txt`).
