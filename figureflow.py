#!/usr/bin/env python3
"""FigureFlow: turn a messy screenshot folder into numbered report figures.

Offline, zero-dependency. Originals are never moved, renamed or deleted:
FigureFlow copies images in capture-time order to a new folder as
Figure-01, Figure-02, ... and writes an index you can paste into a report.
Exact duplicates (same SHA-256) are reported and copied only once.
"""
from __future__ import annotations
import argparse, csv, hashlib, shutil, sys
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

def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def scan(folder: Path, prefix: str = "Figure") -> list[Figure]:
    images = [p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS]
    images.sort(key=lambda p: (p.stat().st_mtime, p.name.lower()))
    figures, seen, n = [], {}, 0
    for p in images:
        digest = sha256_of(p)
        if digest in seen:
            figures.append(Figure(seen[digest], p, "", datetime.fromtimestamp(p.stat().st_mtime), digest, seen[digest]))
            continue
        n += 1
        seen[digest] = n
        figures.append(Figure(n, p, f"{prefix}-{n:02d}{p.suffix.lower()}",
                              datetime.fromtimestamp(p.stat().st_mtime), digest))
    return figures

def write_index(figures: list[Figure], out: Path, title: str) -> None:
    kept = [f for f in figures if f.duplicate_of is None]
    lines = [f"# {title}", "", f"{len(kept)} figures, in capture order.", ""]
    for f in kept:
        lines += [f"![Figure {f.number}]({f.target_name})", "",
                  f"**Figure {f.number}:** _caption — describe what this shows._ "
                  f"(source: `{f.source.name}`, {f.captured:%Y-%m-%d %H:%M})", ""]
    dupes = [f for f in figures if f.duplicate_of is not None]
    if dupes:
        lines += ["## Exact duplicates skipped", ""]
        lines += [f"- `{f.source.name}` is identical to Figure {f.duplicate_of}" for f in dupes] + [""]
    (out / "index.md").write_text("\n".join(lines), encoding="utf-8")
    with (out / "figures.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerow(["figure", "file", "source", "captured", "sha256"])
        for f in kept:
            w.writerow([f.number, f.target_name, f.source.name, f.captured.isoformat(timespec="seconds"), f.sha256])

def run(folder: Path, out: Path, prefix: str, title: str, apply: bool) -> list[Figure]:
    figures = scan(folder, prefix)
    kept = [f for f in figures if f.duplicate_of is None]
    for f in figures:
        print(f"duplicate of Figure {f.duplicate_of}: {f.source.name}" if f.duplicate_of
              else f"{f.target_name}  <-  {f.source.name}  ({f.captured:%Y-%m-%d %H:%M})")
    if not apply:
        print(f"\nDry run: {len(kept)} figures would be copied to {out}. Add --apply to do it.")
        return figures
    out.mkdir(parents=True, exist_ok=True)
    for f in kept:
        shutil.copy2(f.source, out / f.target_name)
    write_index(figures, out, title)
    print(f"\nCopied {len(kept)} figures to {out} with index.md and figures.csv. Originals untouched.")
    return figures

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Number screenshots as report figures, in capture order.")
    ap.add_argument("folder", type=Path, help="folder containing screenshots")
    ap.add_argument("-o", "--out", type=Path, default=None, help="output folder (default: <folder>/figures)")
    ap.add_argument("--prefix", default="Figure", help="file prefix (default: Figure)")
    ap.add_argument("--title", default="Figures", help="index title")
    ap.add_argument("--apply", action="store_true", help="actually copy (default is a dry-run preview)")
    a = ap.parse_args(argv)
    if not a.folder.is_dir():
        print(f"Not a folder: {a.folder}", file=sys.stderr); return 2
    run(a.folder, a.out or a.folder / "figures", a.prefix, a.title, a.apply)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
