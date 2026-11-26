# pdf_convert.py — turn a PDF manual into searchable pages:  <out>/markdown/<doc_id>/page_NNNN.md + images/page_NNNN.png
#   info     PDF                         pages, pages with a text layer, pages with drawings (free, instant)
#   free     PDF [--pages 1-40,88]       text layer + page images, locally. Cost 0. Text inside drawings is lost,
#                                        but every page image is kept, so drawings can still be looked at one by one.
#   models   [--max-price 1.0]           vision models on OpenRouter with live prices (no key needed)
#   estimate PDF --model ID [--pages]    expected cost of a paid conversion (live price x typical tokens per page)
#   paid     PDF --model ID [--pages] --i-accept-cost USD
#                                        vision conversion via OpenRouter (needs OPENROUTER_API_KEY). Stops if the running
#                                        cost passes the accepted amount.
# Default output: next to the PDF, in "<pdf name>_md/".  Needs PyMuPDF (pip install pymupdf).
import argparse, base64, json, os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import slug

TOK_IN, TOK_OUT = 1800, 900            # typical tokens per page: a 150 dpi page image + prompt / the markdown that comes back
PROMPT = ("Transcribe this manual page to clean markdown. Keep headings, numbered steps, tables (as markdown tables), warnings, part "
          "numbers, values and units exactly. For each drawing, photo or diagram write 'Diagram:' and describe what it shows, "
          "including every callout number, label and dimension visible. Do not add anything that is not on the page.")

def parse_pages(spec, total):
    if not spec: return list(range(1, total + 1))
    out = []
    for part in str(spec).replace(" ", "").split(","):
        if not part: continue
        a, _, b = part.partition("-"); a = int(a); b = int(b) if b else a
        if a < 1 or b > total or a > b: raise ValueError(f"pages {part} outside 1-{total}")
        out += [n for n in range(a, b + 1) if n not in out]
    return out

def estimate(pages, price_in_per_m, price_out_per_m):
    mid = pages * (TOK_IN * price_in_per_m + TOK_OUT * price_out_per_m) / 1e6
    return (round(mid * .6, 6), round(mid, 6), round(mid * 1.6, 6))

def _fitz():
    try:
        import fitz; return fitz
    except ImportError: sys.exit("PyMuPDF is missing: pip install pymupdf  (or run setup_check.py --install)")

def info(pdf):
    fitz = _fitz(); text, draw = 0, []
    with fitz.open(pdf) as d:
        for i, pg in enumerate(d, 1):
            if len(pg.get_text().strip()) >= 3: text += 1
            if pg.get_images() or len(pg.get_drawings()) >= 10: draw.append(i)
        n = d.page_count
    return dict(pages=n, text_pages=text, drawing_pages=draw, size_mb=round(os.path.getsize(pdf) / 1e6, 1))

def _doc_dir(pdf, out):
    out = out or os.path.join(os.path.dirname(os.path.abspath(pdf)), os.path.splitext(os.path.basename(pdf))[0] + "_md")
    d = os.path.join(out, "markdown", slug(os.path.splitext(os.path.basename(pdf))[0])); os.makedirs(os.path.join(d, "images"), exist_ok=True); return d

def _page_md(pdf, n, method, body, model=None):
    head = f"---\nsource: \"{os.path.basename(pdf)}\"\npage: {n}\nextraction_method: {method}\n" + (f"model: {model}\n" if model else "") + f"image: images/page_{n:04d}.png\n---\n\n"
    return head + body.strip() + "\n"

def _meta(d, pdf, method, pages, cost, model=None):
    p = os.path.join(d, "_meta.json")
    try: m = json.load(open(p))
    except (OSError, ValueError): m = dict(filename=os.path.basename(pdf), pages_done=[])
    m.update(extraction_method=method, model=model, cost_usd=round(m.get("cost_usd", 0) + cost, 6))
    m["pages_done"] = sorted(set(m.get("pages_done", [])) | set(pages)); json.dump(m, open(p, "w"), indent=1)

def free(pdf, pages=None, out=None, dpi=150):
    fitz = _fitz(); d = _doc_dir(pdf, out)
    with fitz.open(pdf) as doc:
        pages = pages or list(range(1, doc.page_count + 1))
        for n in pages:
            pg = doc[n - 1]; t = pg.get_text("text")
            body = t if t.strip() else "(no text layer on this page: it is a scan or a drawing. Look at the page image.)"
            open(os.path.join(d, f"page_{n:04d}.md"), "w").write(_page_md(pdf, n, "text_layer", body))
            pg.get_pixmap(dpi=dpi).save(os.path.join(d, "images", f"page_{n:04d}.png"))
    _meta(d, pdf, "text_layer", pages, 0)
    return d

