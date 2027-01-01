#!/usr/bin/env python3
"""
rodovid-studio — Deterministic cross-script name, patronymic & phonetic matrix generator.

Generates archival search variants across modern Ukrainian Cyrillic, pre-1918 Cyrillic
orthography, standard Romanization (KMU), Polish, German/Austro-Hungarian, Latin church
registers, feminine/masculine Slavic inflections, and Americas diaspora spellings.
"""
import argparse
import json
import re
from typing import Any

# Canonical multi-script given-name groups (Ukrainian, Imperial/RU, Polish, Latin parish, German, English/Diaspora)
GIVEN_NAME_GROUPS: list[dict[str, list[str]]] = [
    {"uk": ["Іван"], "pre1918": ["Иванъ", "Іоаннъ", "Иван"], "pl": ["Jan", "Iwan"], "la": ["Ioannes", "Joannes"], "de": ["Johann", "Iwan"], "en": ["John", "Ivan"]},
    {"uk": ["Василь"], "pre1918": ["Василій", "Василий"], "pl": ["Bazyli", "Wasyl"], "la": ["Basilius"], "de": ["Basil", "Wasyl"], "en": ["Basil", "Wasyl", "William"]},
    {"uk": ["Микола", "Миколай"], "pre1918": ["Николай"], "pl": ["Mikołaj"], "la": ["Nicolaus"], "de": ["Nikolaus"], "en": ["Nicholas", "Nick", "Mykola"]},
    {"uk": ["Петро"], "pre1918": ["Петръ", "Петр"], "pl": ["Piotr", "Petro"], "la": ["Petrus"], "de": ["Peter"], "en": ["Peter", "Petro"]},
    {"uk": ["Олександр"], "pre1918": ["Александръ", "Александр"], "pl": ["Aleksander"], "la": ["Alexander"], "de": ["Alexander"], "en": ["Alexander", "Alex"]},
    {"uk": ["Михайло"], "pre1918": ["Михаилъ", "Михаил"], "pl": ["Michał", "Mychajło"], "la": ["Michael"], "de": ["Michael"], "en": ["Michael", "Mike"]},
    {"uk": ["Григорій", "Гриць"], "pre1918": ["Григорій", "Григорий"], "pl": ["Grzegorz", "Hryhorij"], "la": ["Gregorius"], "de": ["Gregor"], "en": ["Gregory", "Harry", "George"]},
    {"uk": ["Степан", "Стефан"], "pre1918": ["Стефанъ", "Степанъ", "Степан"], "pl": ["Stefan", "Szczepan"], "la": ["Stephanus"], "de": ["Stephan", "Stefan"], "en": ["Stephen", "Steve"]},
    {"uk": ["Федір", "Теодор"], "pre1918": ["Ѳеодоръ", "Федоръ", "Федор"], "pl": ["Teodor", "Fedor"], "la": ["Theodorus"], "de": ["Theodor"], "en": ["Theodore", "Fred", "Fedor"]},
    {"uk": ["Дмитро"], "pre1918": ["Димитрій", "Дмитрій", "Дмитрий"], "pl": ["Dymitr", "Dmytro"], "la": ["Demetrius"], "de": ["Demetrius", "Dmytro"], "en": ["Dmytro", "Metro", "Dan"]},
    {"uk": ["Андрій"], "pre1918": ["Андрей", "Андрѣй"], "pl": ["Andrzej", "Andrij"], "la": ["Andreas"], "de": ["Andreas"], "en": ["Andrew", "Andriy"]},
    {"uk": ["Володимир"], "pre1918": ["Владиміръ", "Владимир"], "pl": ["Włodzimierz"], "la": ["Vladimirus"], "de": ["Wladimir"], "en": ["Walter", "Vladimir", "Volodymyr"]},
    {"uk": ["Павло"], "pre1918": ["Павелъ", "Павел"], "pl": ["Paweł", "Pawło"], "la": ["Paulus"], "de": ["Paul"], "en": ["Paul", "Pavlo"]},
    {"uk": ["Йосип", "Осип"], "pre1918": ["Іосифъ", "Осипъ", "Иосиф"], "pl": ["Józef", "Josyp"], "la": ["Josephus"], "de": ["Josef", "Joseph"], "en": ["Joseph", "Joe"]},
    {"uk": ["Семен"], "pre1918": ["Симеонъ", "Семенъ", "Семен"], "pl": ["Szymon", "Semen"], "la": ["Simeon", "Simon"], "de": ["Simon"], "en": ["Simon", "Sam", "Semen"]},
    {"uk": ["Яків"], "pre1918": ["Іаковъ", "Яковъ", "Яков"], "pl": ["Jakub"], "la": ["Jacobus"], "de": ["Jakob"], "en": ["Jacob", "Jack"]},
    {"uk": ["Тарас"], "pre1918": ["Тарасій", "Тарасъ"], "pl": ["Taras"], "la": ["Tarasius"], "de": ["Taras"], "en": ["Taras"]},
    {"uk": ["Олексій"], "pre1918": ["Алексѣй", "Алексей"], "pl": ["Aleksy", "Ołeksij"], "la": ["Alexius"], "de": ["Alexius"], "en": ["Alex", "Oleksiy"]},
    {"uk": ["Роман"], "pre1918": ["Романъ", "Роман"], "pl": ["Roman"], "la": ["Romanus"], "de": ["Roman"], "en": ["Roman"]},
    {"uk": ["Максим"], "pre1918": ["Максимъ", "Максим"], "pl": ["Maksym", "Maksymilian"], "la": ["Maximus"], "de": ["Maxim"], "en": ["Max", "Maksym"]},
    {"uk": ["Богдан"], "pre1918": ["Богданъ"], "pl": ["Bohdan", "Bogdan"], "la": ["Theodorus", "Bohdanus"], "de": ["Bohdan"], "en": ["Bohdan", "Dan"]},
    {"uk": ["Марія"], "pre1918": ["Марія", "Марья", "Мария"], "pl": ["Maria", "Maryja"], "la": ["Maria"], "de": ["Maria", "Marie"], "en": ["Mary", "Maria"]},
    {"uk": ["Ганна", "Анна"], "pre1918": ["Анна"], "pl": ["Anna", "Hanna"], "la": ["Anna"], "de": ["Anna"], "en": ["Anna", "Anne", "Hannah"]},
    {"uk": ["Олена"], "pre1918": ["Елена"], "pl": ["Helena", "Ołena"], "la": ["Helena"], "de": ["Helene", "Helena"], "en": ["Helen", "Elena", "Olena"]},
    {"uk": ["Катерина"], "pre1918": ["Екатерина"], "pl": ["Katarzyna", "Kateryna"], "la": ["Catharina"], "de": ["Katharina"], "en": ["Catherine", "Katherine", "Katie"]},
    {"uk": ["Софія"], "pre1918": ["Софія", "Софья", "София"], "pl": ["Zofia", "Sofija"], "la": ["Sophia"], "de": ["Sophie", "Sophia"], "en": ["Sophia", "Sophie"]},
    {"uk": ["Ольга"], "pre1918": ["Ольга"], "pl": ["Olga", "Olha"], "la": ["Olga"], "de": ["Olga"], "en": ["Olga", "Olha"]},
    {"uk": ["Анастасія", "Настя"], "pre1918": ["Анастасія", "Анастасия"], "pl": ["Anastazja"], "la": ["Anastasia"], "de": ["Anastasia"], "en": ["Anastasia", "Nettie", "Nancy"]},
    {"uk": ["Параска", "Параскева"], "pre1918": ["Параскева", "Прасковья"], "pl": ["Paraskewia", "Paraska"], "la": ["Parasceva"], "de": ["Paraska"], "en": ["Pearl", "Pauline", "Paraska"]},
    {"uk": ["Євдокія", "Явдоха"], "pre1918": ["Евдокія", "Авдотья", "Евдокия"], "pl": ["Eudokia", "Jewdokija"], "la": ["Eudocia"], "de": ["Eudokia"], "en": ["Eva", "Eudokia"]},
    {"uk": ["Тетяна"], "pre1918": ["Татіана", "Татьяна"], "pl": ["Tatiana", "Tetiana"], "la": ["Tatiana"], "de": ["Tatjana"], "en": ["Tanya", "Tatiana"]},
    {"uk": ["Наталія", "Наталя"], "pre1918": ["Наталія", "Наталья"], "pl": ["Natalia"], "la": ["Natalia"], "de": ["Natalie"], "en": ["Natalie", "Nettie"]},
    {"uk": ["Ірина", "Ярина"], "pre1918": ["Ирина", "Арина"], "pl": ["Irena", "Iryna"], "la": ["Irene"], "de": ["Irene"], "en": ["Irene", "Iryna"]},
    {"uk": ["Пелагія", "Палажка"], "pre1918": ["Пелагія", "Пелагея"], "pl": ["Pelagia"], "la": ["Pelagia"], "de": ["Pelagia"], "en": ["Pauline", "Pelagia"]},
    {"uk": ["Христина"], "pre1918": ["Христина", "Кристина"], "pl": ["Krystyna", "Chrystyna"], "la": ["Christina"], "de": ["Christine"], "en": ["Christina", "Christine"]},
    {"uk": ["Ксенія", "Оксана"], "pre1918": ["Ксенія", "Аксинья", "Ксения"], "pl": ["Ksenia", "Oksana"], "la": ["Xenia"], "de": ["Xenia"], "en": ["Oksana", "Xenia"]},
    {"uk": ["Варвара"], "pre1918": ["Варвара"], "pl": ["Barbara", "Warwara"], "la": ["Barbara"], "de": ["Barbara"], "en": ["Barbara"]},
    {"uk": ["Марфа", "Марта"], "pre1918": ["Марѳа", "Марфа"], "pl": ["Marta"], "la": ["Martha"], "de": ["Martha"], "en": ["Martha"]},
]

