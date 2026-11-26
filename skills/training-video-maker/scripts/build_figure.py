# build_figure.py — figure/figure.html -> figure/build.html: inline the engine (assets/core.js) and timeline.json.
#   python3 build_figure.py <project_dir>
# The engine is the patched one (no hand-drawn wobble: straight lines stay straight).
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ASSETS

def build(project):
    src = open(os.path.join(project, "figure", "figure.html"), encoding="utf-8").read(); tag = '<script src="core.js"></script>'
    assert src.count(tag) == 1, "figure.html needs exactly one " + tag
    assert src.count("/*TIMELINE*/null") == 1, "figure.html needs exactly one /*TIMELINE*/null"
    core = open(os.path.join(ASSETS, "core.js"), encoding="utf-8").read(); assert 'scale="0"' in core, "engine is not the straight-line one"
    tlp = os.path.join(project, "timeline.json"); tl = open(tlp, encoding="utf-8").read() if os.path.exists(tlp) else "null"
    out = os.path.join(project, "figure", "build.html")
    open(out, "w", encoding="utf-8").write(src.replace("/*TIMELINE*/null", tl).replace(tag, "<script>\n" + core + "\n</script>")); return out

if __name__ == "__main__": print("wrote", build(sys.argv[1]))
