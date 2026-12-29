#!/usr/bin/env python3
"""FigureFlow: turn a messy screenshot folder into numbered report figures.

Offline, zero-dependency. Originals are never moved, renamed or deleted:
FigureFlow copies images in capture-time order to a new folder as
Figure-01, Figure-02, ... and writes an index you can paste into a report.
Exact duplicates (same SHA-256) are reported and copied only once.
"""
from __future__ import annotations
import argparse, csv, fnmatch, hashlib, html, shutil, sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}

@dataclass
class Figure:
    number: int
    source: Path
    target_name: str
    captured: datetime
    sha256: str
    duplicate_of: int | None = None
    source_label: str = ""  # path relative to the scanned folder
    caption: str = ""  # optional caption from --captions file

def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def scan(folder: Path, prefix: str = "Figure", start: int = 1, width: int = 2,
         recursive: bool = False, exclude: Path | None = None,
         exclude_patterns: tuple[str, ...] = ()) -> list[Figure]:
    if start < 1:
        raise ValueError("--start must be 1 or greater")
    if not 1 <= width <= 6:
        raise ValueError("--width must be between 1 and 6")
    candidates = folder.rglob("*") if recursive else folder.iterdir()
    excluded = exclude.resolve() if exclude is not None else None
    def wanted(p: Path) -> bool:
        if not p.is_file() or p.suffix.lower() not in IMAGE_EXTS:
            return False
        if excluded is not None and excluded in p.resolve().parents:
            return False
        label = str(p.relative_to(folder))
        return not any(fnmatch.fnmatch(p.name, pat) or fnmatch.fnmatch(label, pat)
                       for pat in exclude_patterns)
    images = [p for p in candidates if wanted(p)]
    images.sort(key=lambda p: (p.stat().st_mtime, p.name.lower()))
    figures, seen, n = [], {}, start - 1
    for p in images:
        digest = sha256_of(p)
        if digest in seen:
            figures.append(Figure(seen[digest], p, "", datetime.fromtimestamp(p.stat().st_mtime),
                                  digest, seen[digest], str(p.relative_to(folder))))
            continue
        n += 1
        seen[digest] = n
        figures.append(Figure(n, p, f"{prefix}-{n:0{width}d}{p.suffix.lower()}",
                              datetime.fromtimestamp(p.stat().st_mtime), digest,
                              source_label=str(p.relative_to(folder))))
    return figures