UK_TO_KMU = {
    "а": "a", "б": "b", "в": "v", "г": "h", "ґ": "g", "д": "d", "е": "e", "є": "ie",
    "ж": "zh", "з": "z", "и": "y", "і": "i", "ї": "i", "й": "i", "к": "k", "л": "l",
    "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "kh", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "shch", "ь": "", "ю": "iu", "я": "ia",
    "ы": "y", "э": "e", "ё": "yo", "ъ": "", "'": "", "’": "",
}
UK_TO_KMU_INIT = {"є": "ye", "ї": "yi", "й": "y", "ю": "yu", "я": "ya"}

UK_TO_PL = {
    "а": "a", "б": "b", "в": "w", "г": "h", "ґ": "g", "д": "d", "е": "e", "є": "je",
    "ж": "ż", "з": "z", "и": "y", "і": "i", "ї": "ji", "й": "j", "к": "k", "л": "ł",
    "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "ch", "ц": "c", "ч": "cz", "ш": "sz", "щ": "szcz", "ь": "", "ю": "ju", "я": "ja",
    "ы": "y", "э": "e", "ё": "jo", "ъ": "", "'": "", "’": "",
}

UK_TO_DE = {
    "а": "a", "б": "b", "в": "w", "г": "h", "ґ": "g", "д": "d", "е": "e", "є": "je",
    "ж": "sch", "з": "s", "и": "y", "і": "i", "ї": "ji", "й": "j", "к": "k", "л": "l",
    "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "ch", "ц": "z", "ч": "tsch", "ш": "sch", "щ": "schtsch", "ь": "", "ю": "ju", "я": "ja",
    "ы": "y", "э": "e", "ё": "jo", "ъ": "", "'": "", "’": "",
}

