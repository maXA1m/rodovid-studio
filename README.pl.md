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
- **Prywatność domyślna i pełna treść dla rodziny:** trzymaj badania lokalnie na swoim komputerze; żyjący krewni pozostają widoczni w księgach rodzinnych i lokalnym atlasie, dane GPS ze zdjęć są usuwane automatycznie, a dla wersji publicznych dostępny jest opcjonalny tryb ukrywania osób żyjących.

## Podgląd wizualny

![Podgląd stron rodzinnej kroniki PDF](docs/assets/pdf-monograph-preview.jpg)

## Szybki start

Otwórz swojego asystenta AI — Antigravity, Claude Code, Codex lub Cursor — i wybierz jedno z dwóch gotowych poleceń poniżej.

### Wariant A — Zamień istniejące drzewo GEDCOM w drukowaną książkę

```text
Sklonuj https://github.com/maXA1m/rodovid-studio, skonfiguruj środowisko i przygotuj drukowaną kronikę rodzinną A4 po polsku z mojego pliku GEDCOM pod ścieżką <sciezka-do-pliku.ged>.
```

### Wariant B — Rozpocznij badania historii rodziny od zera

```text
Sklonuj https://github.com/maXA1m/rodovid-studio, przeczytaj AGENTS.md, skonfiguruj wszystko i utwórz dla mnie prywatne lokalne archiwum rodzinne wraz z wywiadem wstępnym po polsku.
```

Chcesz mieć również prywatną kopię zapasową na GitHubie? Najpierw kliknij **Use this template → Create a new repository → Private** i podaj asystentowi adres swojego prywatnego repozytorium.

## Co jest w środku

```text
rodovid-studio/
├── AGENTS.md                   # Instrukcja startowa dla asystenta, lista poleceń i zasady prywatności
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

## Języki

- **Polski, angielski i ukraiński gotowe od razu:** pełne szablony startowe, szybkie wydania drukowane, tradycyjne nazwy pokrewieństwa takie jak wuj, stryj czy brat stryjeczny, podwójne daty kalendarzowe oraz interfejs atlasu web.
- **Proste tłumaczenie na kolejne języki:** wszystkie napisy przechowywane są w zwykłych plikach JSON obok odpowiednich modułów, dzięki czemu dodanie nowego języka nie wymaga zmian w kodzie.
- **Polskie znaki i cyrylica bez konfiguracji:** dołączona czcionka IBM Plex Sans natywnie obsługuje polskie znaki diakrytyczne, ukraińską cyrylicę oraz standardowy alfabet łaciński.

## Licencja

Kod, szablony startowe, fikcyjna rodzina demonstracyjna i dokumentacja są udostępniane na [licencji MIT](LICENSE), Copyright 2026 Max Mironenko. Wszystkie dane rodzinne, które dodasz, pozostają prywatne i należą wyłącznie do Ciebie. Dołączone czcionki to IBM Plex Sans na licencji SIL Open Font License 1.1. Zasady bezpieczeństwa znajdziesz w [SECURITY.md](SECURITY.md).
