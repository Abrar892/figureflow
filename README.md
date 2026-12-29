# FigureFlow — Turn Messy Screenshots into Numbered Report Figures

Your report screenshots are named `Screenshot (47).png`, out of order, with
duplicates hiding in the folder. **FigureFlow** is a free, offline,
zero-dependency Python tool that turns a messy screenshot folder into clean,
numbered report figures — `Figure-01`, `Figure-02`, … — in capture-time
order, ready to drop into a lab report, assignment, thesis, or documentation.

## What it does

- **Orders screenshots by capture time** (file modification time), not by
  filename, so figures follow the order you actually took them.
- **Finds exact duplicates** with SHA-256 and copies each image only once,
  listing the skipped duplicates in the index.
- **Copies, never moves** — your original screenshots are never renamed,
  moved, or deleted.
- **Writes a caption index** (`index.md`) with a placeholder caption for
  every figure, an `index.html` you can open in a browser and copy-paste
  into Word or Google Docs, plus `figures.csv` (figure, file, source,
  captured, SHA-256) for records and reproducibility.
- **Continues your numbering** with `--start 8` (next chapter) and
  `--width 3` (`Figure-001`), and scans subfolders with `--recursive`.
- **Refuses to overwrite** figures or an index from an earlier run unless
  you pass `--force`; the output folder can never be the source folder.
- **Skip drafts** with repeatable `--exclude '*draft*'` globs, and apply
  **real captions** from a one-per-line `--captions captions.txt` file.
- **LaTeX ready** — `index.tex` has paste-ready `figure` environments with
  `\includegraphics`, `\caption` and `\label{fig:N}` for theses and papers.
- **Dry-run by default** — preview exactly what will happen before anything
  is copied. Add `--apply` to do it.
- **Fully offline, zero dependencies** — Python 3.10+ standard library only.
  Nothing is uploaded anywhere.

## Quick start

```bash
# Preview (dry run — writes nothing)
python figureflow.py ./screenshots

# Copy numbered figures to ./screenshots/figures with index.md + figures.csv
python figureflow.py ./screenshots --apply

# Custom output folder, prefix and index title
python figureflow.py ./screenshots -o ./report-figures --prefix Figure --title "Lab Figures" --apply

# Continue numbering from Figure-008, scan subfolders too
python figureflow.py ./screenshots --start 8 --width 3 --recursive --apply

# Skip drafts and apply captions you wrote (one per line, in figure order)
python figureflow.py ./screenshots --exclude '*draft*' --captions captions.txt --apply
```

Example output:

```text
Figure-01.png  <-  Screenshot 2026-12-28 175534.png  (2026-12-28 17:55)
Figure-02.png  <-  Screenshot 2026-12-28 175523.png  (2026-12-28 17:55)
duplicate of Figure 1: Screenshot (copy).png

Copied 2 figures to screenshots/figures with index.md and figures.csv. Originals untouched.
```

Supported image types: PNG, JPG/JPEG, WebP, BMP, GIF.

## Who it is for

Students writing lab reports and assignments, researchers preparing figures,
freelancers documenting work, and anyone who has ever renamed
`Screenshot (47).png` by hand at 2 a.m. before a submission.

## Honest limits

- Order uses file modification time. If you edited or re-saved a screenshot
  later, its position follows the edit time, not the original capture.
- Duplicate detection is exact (SHA-256). Near-duplicates — the same screen
  captured twice with a different clock — are kept as separate figures.
- Captions are placeholders. FigureFlow numbers and indexes your figures;
  describing what each one shows is still your job.

## FAQ

**Does it rename or delete my screenshots?** No. It copies; originals are
never moved, renamed or deleted, and it refuses to overwrite an earlier
run's figures unless you pass `--force`.

**Word, Google Docs, Markdown or LaTeX?** All four: `index.html` for
Word/Docs paste, `index.md` for Markdown, `index.tex` for LaTeX, and
`figures.csv` as a record of source file, capture time and SHA-256.

**My screenshots are in subfolders per week.** Use `--recursive`; the
output folder is always skipped so a previous run is never re-scanned.

## Tests

```bash
python -m unittest discover -s tests -v
```

## License

MIT — see [LICENSE](LICENSE).

---

Keywords: screenshot organizer, latex figures, figure captions, report figures, figure numbering, lab report
screenshots, duplicate screenshot finder, documentation tool, student
productivity, offline Python CLI.