CYRILLIC_RE = re.compile(r"[\u0400-\u04FF]")


def _cap(s: str) -> str:
    return s[:1].upper() + s[1:] if s else s


def _translit(word: str, table: dict[str, str], init_table: dict[str, str] | None = None) -> str:
    out = []
    lw = word.lower()
    for idx, ch in enumerate(lw):
        if table is UK_TO_PL and ch == "л":
            nxt = lw[idx + 1] if idx + 1 < len(lw) else ""
            out.append("l" if nxt in ("ь", "і", "ї", "я", "ю", "є", "и", "е") else "ł")
        elif idx == 0 and init_table and ch in init_table:
            out.append(init_table[ch])
        else:
            out.append(table.get(ch, ch))
    res = "".join(out)
    # Polish smoothing for adjectival endings
    if table is UK_TO_PL:
        res = res.replace("łi", "li").replace("łj", "lj")
        res = re.sub(r"skyj$", "ski", res)
        res = re.sub(r"ckyj$", "cki", res)
        res = re.sub(r"ska$", "ska", res)
        res = re.sub(r"cka$", "cka", res)
    return _cap(res)


def _cyrillic_to_pre1918(word: str) -> list[str]:
    variants = []
    lw = word.lower()
    # Modern Ukrainian -> Russian/Imperial Cyrillic approximations
    ru = lw.replace("і", "и").replace("ї", "и").replace("є", "е").replace("ґ", "г")
    ru = re.sub(r"ський$", "ский", ru)
    ru = re.sub(r"цький$", "цкий", ru)
    ru = re.sub(r"ська$", "ская", ru)
    ru = re.sub(r"цька$", "цкая", ru)
    if ru != lw:
        variants.append(_cap(ru))
    # Pre-1918 trailing hard sign on final consonant
    if ru and ru[-1] in "бвгджзклмнпрстфхцчшщ":
        variants.append(_cap(ru + "ъ"))
    if lw and lw[-1] in "бвгджзклмнпрстфхцчшщ" and (lw + "ъ") != (ru + "ъ"):
        variants.append(_cap(lw + "ъ"))
    return list(dict.fromkeys(variants))


