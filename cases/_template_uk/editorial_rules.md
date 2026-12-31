# Редакційні правила кейсу `<person-slug>`

> Заповніть цей файл під конкретну родину. Усі спільні правила оформлення та QA живуть у `skills/book_builder/SKILL.md` та `skills/research/SKILL.md`.

## 1. Книги та мови
- **Основна книга:** `exports/Родинна_хроніка_rev1.pdf` (мова: `uk` / `en` / інша)

## 2. Приватність і змістові обмеження
- Теми, чутки або дані живих людей, які **не** включаються в сімейні видання чи веб-атлас:
- Чи включати ДНК-дослідження в книги або `web_config.json` (за замовчуванням: **ні**, ізольовано в `dna/`):
- Узгоджені сімейні форми імен чи топонімів, відмінні від архівних записів:

## 3. Команди збірки та перевірки (з кореня репозиторію)

```bash
rodovid validate cases/<person-slug> --hashes
python cases/<person-slug>/books/build_book_template.py --with-history
rodovid audit-pdf cases/<person-slug>/exports/Родинна_хроніка_та_епоха_rev1.pdf
rodovid build-site cases/<person-slug>
rodovid check-privacy
```
