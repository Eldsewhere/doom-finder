# Doom Finder

**Live app:** https://eldsewhere.github.io/doom-finder/ (open it in Chrome or Edge and use *Install* to add it as an app)

A small installable web app (PWA) listing doom metal full-lengths from 2025–2026 with female vocalists.
Filter by subgenre, country and year; sort by any column.

- Single page: `index.html` (no build step). Works offline after the first visit (`sw.js`).
- Band, album, genre and year data come from Encyclopaedia Metallum (metal-archives.com).
  It does not record vocalist gender: vocalists were picked from lineups by name, so some entries may be wrong
  and some singers are missing.
- Flags and site icons load from flagcdn.com and Google's favicon service.

Run locally: serve the folder with any static server, e.g. `python -m http.server`, and open http://localhost:8000.