def _slavic_gender_pair(word: str) -> list[str]:
    lw = word.lower()
    pairs = [
        ("ський", "ська"), ("ська", "ський"),
        ("цький", "цька"), ("цька", "цький"),
        ("ский", "ская"), ("ская", "ский"),
        ("цкий", "цкая"), ("цкая", "цкий"),
        ("ов", "ова"), ("ова", "ов"),
        ("ев", "ева"), ("ева", "ев"),
        ("ін", "іна"), ("іна", "ін"),
        ("ин", "ина"), ("ина", "ин"),
        ("ski", "ska"), ("ska", "ski"),
        ("cki", "cka"), ("cka", "cki"),
        ("sky", "ska"), ("skiy", "skaya"),
    ]
    out = []
    for src, dst in pairs:
        if lw.endswith(src) and len(lw) > len(src) + 1:
            out.append(_cap(lw[:-len(src)] + dst))
            break
    return out


def _latin_phonetic_variants(word: str) -> list[str]:
    out = [word]
    w = word
    swaps = [
        (r"cz", "ch"), (r"ch", "cz"),
        (r"sz", "sh"), (r"sh", "sz"),
        (r"w", "v"), (r"v", "w"),
        (r"kh", "ch"), (r"kh", "h"),
        (r"skyi$", "ski"), (r"sky$", "ski"), (r"ski$", "sky"), (r"ski$", "skiy"),
        (r"cki$", "tsky"), (r"tska$", "cka"),
        (r"chuk$", "czuk"), (r"czuk$", "chuk"),
        (r"enko$", "inko"),
        (r"ż", "z"), (r"ł", "l"), (r"ó", "o"), (r"ś", "s"), (r"ć", "c"), (r"ń", "n"),
    ]
    for pat, rep in swaps:
        cand = re.sub(pat, rep, w, flags=re.IGNORECASE)
        if cand.lower() != w.lower():
            out.append(_cap(cand))
    return list(dict.fromkeys(out))


def generate_surname_variants(surname: str) -> dict[str, Any]:
    raw = surname.strip()
    is_cyr = bool(CYRILLIC_RE.search(raw))
    gender_forms = [raw] + _slavic_gender_pair(raw)

    uk_forms: list[str] = []
    pre1918_forms: list[str] = []
    kmu_forms: list[str] = []
    pl_forms: list[str] = []
    de_forms: list[str] = []
    diaspora_forms: list[str] = []

    if is_cyr:
        for f in gender_forms:
            uk_forms.append(f)
            pre1918_forms.extend(_cyrillic_to_pre1918(f))
            kmu = _translit(f, UK_TO_KMU, UK_TO_KMU_INIT)
            pl = _translit(f, UK_TO_PL)
            de = _translit(f, UK_TO_DE)
            kmu_forms.append(kmu)
            pl_forms.append(pl)
            de_forms.append(de)
            diaspora_forms.extend(_latin_phonetic_variants(kmu))
            diaspora_forms.extend(_latin_phonetic_variants(pl))
    else:
        for f in gender_forms:
            kmu_forms.append(f)
            diaspora_forms.extend(_latin_phonetic_variants(f))
            pl_forms.extend([v for v in _latin_phonetic_variants(f) if any(tok in v.lower() for tok in ("cz", "sz", "w", "ski", "cki"))])
            de_forms.extend([re.sub(r"ch", "tsch", re.sub(r"v", "w", f, flags=re.I), flags=re.I)])

    def _dedup(seq: list[str]) -> list[str]:
        seen = set()
        res = []
        for s in seq:
            s2 = s.strip()
            if s2 and s2.lower() not in seen:
                seen.add(s2.lower())
                res.append(s2)
        return res

    uk_u = _dedup(uk_forms)
    pre_u = _dedup(pre1918_forms)
    kmu_u = _dedup(kmu_forms)
    pl_u = _dedup(pl_forms)
    de_u = _dedup(de_forms)
    dia_u = _dedup(diaspora_forms)
    all_u = _dedup(uk_u + pre_u + kmu_u + pl_u + de_u + dia_u)

    return {
        "input": raw,
        "script": "cyrillic" if is_cyr else "latin",
        "ukrainian": uk_u,
        "pre1918_cyrillic": pre_u,
        "romanized_kmu": kmu_u,
        "polish": pl_u,
        "german_austrian": de_u,
        "diaspora_phonetic": dia_u,
        "all_variants": all_u,
    }