def write_index(figures: list[Figure], out: Path, title: str) -> None:
    kept = [f for f in figures if f.duplicate_of is None]
    lines = [f"# {title}", "", f"{len(kept)} figures, in capture order.", ""]
    for f in kept:
        lines += [f"![Figure {f.number}]({f.target_name})", "",
                  f"**Figure {f.number}:** {f.caption or '_caption — describe what this shows._'} "
                  f"(source: `{f.source_label or f.source.name}`, {f.captured:%Y-%m-%d %H:%M})", ""]
    dupes = [f for f in figures if f.duplicate_of is not None]
    if dupes:
        lines += ["## Exact duplicates skipped", ""]
        lines += [f"- `{f.source_label or f.source.name}` is identical to Figure {f.duplicate_of}" for f in dupes] + [""]
    (out / "index.md").write_text("\n".join(lines), encoding="utf-8")
    # index.html: open in a browser and copy-paste figures + captions into
    # Word/Google Docs with images and numbering intact.
    esc = html.escape
    parts = ["<!DOCTYPE html>", '<html lang="en"><head><meta charset="utf-8">',
             f"<title>{esc(title)}</title>",
             "<style>body{font-family:Georgia,serif;max-width:760px;margin:2rem auto;"
             "padding:0 1rem}figure{margin:2rem 0}img{max-width:100%}"
             "figcaption{margin-top:.5rem}</style></head><body>",
             f"<h1>{esc(title)}</h1>",
             f"<p>{len(kept)} figures, in capture order.</p>"]
    for f in kept:
        label = f.source_label or f.source.name
        parts += ["<figure>",
                  f'<img src="{esc(f.target_name, quote=True)}" alt="Figure {f.number}">',
                  f"<figcaption><strong>Figure {f.number}:</strong> "
                  f"{esc(f.caption) if f.caption else '<em>caption — describe what this shows.</em>'} "
                  f"(source: <code>{esc(label)}</code>, {f.captured:%Y-%m-%d %H:%M})"
                  "</figcaption></figure>"]
    if dupes:
        parts += ["<h2>Exact duplicates skipped</h2>", "<ul>"]
        parts += [f"<li><code>{esc(f.source_label or f.source.name)}</code> "
                  f"is identical to Figure {f.duplicate_of}</li>" for f in dupes]
        parts += ["</ul>"]
    parts += ["</body></html>", ""]
    (out / "index.html").write_text("\n".join(parts), encoding="utf-8")
    # index.tex: paste-ready LaTeX figure environments for theses/papers.
    def tex(t: str) -> str:
        return (t.replace("\\", r"\textbackslash{}").replace("&", r"\&")
                 .replace("%", r"\%").replace("#", r"\#").replace("_", r"\_"))
    tex_lines = [f"% {title} — generated by FigureFlow", ""]
    for f in kept:
        cap = tex(f.caption) if f.caption else "Caption — describe what this shows."
        tex_lines += [r"\begin{figure}[htbp]", r"  \centering",
                      f"  \\includegraphics[width=0.9\\textwidth]{{{f.target_name}}}",
                      f"  \\caption{{{cap}}}",
                      f"  \\label{{fig:{f.number}}}", r"\end{figure}", ""]
    (out / "index.tex").write_text("\n".join(tex_lines), encoding="utf-8")
    with (out / "figures.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerow(["figure", "file", "source", "captured", "sha256"])
        for f in kept:
            w.writerow([f.number, f.target_name, f.source_label or f.source.name, f.captured.isoformat(timespec="seconds"), f.sha256])

def run(folder: Path, out: Path, prefix: str, title: str, apply: bool,
        start: int = 1, width: int = 2, recursive: bool = False,
        force: bool = False,
        exclude_patterns: tuple[str, ...] = (),
        captions: list[str] | None = None) -> list[Figure]:
    figures = scan(folder, prefix, start=start, width=width,
                   recursive=recursive, exclude=out,
                   exclude_patterns=exclude_patterns)
    kept = [f for f in figures if f.duplicate_of is None]
    for f, cap in zip(kept, captions or []):
        f.caption = cap.strip()
    for f in figures:
        label = f.source_label or f.source.name
        print(f"duplicate of Figure {f.duplicate_of}: {label}" if f.duplicate_of
              else f"{f.target_name}  <-  {label}  ({f.captured:%Y-%m-%d %H:%M})")
    # Safety: never write into the source folder itself, and never silently
    # overwrite figures or an index from an earlier run.
    if out.resolve() == folder.resolve():
        raise ValueError("Output folder must differ from the screenshot folder.")
    planned = [f.target_name for f in kept] + ["index.md", "index.html", "index.tex", "figures.csv"]
    clashes = [name for name in planned if (out / name).exists()]
    if not apply:
        if clashes:
            print(f"\nWarning: {len(clashes)} existing file(s) in {out} would need "
                  f"--force to overwrite: {', '.join(clashes)}")
        print(f"\nDry run: {len(kept)} figures would be copied to {out}. Add --apply to do it.")
        return figures
    if clashes and not force:
        raise FileExistsError(
            f"Refusing to overwrite {len(clashes)} existing file(s) in {out}: "
            f"{', '.join(clashes)}. Re-run with --force, or choose another -o folder.")
    out.mkdir(parents=True, exist_ok=True)
    for f in kept:
        shutil.copy2(f.source, out / f.target_name)
    write_index(figures, out, title)
    print(f"\nCopied {len(kept)} figures to {out} with index.md, index.html, index.tex and figures.csv. Originals untouched.")
    return figures

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Number screenshots as report figures, in capture order.")
    ap.add_argument("folder", type=Path, help="folder containing screenshots")
    ap.add_argument("-o", "--out", type=Path, default=None, help="output folder (default: <folder>/figures)")
    ap.add_argument("--prefix", default="Figure", help="file prefix (default: Figure)")
    ap.add_argument("--title", default="Figures", help="index title")
    ap.add_argument("--start", type=int, default=1,
                    help="first figure number, e.g. 8 to continue a chapter (default: 1)")
    ap.add_argument("--width", type=int, default=2,
                    help="digits in figure numbers, e.g. 3 for Figure-001 (default: 2)")
    ap.add_argument("--recursive", action="store_true",
                    help="also scan subfolders (the output folder is always skipped)")
    ap.add_argument("--captions", type=Path, default=None, metavar="FILE",
                    help="text file with one caption per line, applied in figure order")
    ap.add_argument("--exclude", action="append", default=[], metavar="GLOB",
                    help="skip screenshots matching this glob, e.g. --exclude '*draft*' (repeatable)")
    ap.add_argument("--force", action="store_true",
                    help="overwrite figures/index already in the output folder")
    ap.add_argument("--apply", action="store_true", help="actually copy (default is a dry-run preview)")
    a = ap.parse_args(argv)
    if not a.folder.is_dir():
        print(f"Not a folder: {a.folder}", file=sys.stderr); return 2
    try:
        run(a.folder, a.out or a.folder / "figures", a.prefix, a.title, a.apply,
            start=a.start, width=a.width, recursive=a.recursive, force=a.force,
            exclude_patterns=tuple(a.exclude),
            captions=(a.captions.read_text(encoding="utf-8").splitlines()
                      if a.captions else None))
    except (ValueError, FileExistsError) as exc:
        print(str(exc), file=sys.stderr); return 2
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
