# rodovid-studio

[English](README.md) | [Українська](README.uk.md) | Polski

[![Engine Self-Test](https://github.com/maXA1m/rodovid-studio/actions/workflows/ci.yml/badge.svg)](https://github.com/maXA1m/rodovid-studio/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/maXA1m/rodovid-studio?color=3E5566)](https://github.com/maXA1m/rodovid-studio/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-3E5566.svg)](LICENSE)

Darmowe, otwarte studio genealogiczne do badań historii rodziny z pomocą asystenta AI, składu drukowanych kronik rodzinnych A4 oraz tworzenia autonomicznego atlasu rodzinnego offline, który możesz przekazać bliskim.

Większość serwisów genealogicznych zamyka drzewo w płatnym abonamencie, generuje surowe tabele i słabo wspiera archiwa Europy Środkowo-Wschodniej. Rodovid Studio przechowuje całe archiwum lokalnie na Twoim komputerze, wyposaża asystentów AI w praktyczne narzędzia archiwalne i tworzy estetyczne książki do druku oraz strony działające bez internetu.

- **Demo atlasu online:** [maXA1m.github.io/rodovid-studio](https://maxa1m.github.io/rodovid-studio/)
- **Drukowane kroniki rodzinne:** spokojna monochromatyczna typografia, szerokie marginesy książkowe, pełnostronicowe prologi historyczne, drzewa pokoleń, osie czasu życia, mapy migracji oraz błyskawiczne monografie A4 z dowolnego pliku GEDCOM.
- **Badania archiwalne wspierane przez AI:** prowadź równoległe poszukiwania w różnych gałęziach bez gubienia źródeł, tnij gęste nieindeksowane księgi metrykalne na czytelne pasy i zaczynaj od najsłabszych ogniw w drzewie.
- **Stworzone dla archiwów Polski, Ukrainy, regionu postradzieckiego i diaspory:** kieruje historyczne miejscowości do współczesnych zasobów w Szukaj w Archiwach, AGAD, Genetece, ukraińskich archiwach państwowych, Pamyat Naroda, DuckArchive Inspector, PRA, Ridni, Open List, Yandex Archives, Familio, VGD, FamilySearch, Arolsen oraz portalach emigracyjnych obu Ameryk, z matrycą wariantów nazwisk i dokładną konwersją dat juliańskich na gregoriańskie.
- **Oparcie na dowodach pierwotnych:** oddziela osoby, źródła archiwalne, dosłowne odpisy i powiązania rodzinne, chroni skany sumą kontrolną i automatycznie wkleja wycinki rękopisów do książki i atlasu web.
- **Prywatność domyślna i pełna treść dla rodziny:** trzymaj badania w osobnym folderze lokalnym lub prywatnej gałęzi; żyjący krewni pozostają widoczni w księgach rodzinnych i lokalnym atlasie, dane GPS ze zdjęć są usuwane automatycznie, a dla wersji publicznych dostępny jest opcjonalny tryb ukrywania osób żyjących.

## Podgląd wizualny

![Podgląd stron rodzinnej kroniki PDF](docs/assets/pdf-monograph-preview.jpg)

## Szybki start

### Wariant A — Zbuduj kronikę A4 w kilka sekund z istniejącego pliku GEDCOM

```bash
pip install -e .
rodovid quick-book sciezka/do/drzewa.ged --lang pl
```

Polecenie od razu generuje gotową do druku kronikę A4 z drzewem pokoleń, osią czasu, spisem osób oraz planem weryfikacji najsłabszych ogniw po polsku, angielsku lub ukraińsku.

### Wariant B — Uruchom pełne studio badań archiwalnych z asystentem AI

> **Zachowaj prywatność danych rodzinnych:** kliknij **Use this template → Create a new repository → Private** zamiast publicznego forka, ponieważ publicznego forka na GitHubie nie można później zmienić na prywatny.

Sklonuj swoje prywatne repozytorium, otwórz je w Antigravity, Claude Code, Codex lub Cursor i wklej:

```text
Przeczytaj AGENTS.md.
Utwórz środowisko Python venv, zaktualizuj pip, zainstaluj projekt przez `pip install -e .` i uruchom `rodovid install-hooks`.
Uruchom `rodovid init <slug> --lang pl` (lub `--lang en` / `--lang uk`), aby utworzyć lokalny przypadek personal/<slug>,
a następnie przeprowadź ze mną wywiad wstępny o rodzinie po polsku.
```

## Co jest w środku

```text
rodovid-studio/
├── AGENTS.md                   # Instrukcja startowa dla asystenta i zasady prywatności
├── pyproject.toml              # Konfiguracja pakietu i narzędzie rodovid
├── skills/
│   ├── registry/               # Walidacja rejestru, chronologia, sumy skanów, katalog dowodów
│   ├── book_builder/           # Drukowane książki A4 PDF, quick-book, wykresy, skany, audyt
│   ├── family_tree/            # Automatyczne drzewo, przeglądarka pokrewieństwa, GEDCOM
│   ├── web_atlas/              # Autonomiczna strona rodziny z czcionkami, szukajką i wycinkami
│   ├── dna/                    # Opcjonalne odizolowane narzędzia dla klastrów i segmentów DNA
│   └── research/               # Warsztat wieloagentowy, katalog archiwów, daty, cięcie skanów
├── engine/                     # Wspólny CLI, loader języków, kontrola prywatności i czcionki
├── cases/
│   ├── _template/              # Pusty szablon angielski
│   ├── _template_uk/           # Pusty szablon ukraiński
│   └── _template_pl/           # Pusty szablon polski
└── examples/
    └── sample-family/          # Fikcyjna rodzina użyta w wersji demo
```

## Najważniejsze polecenia

```bash
rodovid init --dir ~/moja-rodzina --lang pl --title "Rodzina" # Utwórz osobny prywatny katalog
rodovid quick-book drzewo.ged --lang pl                       # Zbuduj kronikę A4 z pliku GEDCOM
rodovid validate <case_dir> --hashes                          # Zweryfikuj rejestr, chronologię i sumy skanów
rodovid patch <case_dir> delta.json --auto-ids                # Zapisz atomową aktualizację z walidacją
rodovid lock claim <case_dir> L0001 --owner agent-1           # Zablokuj gałąź na czas równoległych badań
rodovid gaps <case_dir>                                       # Wskaż najsłabsze ogniwa i zaplanuj badania
rodovid archives check https://inspector.duckarchive.com/en   # Sprawdź tryb dostępu do portalu archiwalnego
rodovid jurisdiction --region "Kraków" --year 1895            # Dopasuj historyczny region do archiwów
rodovid name-variants "Kowalski" --given "Jan"                # Wygeneruj warianty pisowni nazwisk i imion
rodovid dates 1896-10-14 --from julian                        # Przelicz daty juliańskie i gregoriańskie
rodovid scan-triage scans/ksiega.pdf --out /tmp/triage        # Potnij nieindeksowane skany na czytelne pasy
rodovid hash-scan <case_dir> scans/akt.png                    # Zarejestruj skan z sumą kontrolną SHA-256
rodovid evidence-catalog <case_dir>                           # Wyeksportuj pełny katalog faktów i skanów
rodovid audit-pdf <case_dir>/exports/<ksiazka>.pdf            # Skontroluj jakość składu i wypełnienie PDF
rodovid build-site <case_dir> [--lang pl] [--hide-living]     # Zbuduj autonomiczny atlas rodzinny
rodovid gedcom export <case_dir> exports/rodzina.ged          # Eksportuj lub importuj standardowy GEDCOM
rodovid kinship <case_dir> P0001 P0007                        # Znajdź stopień pokrewieństwa i słabe ogniwo
rodovid check-privacy                                         # Sprawdź brak wycieków danych prywatnych
rodovid self-test --strict-main                               # Uruchom pełny zestaw testów
```

## Języki

- **Polski, angielski i ukraiński gotowe od razu:** pełne szablony startowe, szybkie wydania drukowane, tradycyjne nazwy pokrewieństwa takie jak wuj, stryj czy brat stryjeczny, podwójne daty kalendarzowe oraz interfejs atlasu web.
- **Proste tłumaczenie na kolejne języki:** wszystkie napisy przechowywane są w zwykłych plikach JSON obok odpowiednich modułów, dzięki czemu dodanie nowego języka nie wymaga zmian w kodzie.
- **Polskie znaki i cyrylica bez konfiguracji:** dołączona czcionka IBM Plex Sans natywnie obsługuje polskie znaki diakrytyczne, ukraińską cyrylicę oraz standardowy alfabet łaciński.

## Prywatność

Prywatne foldery rodzinne, surowe skany, eksporty DNA, wygenerowane pliki PDF oraz strony internetowe są domyślnie wykluczone z gałęzi publicznej. Lokalny mechanizm ochronny blokuje przypadkowe wysłanie prywatnych gałęzi do publicznych repozytoriów, pozostawiając możliwość tworzenia kopii zapasowych we własnym prywatnym repozytorium. Więcej szczegółów znajdziesz w [SECURITY.md](SECURITY.md).

## Licencja

Kod, szablony startowe, fikcyjna rodzina demonstracyjna i dokumentacja są udostępniane na [licencji MIT](LICENSE), Copyright 2026 Max Mironenko. Wszystkie dane rodzinne, które dodasz, pozostają prywatne i należą wyłącznie do Ciebie. Dołączone czcionki to IBM Plex Sans na licencji SIL Open Font License 1.1.