def lookup_given_name(given: str) -> dict[str, Any]:
    q = given.strip().lower()
    for grp in GIVEN_NAME_GROUPS:
        for vals in grp.values():
            if any(v.lower() == q for v in vals):
                all_v = list(dict.fromkeys(v for vals2 in grp.values() for v in vals2))
                return {"input": given.strip(), "matched": True, "by_script": grp, "all_variants": all_v}
    # Fallback transliteration
    base = generate_surname_variants(given)
    return {
        "input": given.strip(),
        "matched": False,
        "by_script": {
            "uk": base["ukrainian"],
            "pre1918": base["pre1918_cyrillic"],
            "pl": base["polish"],
            "de": base["german_austrian"],
            "en": base["romanized_kmu"],
        },
        "all_variants": base["all_variants"],
    }


def generate_patronymic_variants(father_given: str) -> dict[str, Any]:
    g = lookup_given_name(father_given)
    base_uk = (g["by_script"].get("uk") or [father_given.strip()])[0]
    stem = re.sub(r"[аяоеиійь]$", "", base_uk)
    pat_m = [f"{stem}ович", f"{stem}евич"] if CYRILLIC_RE.search(stem) else [f"{father_given.strip()}ovych", f"{father_given.strip()}evich"]
    pat_f = [f"{stem}івна", f"{stem}ївна", f"{stem}овна"] if CYRILLIC_RE.search(stem) else [f"{father_given.strip()}ivna", f"{father_given.strip()}ovna"]
    latin_father = (g["by_script"].get("la") or [father_given.strip()])[0]
    polish_father = (g["by_script"].get("pl") or [father_given.strip()])[0]
    return {
        "father_given": father_given.strip(),
        "male_patronymics": list(dict.fromkeys(pat_m)),
        "female_patronymics": list(dict.fromkeys(pat_f)),
        "latin_church_forms": [f"filius {latin_father}", f"filia {latin_father}"],
        "polish_forms": [f"syn {polish_father}", f"córka {polish_father}"],
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("surname", help="Surname to expand across scripts/languages")
    p.add_argument("--given", default=None, help="Optional given name (e.g. Іван, Олена, Jan, Helena)")
    p.add_argument("--patronymic", default=None, help="Optional father's given name to build patronymic / filius forms")
    p.add_argument("--json", action="store_true", help="Emit JSON output")
    args = p.parse_args(argv)

    out: dict[str, Any] = {"surname": generate_surname_variants(args.surname)}
    if args.given:
        out["given_name"] = lookup_given_name(args.given)
    if args.patronymic:
        out["patronymic"] = generate_patronymic_variants(args.patronymic)

    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0

    sn = out["surname"]
    print(f"SURNAME MATRIX: {sn['input']}")
    for label, key in (
        ("Ukrainian", "ukrainian"),
        ("Pre-1918 Cyrillic", "pre1918_cyrillic"),
        ("Romanized (KMU)", "romanized_kmu"),
        ("Polish", "polish"),
        ("German/Austrian", "german_austrian"),
        ("Diaspora phonetic", "diaspora_phonetic"),
    ):
        if sn[key]:
            print(f"  {label:18s}: {', '.join(sn[key])}")
    if "given_name" in out:
        gn = out["given_name"]
        print(f"\nGIVEN NAME: {gn['input']} -> {', '.join(gn['all_variants'])}")
    if "patronymic" in out:
        pt = out["patronymic"]
        print(f"\nPATRONYMIC ({pt['father_given']}): M={', '.join(pt['male_patronymics'])} | F={', '.join(pt['female_patronymics'])} | LA={', '.join(pt['latin_church_forms'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
