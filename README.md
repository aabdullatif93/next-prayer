# Next prayer card

A single "Next prayer" card for the Couch TV home (custom cards), for Alexandria, Egypt.

- `next_prayer.py` works out today's prayer times (Egyptian General Authority of Survey:
  Fajr 19.5°, Isha 17.5°, Shafi'i Asr) and writes `cards.json` with the next prayer and the one after.
  No internet and no extra packages needed.
- `.github/workflows/next-prayer.yml` runs it every 15 minutes and saves `cards.json` when it changes.

The TV reads the raw file:

    https://raw.githubusercontent.com/<you>/<this repo>/main/cards.json

Change the place: edit `LAT`, `LON` and `TZ` at the top of `next_prayer.py`.

Check by hand: `python next_prayer.py --print`.
