# Website

Static site for this study: the paper's result beside ours, and a setting bench that exports a checked case sheet.

- `npm ci`, then `npm run build` (writes `public/data.json` from validated results, then `dist/`), then `npm run check` (compares every projected field back to claims.json and results/).
- `python3 website/tools/check_export.py <case-sheet.json>` from the package folder checks a downloaded case sheet.
- Design decisions are in `UI-SPEC.md`; numbers shown must be claim display values or listed in `claims-allow.txt`.
- Base path: set `SITE_BASE` at build time (default `./`).
