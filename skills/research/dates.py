#!/usr/bin/env python3
"""
rodovid-studio — Exact Julian / Gregorian dual-calendar converter for archival records.

Essential for Ukrainian, Imperial Russian, and Greek-Catholic Galician church metric books
prior to 1918 (where +12 days applies in 1800-1900 and +13 days in 1900-1918).
Uses exact astronomical Julian Day Number (JDN) arithmetic for zero century-edge bugs.
"""
import argparse
import datetime as dt
import json
from pathlib import Path
from typing import Any

DATE_LOCALES_PATH = Path(__file__).resolve().parent / "data" / "date_locales.json"


def _load_date_locales() -> dict[str, dict[str, Any]]:
    return json.loads(DATE_LOCALES_PATH.read_text(encoding="utf-8-sig"))


def julian_to_jdn(year: int, month: int, day: int) -> int:
    a = (14 - month) // 12
    y = year + 4800 - a
    m = month + 12 * a - 3
    return day + (153 * m + 2) // 5 + 365 * y + y // 4 - 32083


def gregorian_to_jdn(year: int, month: int, day: int) -> int:
    a = (14 - month) // 12
    y = year + 4800 - a
    m = month + 12 * a - 3
    return day + (153 * m + 2) // 5 + 365 * y + y // 4 - y // 100 + y // 400 - 32045


def jdn_to_gregorian(jdn: int) -> tuple[int, int, int]:
    a = jdn + 32044
    b = (4 * a + 3) // 146097
    c = a - (146097 * b) // 4
    d = (4 * c + 3) // 1461
    e = c - (1461 * d) // 4
    m = (5 * e + 2) // 153
    day = e - (153 * m + 2) // 5 + 1
    month = m + 3 - 12 * (m // 10)
    year = 100 * b + d - 4800 + (m // 10)
    return year, month, day


def jdn_to_julian(jdn: int) -> tuple[int, int, int]:
    b = 0
    c = jdn + 32082
    d = (4 * c + 3) // 1461
    e = c - (1461 * d) // 4
    m = (5 * e + 2) // 153
    day = e - (153 * m + 2) // 5 + 1
    month = m + 3 - 12 * (m // 10)
    year = b * 100 + d - 4800 + (m // 10)
    return year, month, day


def _is_julian_leap(year: int) -> bool:
    return year % 4 == 0


def _validate_ymd(year: int, month: int, day: int, calendar: str) -> None:
    if not (1 <= month <= 12):
        raise ValueError(f"Invalid month: {month}")
    if calendar == "gregorian":
        dt.date(year, month, day)
        return
    dim = [0, 31, 29 if _is_julian_leap(year) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    if not (1 <= day <= dim[month]):
        raise ValueError(f"Invalid Julian date: {year:04d}-{month:02d}-{day:02d}")


def _fmt_dual(j: tuple[int, int, int], g: tuple[int, int, int], months: list[str] | tuple[str, ...]) -> str:
    jy, jm, jd = j
    gy, gm, gd = g
    if jy == gy and jm == gm:
        return f"{jd} [{gd}] {months[jm]} {jy}"
    if jy == gy:
        return f"{jd} {months[jm]} [{gd} {months[gm]}] {jy}"
    return f"{jd} {months[jm]} {jy} [{gd} {months[gm]} {gy}]"


def convert_date(date_str: str, source_calendar: str = "julian") -> dict[str, Any]:
    parts = date_str.strip().split("-")
    if len(parts) != 3:
        raise ValueError(f"Expected YYYY-MM-DD date string, got: {date_str!r}")
    y, m, d = int(parts[0]), int(parts[1]), int(parts[2])
    cal = source_calendar.strip().lower()
    if cal not in ("julian", "gregorian"):
        raise ValueError("source_calendar must be 'julian' or 'gregorian'")
    _validate_ymd(y, m, d, cal)

    if cal == "julian":
        jdn = julian_to_jdn(y, m, d)
        jul = (y, m, d)
        greg = jdn_to_gregorian(jdn)
    else:
        jdn = gregorian_to_jdn(y, m, d)
        greg = (y, m, d)
        jul = jdn_to_julian(jdn)

    # Offset in days between calendars at this instant (e.g. +12 in 19th c., +13 in 20th c.)
    offset_days = jdn - gregorian_to_jdn(*jul)
    locales = _load_date_locales()
    dual = {code: _fmt_dual(jul, greg, cfg["months"]) for code, cfg in locales.items()}

    out: dict[str, Any] = {
        "input": date_str.strip(),
        "input_calendar": cal,
        "julian": f"{jul[0]:04d}-{jul[1]:02d}-{jul[2]:02d}",
        "gregorian": f"{greg[0]:04d}-{greg[1]:02d}-{greg[2]:02d}",
        "offset_days": offset_days,
        "dual": dual,
    }
    for code, txt in dual.items():
        out[f"dual_{code}"] = txt
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("date_str", help="Date in YYYY-MM-DD format (e.g. 1896-10-14)")
    p.add_argument("--from", dest="source_calendar", choices=("julian", "gregorian"), default="julian", help="Calendar of input date (default: julian)")
    p.add_argument("--json", action="store_true", help="Emit JSON output")
    args = p.parse_args(argv)

    res = convert_date(args.date_str, source_calendar=args.source_calendar)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    print(f"Julian:    {res['julian']}  |  Gregorian: {res['gregorian']}  (offset: +{res['offset_days']}d)")
    for code, txt in res["dual"].items():
        print(f"Editorial {code.upper()}: {txt}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
