# python3 -m unittest discover -s tests   (run in the plugin root; needs PyMuPDF for the PDF tests)
import json, os, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "skills", "training-video-maker", "scripts"); sys.path.insert(0, SCRIPTS)
import find_manuals, pdf_convert, check_script, new_project, make_shots

def write(p, s=""):
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write(s); return p

def make_pdf(path, pages):
    import fitz
    d = fitz.open()
    for t in pages:
        pg = d.new_page(); pg.insert_text((72, 72), t)
        if "DRAWING" in t:
            for k in range(12): pg.draw_line((100, 200 + 10*k), (400, 200 + 10*k))
    d.save(path); return path

class FindManuals(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        doc = os.path.join(self.root, "Marine", "Bwts_parts", "markdown", "bwts_part02")
        write(os.path.join(doc, "page_0145.md"), "5 Filter\nThis section covers the instructions for filter service.")
        write(os.path.join(doc, "page_0146.md"), "Exploded view")
        write(os.path.join(doc, "images", "page_0145.png"), "png")
        write(os.path.join(self.root, "Other", "notes.md"), "filter filter filter")          # a lone .md file is not a manual
        make_pdf(os.path.join(self.root, "Marine", "Purifier-Manual.pdf"), ["Separator bowl", "DRAWING of the bowl"])
        make_pdf(os.path.join(self.root, "Marine", "Bwts.pdf"), ["x"])

    def test_markdown_manual_is_found_and_ranked_by_page_hits(self):
        r = find_manuals.find(["filter service", "filter"], [self.root])
        md = [x for x in r if x["kind"] == "markdown"]
        self.assertEqual(len(md), 1); self.assertTrue(md[0]["path"].endswith("bwts_part02")); self.assertEqual(md[0]["pages"], 2)
        self.assertEqual(md[0]["hit_pages"][:1], [145]); self.assertTrue(md[0]["has_images"])
        self.assertEqual(r[0]["kind"], "markdown")                                   # markdown first

    def test_pdf_found_by_name_and_flagged_when_already_converted(self):
        r = find_manuals.find(["purifier"], [self.root])
        pdf = [x for x in r if x["kind"] == "pdf"]
        self.assertTrue(any(x["path"].endswith("Purifier-Manual.pdf") and x["pages"] == 2 for x in pdf))
        b = find_manuals.find(["bwts"], [self.root]); self.assertTrue(any(x["kind"] == "pdf" and x["converted"] for x in b))

    def test_nothing_found_returns_empty(self):
        self.assertEqual(find_manuals.find(["lifeboat davit"], [self.root]), [])

    def test_default_roots_include_saved_roots(self):
        home = tempfile.mkdtemp(); os.environ["MEX_HOME"] = home
        try:
            find_manuals.remember(self.root); self.assertIn(os.path.realpath(self.root), [os.path.realpath(x) for x in find_manuals.default_roots()])
        finally: del os.environ["MEX_HOME"]

class PdfConvert(unittest.TestCase):
    def test_page_ranges(self):
        self.assertEqual(pdf_convert.parse_pages("1-3,7, 9-9", 20), [1, 2, 3, 7, 9])
        self.assertEqual(pdf_convert.parse_pages(None, 3), [1, 2, 3])
        with self.assertRaises(ValueError): pdf_convert.parse_pages("5-30", 20)

    def test_estimate_scales_with_pages_and_price(self):
        lo, mid, hi = pdf_convert.estimate(100, 0.10, 0.40)
        self.assertLess(lo, mid); self.assertLess(mid, hi); self.assertAlmostEqual(pdf_convert.estimate(200, 0.10, 0.40)[1], 2 * mid, places=6)
        self.assertEqual(pdf_convert.estimate(100, 0, 0), (0.0, 0.0, 0.0))

    def test_info_counts_pages_with_drawings(self):
        p = make_pdf(os.path.join(tempfile.mkdtemp(), "m.pdf"), ["text only", "DRAWING here", "more text"])
        i = pdf_convert.info(p); self.assertEqual(i["pages"], 3); self.assertEqual(i["drawing_pages"], [2]); self.assertEqual(i["text_pages"], 3)

    def test_free_conversion_writes_the_searchable_layout(self):
        p = make_pdf(os.path.join(tempfile.mkdtemp(), "Air Compressor.pdf"), ["Valve overhaul steps", "DRAWING", "Spare parts"])
        doc = pdf_convert.free(p, pages=[1, 2])
        self.assertTrue(doc.endswith(os.path.join("markdown", "air_compressor")))
        md = open(os.path.join(doc, "page_0001.md")).read(); self.assertIn("Valve overhaul steps", md); self.assertIn("extraction_method: text_layer", md)
        self.assertTrue(os.path.getsize(os.path.join(doc, "images", "page_0002.png")) > 1000)
        self.assertFalse(os.path.exists(os.path.join(doc, "page_0003.md")))
        self.assertEqual(json.load(open(os.path.join(doc, "_meta.json")))["cost_usd"], 0)
        r = find_manuals.find(["valve overhaul"], [os.path.dirname(p)]); self.assertEqual(r[0]["kind"], "markdown")

    def test_paid_needs_explicit_consent(self):
        with self.assertRaises(SystemExit): pdf_convert.main(["paid", "x.pdf", "--model", "m"])

class CheckScript(unittest.TestCase):
    def proj(self, lines, facts=(), banned=("acme",)):
        d = tempfile.mkdtemp()
        write(os.path.join(d, "project.json"), json.dumps({"title": "T", "banned_words": list(banned)}))
        write(os.path.join(d, "script.json"), json.dumps({"voice": "am_fenrir", "facts": list(facts),
            "shots": [{"id": "s01", "title": "A", "scene": "intro", "lines": [{"text": t} for t in lines]}]}))
        return d

    def test_clean_script_passes(self):
        self.assertEqual(check_script.check(self.proj(["Lift 220 kilograms smoothly."], [{"value": "220", "source": "P2-145"}])), [])

    def test_unsourced_number_banned_word_and_long_caption_fail(self):
        p = check_script.check(self.proj(["Torque to 45 Nm.", "The ACME unit.", "x" * 160]))
        self.assertTrue(any("45" in x for x in p)); self.assertTrue(any("acme" in x.lower() for x in p)); self.assertTrue(any("long" in x for x in p))

    def test_fact_without_source_fails(self):
        self.assertTrue(any("source" in x for x in check_script.check(self.proj(["Use 15 bar."], [{"value": "15"}]))))

class Scaffold(unittest.TestCase):
    def test_new_project_and_shot_list(self):
        root = tempfile.mkdtemp(); d = new_project.create(root, "Lifeboat Launching!", "Lifeboat launching")
        self.assertTrue(d.endswith("lifeboat_launching"))
        for f in ("project.json", "script.json", "PLAN.md", "figure/figure.html", "tests/figure.test.mjs"): self.assertTrue(os.path.exists(os.path.join(d, f)), f)
        self.assertIn("/*TIMELINE*/null", open(os.path.join(d, "figure", "figure.html")).read())
        with self.assertRaises(FileExistsError): new_project.create(root, "lifeboat launching", "x")
        tl = {"duration": 10.0, "shots": [{"id": "s01", "scene": "intro", "start": 0, "end": 4.2}, {"id": "s02", "scene": "lower", "start": 4.2, "end": 10.0}]}
        s = make_shots.shots(tl, {"size": [1920, 1080]})
        self.assertEqual([round(x["t1"] * 30) for x in s], [126, 174]); self.assertEqual(s[0]["page"], "figure/build.html"); self.assertEqual(s[1]["name"], "s02_lower")

if __name__ == "__main__": unittest.main()
