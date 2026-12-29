# Changelog

## Unreleased

- `--exclude GLOB` (repeatable): skip draft screenshots by filename pattern.
- `--captions FILE`: one caption per line, applied in figure order to
  `index.md`, `index.html` and `index.tex` (HTML/LaTeX-escaped).
- `index.tex`: paste-ready LaTeX figure environments with labels.

- `--start` / `--width`: continue figure numbering across chapters
  (`Figure-008`, `Figure-001`).
- `--recursive`: scan subfolders; the output folder is always skipped so a
  previous run is never re-scanned.
- `index.html` written beside `index.md` for copy-pasting figures and
  captions into Word or Google Docs.
- Safety: refuses to overwrite existing figures/index without `--force`,
  and the output folder must differ from the screenshot folder.

## 0.1.0 — 2026-12-29

- First release: capture-time ordering, exact-duplicate detection (SHA-256),
  dry-run preview, `index.md` caption index and `figures.csv`, MIT license.
