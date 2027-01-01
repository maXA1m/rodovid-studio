# Zasady redakcyjne dla przypadku `<person-slug>`

> Wypełnij dla konkretnej rodziny. Wspólne zasady typografii, układu i QA znajdują się w `skills/book_builder/SKILL.md` oraz `skills/research/SKILL.md`.

## 1. Książki i języki
- **Główna książka:** `exports/Kronika_Rodzinna_rev1.pdf` (język: `pl` / `en` / `uk` / inny)

## 2. Prywatność i ograniczenia treści
- Tematy, plotki lub szczegóły dotyczące osób żyjących, których **nie wolno** umieszczać w wydaniach rodzinnych ani w atlasie web:
- Czy badania DNA mogą pojawiać się w książkach lub `web_config.json` (domyślnie: **nie**, odizolowane w `dna/`):
- Uzgodnione z rodziną formy imion, nazwisk i nazw miejscowości różniące się od pisowni archiwalnej:

## 3. Polecenia budowania i weryfikacji (z katalogu głównego repozytorium)

```bash
rodovid validate cases/<person-slug> --hashes
python cases/<person-slug>/books/build_book_template.py --with-history
rodovid audit-pdf cases/<person-slug>/exports/Kronika_Rodzinna_i_Epoka_rev1.pdf
rodovid build-site cases/<person-slug>
rodovid check-privacy
```
