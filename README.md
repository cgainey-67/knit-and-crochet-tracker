# Hook & Needle

Hook & Needle is a single-page tracker for knitting and crochet projects, linked to Ravelry.

Live app: https://claude.ai/artifact/YWMbE3P5Venh6Sqd2bbpQM

## What's here

- `knitting/index.html` is the app: projects, row counter and extra counters, photos, pattern PDFs with markup tools and a row marker, yarn substitutes.
- `knitting/ravelry.json` is the copy of the Ravelry library, queue and projects the app reads.
- `knitting/rimg/` holds the pattern pictures.
- `rav/sync.py` (with `rav/subs.py`) refreshes `ravelry.json`, the pictures and the yarn substitutes from the Ravelry API. Run it from the `rav` folder: `python3 sync.py`. It needs access to api.ravelry.com with a Ravelry key.
- `icon/` holds the app icon.
