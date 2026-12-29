import os, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from figureflow import run, scan

class FigureFlowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.dir = Path(self.tmp.name)
        # three screenshots out of name order, plus one exact duplicate and a non-image
        for name, data, t in [("Screenshot c.png", b"C", 3000), ("Screenshot a.png", b"A", 1000),
                              ("Screenshot b.jpg", b"B", 2000), ("copy of a.png", b"A", 4000)]:
            p = self.dir / name; p.write_bytes(data); os.utime(p, (t, t))
        (self.dir / "notes.txt").write_text("ignore me")
    def tearDown(self): self.tmp.cleanup()

    def test_orders_by_capture_time_not_name(self):
        kept = [f for f in scan(self.dir) if f.duplicate_of is None]
        self.assertEqual([f.source.name for f in kept],
                         ["Screenshot a.png", "Screenshot b.jpg", "Screenshot c.png"])
        self.assertEqual([f.target_name for f in kept],
                         ["Figure-01.png", "Figure-02.jpg", "Figure-03.png"])

    def test_duplicate_detected_and_copied_once(self):
        figs = scan(self.dir)
        dupes = [f for f in figs if f.duplicate_of is not None]
        self.assertEqual(len(dupes), 1); self.assertEqual(dupes[0].duplicate_of, 1)

    def test_dry_run_writes_nothing(self):
        out = self.dir / "figures"; run(self.dir, out, "Figure", "Figures", apply=False)
        self.assertFalse(out.exists())

    def test_apply_copies_and_originals_untouched(self):
        out = self.dir / "figures"; run(self.dir, out, "Figure", "My Report", apply=True)
        self.assertEqual(sorted(p.name for p in out.iterdir()),
                         ["Figure-01.png", "Figure-02.jpg", "Figure-03.png", "figures.csv",
                          "index.html", "index.md", "index.tex"])
        self.assertTrue((self.dir / "Screenshot a.png").exists())
        index = (out / "index.md").read_text()
        self.assertIn("Figure 1", index); self.assertIn("duplicates skipped", index)

    def test_custom_prefix(self):
        kept = [f for f in scan(self.dir, prefix="Step") if f.duplicate_of is None]
        self.assertEqual(kept[0].target_name, "Step-01.png")

    def test_start_and_width_continue_numbering(self):
        kept = [f for f in scan(self.dir, start=8, width=3) if f.duplicate_of is None]
        self.assertEqual([f.target_name for f in kept],
                         ["Figure-008.png", "Figure-009.jpg", "Figure-010.png"])
        dupes = [f for f in scan(self.dir, start=8, width=3) if f.duplicate_of is not None]
        self.assertEqual(dupes[0].duplicate_of, 8)

    def test_invalid_start_or_width_rejected(self):
        with self.assertRaises(ValueError): scan(self.dir, start=0)
        with self.assertRaises(ValueError): scan(self.dir, width=0)
        with self.assertRaises(ValueError): scan(self.dir, width=7)

    def test_recursive_scans_subfolders_and_skips_output(self):
        sub = self.dir / "week2"; sub.mkdir()
        late = sub / "Screenshot d.png"; late.write_bytes(b"D"); os.utime(late, (5000, 5000))
        kept = [f for f in scan(self.dir, recursive=True) if f.duplicate_of is None]
        self.assertEqual(kept[-1].source_label, "week2/Screenshot d.png")
        self.assertEqual(len(kept), 4)
        # a previous output folder inside the tree is never re-scanned
        out = self.dir / "figures"; run(self.dir, out, "Figure", "F", apply=True, recursive=True)
        again = [f for f in scan(self.dir, recursive=True, exclude=out)
                 if f.duplicate_of is None]
        self.assertEqual(len(again), 4)

    def test_html_index_escapes_and_lists_figures(self):
        out = self.dir / "figures"
        run(self.dir, out, "Figure", "Lab <Figures> & Results", apply=True)
        page = (out / "index.html").read_text()
        self.assertIn("Lab &lt;Figures&gt; &amp; Results", page)
        self.assertIn('<img src="Figure-01.png" alt="Figure 1">', page)
        self.assertIn("Exact duplicates skipped", page)

    def test_refuses_to_overwrite_without_force(self):
        out = self.dir / "figures"
        run(self.dir, out, "Figure", "F", apply=True)
        with self.assertRaises(FileExistsError):
            run(self.dir, out, "Figure", "F", apply=True)
        run(self.dir, out, "Figure", "F", apply=True, force=True)  # explicit: OK

    def test_exclude_glob_skips_drafts(self):
        kept = [f for f in scan(self.dir, exclude_patterns=("*b.jpg",))
                if f.duplicate_of is None]
        self.assertEqual([f.target_name for f in kept],
                         ["Figure-01.png", "Figure-02.png"])

    def test_captions_applied_in_order(self):
        out = self.dir / "figures"
        run(self.dir, out, "Figure", "F", apply=True,
            captions=["Login screen", "Dashboard <home>"])
        index = (out / "index.md").read_text()
        self.assertIn("**Figure 1:** Login screen", index)
        self.assertIn("caption — describe", index)  # third figure: placeholder
        page = (out / "index.html").read_text()
        self.assertIn("Dashboard &lt;home&gt;", page)  # escaped, not raw HTML

    def test_latex_index_has_figure_environments(self):
        out = self.dir / "figures"
        run(self.dir, out, "Figure", "F", apply=True, captions=["A & B_1"])
        tex = (out / "index.tex").read_text()
        self.assertIn(r"\includegraphics[width=0.9\textwidth]{Figure-01.png}", tex)
        self.assertIn(r"\caption{A \& B\_1}", tex)
        self.assertIn(r"\label{fig:1}", tex)

    def test_output_must_differ_from_source(self):
        with self.assertRaises(ValueError):
            run(self.dir, self.dir, "Figure", "F", apply=True)

if __name__ == "__main__":
    unittest.main()
