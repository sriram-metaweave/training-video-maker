# new_project.py — start a video project folder.   python3 new_project.py <videos_root> "<slug or title>" "<Video title>"
# Creates <videos_root>/<slug>/ with project.json, script.json (skeleton), PLAN.md, figure/figure.html (toolkit + demo scene)
# and tests/figure.test.mjs (generic checks; add the machine's own sequence checks there).
import json, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ASSETS, slug

PLAN = """# {title}

Sources (every fact on screen or in the narration is listed in script.json "facts" with its source):
- (manual / document / URL, with page numbers)

Gaps and conflicts found in the sources (say how the video handles each; never invent):
-

Decisions agreed with the user: format, length, voice, brand names, audience.

## Status
-
"""

def create(root, name, title):
    d = os.path.join(root, slug(name))
    if os.path.exists(d): raise FileExistsError(d)
    for sub in ("figure", "tests", "audio", "out"): os.makedirs(os.path.join(d, sub))
    json.dump(dict(title=title, size=[1920, 1080], banned_words=[], audience="", sources=[]), open(os.path.join(d, "project.json"), "w"), indent=1)
    json.dump(dict(voice="am_fenrir", speed=1.0, pauses=dict(first=1.0, lead=.5, gap=.9, tail=1.1, last=2.5), facts=[],
                   shots=[dict(id="s01", title=title, scene="intro", lines=[dict(text="First sentence of the narration."), dict(text="Second sentence: the demo lid lifts here.")])]),
              open(os.path.join(d, "script.json"), "w"), indent=1)
    open(os.path.join(d, "PLAN.md"), "w").write(PLAN.format(title=title))
    open(os.path.join(d, "figure", "figure.html"), "w").write(open(os.path.join(ASSETS, "figure_template.html")).read().replace("__TITLE__", title))
    shutil.copy(os.path.join(ASSETS, "figure.test.mjs"), os.path.join(d, "tests", "figure.test.mjs"))
    return d

if __name__ == "__main__": print(create(*sys.argv[1:4]))
