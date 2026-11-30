"""Next prayer card for Couch TV custom cards.

Computes today's prayer times for one place (Egyptian General Authority of Survey method:
Fajr 19.5 degrees, Isha 17.5 degrees, Asr by the Shafi'i shadow rule) and writes cards.json with a
single card: the next prayer and the one after it. No network and no packages needed.

    python next_prayer.py                 # writes cards.json for now
    python next_prayer.py --at "2026-11-30 14:00" --print   # check a given local time
"""
import argparse
import json
import math
from datetime import datetime, timedelta, date
from zoneinfo import ZoneInfo

# Place: Alexandria, Egypt
LAT, LON, TZ = 31.2001, 29.9187, "Africa/Cairo"
FAJR_ANGLE, ISHA_ANGLE, ASR_FACTOR = 19.5, 17.5, 1
NAMES = ["Fajr", "Sunrise", "Dhuhr", "Asr", "Maghrib", "Isha"]


def _d2r(d): return d * math.pi / 180
def _r2d(r): return r * 180 / math.pi


def _sun(jd):
    """Sun declination (degrees) and equation of time (hours) for a Julian day."""
    d = jd - 2451545.0
    g = (357.529 + 0.98560028 * d) % 360
    q = (280.459 + 0.98564736 * d) % 360
    l = (q + 1.915 * math.sin(_d2r(g)) + 0.020 * math.sin(_d2r(2 * g))) % 360
    e = 23.439 - 0.00000036 * d
    ra = _r2d(math.atan2(math.cos(_d2r(e)) * math.sin(_d2r(l)), math.cos(_d2r(l)))) / 15
    eqt = q / 15 - (ra % 24)
    eqt = (eqt + 12) % 24 - 12
    decl = _r2d(math.asin(math.sin(_d2r(e)) * math.sin(_d2r(l))))
    return decl, eqt


def _julian(day):
    y, m, dd = day.year, day.month, day.day
    if m <= 2:
        y, m = y - 1, m + 12
    a = y // 100
    b = 2 - a + a // 4
    return int(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + dd + b - 1524.5


def _hour_angle(angle, decl):
    """Hours from noon until the sun is `angle` degrees below the horizon (negative angle = above)."""
    x = (-math.sin(_d2r(angle)) - math.sin(_d2r(LAT)) * math.sin(_d2r(decl))) / (
        math.cos(_d2r(LAT)) * math.cos(_d2r(decl)))
    return _r2d(math.acos(max(-1.0, min(1.0, x)))) / 15


def times_for(day):
    """The six times for a calendar day, as timezone-aware datetimes in TZ."""
    tz = ZoneInfo(TZ)
    jd = _julian(day) - LON / 360
    out = {}
    # iterate twice: the sun's position at each time's own moment
    guess = {"Fajr": 5, "Sunrise": 6, "Dhuhr": 12, "Asr": 13, "Maghrib": 18, "Isha": 18}
    for _ in range(2):
        res = {}
        for name, h in guess.items():
            decl, eqt = _sun(jd + h / 24)
            noon = 12 - eqt
            if name == "Dhuhr":
                res[name] = noon
            elif name == "Fajr":
                res[name] = noon - _hour_angle(FAJR_ANGLE, decl)
            elif name == "Sunrise":
                res[name] = noon - _hour_angle(0.833, decl)
            elif name == "Maghrib":
                res[name] = noon + _hour_angle(0.833, decl)
            elif name == "Isha":
                res[name] = noon + _hour_angle(ISHA_ANGLE, decl)
            elif name == "Asr":
                a = -_r2d(math.atan(1 / (ASR_FACTOR + math.tan(_d2r(abs(LAT - decl))))))
                res[name] = noon + _hour_angle(a, decl)
        guess = {k: v - LON / 15 for k, v in res.items()}  # UTC hours, for the next pass's sun position
    utc0 = datetime(day.year, day.month, day.day, tzinfo=ZoneInfo("UTC"))
    for name in NAMES:
        t = utc0 + timedelta(hours=guess[name])
        out[name] = t.astimezone(tz).replace(second=0, microsecond=0) + timedelta(minutes=1 if t.second >= 30 else 0)
    return out


def _fmt(t):
    return t.strftime("%I:%M %p").lstrip("0").lower()


def upcoming(now):
    """The next two prayers (Sunrise left out) after `now`."""
    seq = []
    for k in range(3):
        day = (now + timedelta(days=k)).date()
        ts = times_for(day)
        seq += [(n, ts[n]) for n in NAMES if n != "Sunrise"]
    later = [(n, t) for n, t in seq if t > now]
    return later[0], later[1]


def card(now):
    (n1, t1), (n2, t2) = upcoming(now)
    lead = "" if t1.date() == now.date() else "tomorrow · "
    return {"title": "Next prayer", "value": f"{n1} {_fmt(t1)}"[:24],
            "subtitle": f"{lead}then {n2} {_fmt(t2)} · Alexandria"[:60]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--at", help='local time "YYYY-MM-DD HH:MM" instead of now')
    ap.add_argument("--print", action="store_true", help="print today's times and the card")
    ap.add_argument("--out", default="cards.json")
    a = ap.parse_args()
    tz = ZoneInfo(TZ)
    now = datetime.strptime(a.at, "%Y-%m-%d %H:%M").replace(tzinfo=tz) if a.at else datetime.now(tz)
    c = card(now)
    if a.print:
        for n, t in times_for(now.date()).items():
            print(f"{n:8} {t:%H:%M}")
        print(json.dumps(c, ensure_ascii=False))
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump({"cards": [c]}, f, ensure_ascii=False)
        f.write("\n")


if __name__ == "__main__":
    main()
