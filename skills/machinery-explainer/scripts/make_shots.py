# make_shots.py — timeline.json -> shots.json for record.mjs (one shot per scene).   python3 make_shots.py <project_dir>
import json, os, sys

def shots(tl, project):
    w, h = project.get("size", [1920, 1080])
    return [dict(name=f"{s['id']}_{s['scene']}", page="figure/build.html", query="rec=1", api="fig", scene=s["scene"], view={}, t0=0,
                 t1=(round(s["end"] * 30) - round(s["start"] * 30)) / 30, fps=30, w=w, h=h, ext="jpg") for s in tl["shots"]]

if __name__ == "__main__":
    d = sys.argv[1]; S = shots(json.load(open(os.path.join(d, "timeline.json"))), json.load(open(os.path.join(d, "project.json"))))
    json.dump(S, open(os.path.join(d, "shots.json"), "w"), indent=1); print(len(S), "shots", sum(round(s["t1"] * 30) for s in S), "frames")