def models(max_price=None):
    r = json.load(urllib.request.urlopen(urllib.request.Request("https://openrouter.ai/api/v1/models", headers={"User-Agent": "pdf-convert"}), timeout=30))
    out = []
    for m in r.get("data", []):
        mods = (m.get("architecture") or {}).get("input_modalities") or []
        if "image" not in mods: continue
        p = m.get("pricing") or {}; pi, po = float(p.get("prompt") or 0) * 1e6, float(p.get("completion") or 0) * 1e6
        if pi <= 0 and po <= 0: continue
        if max_price is not None and pi > max_price: continue
        out.append(dict(id=m["id"], in_per_m=round(pi, 4), out_per_m=round(po, 4), per_100_pages=round(estimate(100, pi, po)[1], 4)))
    return sorted(out, key=lambda x: x["per_100_pages"])

def _price(model):
    for m in models():
        if m["id"] == model: return m["in_per_m"], m["out_per_m"]
    sys.exit(f"model {model} not found among OpenRouter vision models (run: models)")

def paid(pdf, model, accept, pages=None, out=None, workers=6, dpi=150):
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key: sys.exit("OPENROUTER_API_KEY is not set. Ask the user to set it (never print or store it).")
    fitz = _fitz(); pin, pout = _price(model); d = _doc_dir(pdf, out); spent = [0.0]; done = []
    with fitz.open(pdf) as doc:
        pages = pages or list(range(1, doc.page_count + 1)); imgs = {}
        for n in pages:
            p = os.path.join(d, "images", f"page_{n:04d}.png"); doc[n - 1].get_pixmap(dpi=dpi).save(p); imgs[n] = p
    def one(n):
        if spent[0] > accept: return n, "skipped: accepted cost reached"
        b64 = base64.b64encode(open(imgs[n], "rb").read()).decode()
        body = json.dumps(dict(model=model, messages=[dict(role="user", content=[dict(type="text", text=PROMPT), dict(type="image_url", image_url=dict(url="data:image/png;base64," + b64))])])).encode()
        for k in range(3):
            try:
                req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", data=body, headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
                r = json.load(urllib.request.urlopen(req, timeout=180)); u = r.get("usage") or {}
                spent[0] += (u.get("prompt_tokens", TOK_IN) * pin + u.get("completion_tokens", TOK_OUT) * pout) / 1e6
                open(os.path.join(d, f"page_{n:04d}.md"), "w").write(_page_md(pdf, n, "vision", r["choices"][0]["message"]["content"], model)); done.append(n)
                return n, "ok"
            except Exception as e: err = str(e); time.sleep(2 * (k + 1))
        return n, "failed: " + err
    with ThreadPoolExecutor(workers) as ex:
        for n, s in ex.map(one, pages):
            if s != "ok": print(f"page {n}: {s}")
    _meta(d, pdf, "vision", done, spent[0], model)
    print(f"converted {len(done)}/{len(pages)} pages, cost about ${spent[0]:.4f}  ->  {d}"); return d

def main(argv=None):
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
    for c in ("info", "free", "estimate", "paid"):
        p = sp.add_parser(c); p.add_argument("pdf"); p.add_argument("--pages"); p.add_argument("--out")
        if c in ("estimate", "paid"): p.add_argument("--model", required=True)
        if c == "paid": p.add_argument("--i-accept-cost", type=float, dest="accept"); p.add_argument("--workers", type=int, default=6)
    m = sp.add_parser("models"); m.add_argument("--max-price", type=float); m.add_argument("--top", type=int, default=15)
    a = ap.parse_args(argv)
    if a.cmd == "models":
        print(f"{'model':48s} {'$/M in':>8s} {'$/M out':>8s} {'~$ per 100 pages':>17s}   (live prices; they change)")
        for x in models(a.max_price)[:a.top]: print(f"{x['id']:48s} {x['in_per_m']:8.3f} {x['out_per_m']:8.3f} {x['per_100_pages']:17.3f}")
        return
    if a.cmd == "paid" and not a.accept: sys.exit("refusing: run 'estimate' first, show the user the cost, and pass --i-accept-cost <USD> only after they agree")
    if a.cmd == "info": print(json.dumps(info(a.pdf), indent=1)); return
    total = info(a.pdf)["pages"]; pages = parse_pages(a.pages, total)
    if a.cmd == "free": print("free conversion ->", free(a.pdf, pages, a.out)); return
    if a.cmd == "estimate":
        pin, pout = _price(a.model); lo, mid, hi = estimate(len(pages), pin, pout)
        print(f"{len(pages)} pages with {a.model}: about ${mid:.3f} (range ${lo:.3f}-${hi:.3f}); live price ${pin}/M in, ${pout}/M out. Free option: $0 (text layer + page images).")
        return
    paid(a.pdf, a.model, a.accept, pages, a.out, a.workers)

if __name__ == "__main__": main()
