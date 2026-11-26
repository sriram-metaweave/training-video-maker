# find_manuals.py — find manuals for a topic: converted (markdown) manuals first, then PDFs.
#   python3 find_manuals.py "purifier" "separator" [--root DIR ...] [--json] [--remember DIR]
# A converted manual is a folder of page_NNNN.md files (optionally with images/page_NNNN.png), as written by
# pdf_convert.py, e.g.  <anything>/markdown/<doc_id>/page_0145.md.  Its pages are grepped for the keywords.
# A PDF matches on its file name (and, with --deep, on the text of its first pages).
import argparse, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_config, save_config, slug

SKIP = {".git", "node_modules", ".venv", "venv", "__pycache__", "Library", ".Trash", "Applications", ".cache"}
PAGE = re.compile(r"^page_(\d{3,5})\.md$")

def default_roots():
    h = os.path.expanduser("~"); c = load_config().get("manual_roots", [])
    cand = c + [os.getcwd()] + [os.path.join(h, d) for d in ("Manuals", "manuals", "Documents", "Downloads", "Desktop", "Dropbox", "OneDrive", "Google Drive")]
    out = []
    for p in cand:
        if os.path.isdir(p) and os.path.realpath(p) not in [os.path.realpath(x) for x in out]: out.append(p)
    return out

def remember(root):
    c = load_config(); r = c.setdefault("manual_roots", [])
    if os.path.abspath(root) not in r: r.append(os.path.abspath(root)); save_config(c)

def _words(keywords): return [k.lower() for k in keywords if k.strip()]

def _walk(roots, max_depth):
    seen = set()
    for root in roots:
        root = os.path.abspath(root); base = root.count(os.sep)
        for d, dirs, files in os.walk(root):
            rd = os.path.realpath(d)
            if rd in seen: dirs[:] = []; continue
            seen.add(rd)
            dirs[:] = [x for x in dirs if x not in SKIP and not x.startswith(".")]
            if d.count(os.sep) - base >= max_depth: dirs[:] = []
            yield d, dirs, files

def find(keywords, roots=None, max_depth=7, deep=False):
    words = _words(keywords); roots = roots or default_roots(); md, pdfs, converted = [], [], set()
    if not words: return []
    for d, dirs, files in _walk(roots, max_depth):
        pages = sorted(int(m.group(1)) for f in files if (m := PAGE.match(f)))
        if pages:
            dirs[:] = [x for x in dirs if x != "images"]
            hits = []
            for n in pages:
                try: t = open(os.path.join(d, f"page_{n:04d}.md"), errors="replace").read().lower()
                except OSError: continue
                s = sum(t.count(w) for w in words)
                if s: hits.append((s, n))
            name = os.path.basename(d).lower(); parent = os.path.basename(os.path.dirname(os.path.dirname(d))).lower()
            name_hit = any(w in name or w in parent for w in words)
            converted.add(slug(os.path.basename(d))); converted.add(slug(re.sub(r"_part\d+$", "", os.path.basename(d))))
            if hits or name_hit:
                hits.sort(key=lambda x: (-x[0], x[1]))
                md.append(dict(kind="markdown", path=d, name=os.path.basename(d), pages=len(pages), hit_pages=[n for _, n in hits][:40],
                               has_images=os.path.isdir(os.path.join(d, "images")), score=len(hits) + (20 if name_hit else 0)))
        for f in files:
            if not f.lower().endswith(".pdf"): continue
            low = f.lower(); s = sum(3 for w in words if w in low)
            if deep and not s: s = _pdf_text_hits(os.path.join(d, f), words)
            if s: pdfs.append(dict(kind="pdf", path=os.path.join(d, f), name=f, pages=_pdf_pages(os.path.join(d, f)), score=s))
    for p in pdfs: p["converted"] = slug(os.path.splitext(p["name"])[0]) in converted
    return sorted(md, key=lambda x: -x["score"]) + sorted(pdfs, key=lambda x: (-x["score"], x["name"]))

def _pdf_pages(p):
    try:
        import fitz
        with fitz.open(p) as d: return d.page_count
    except Exception: return None

def _pdf_text_hits(p, words, first=6):
    try:
        import fitz
        with fitz.open(p) as d: t = " ".join(d[i].get_text() for i in range(min(first, d.page_count))).lower()
        return sum(t.count(w) for w in words)
    except Exception: return 0

def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("keywords", nargs="*"); ap.add_argument("--root", action="append")
    ap.add_argument("--json", action="store_true"); ap.add_argument("--deep", action="store_true"); ap.add_argument("--remember")
    ap.add_argument("--max-depth", type=int, default=7); a = ap.parse_args(argv)
    if a.remember: remember(a.remember); print("saved manual folder:", os.path.abspath(a.remember))
    if not a.keywords: return
    roots = a.root or default_roots(); r = find(a.keywords, roots, a.max_depth, a.deep)
    if a.json: print(json.dumps(dict(roots=roots, results=r), indent=1)); return
    print("searched:", ", ".join(roots))
    if not r: print("nothing found"); return
    for x in r[:25]:
        if x["kind"] == "markdown": print(f"MARKDOWN  {x['path']}  ({x['pages']} pages, images: {'yes' if x['has_images'] else 'no'})  pages with hits: {x['hit_pages'][:15]}")
        else: print(f"PDF       {x['path']}  ({x['pages']} pages){'  [already converted]' if x['converted'] else ''}")

if __name__ == "__main__": main()
