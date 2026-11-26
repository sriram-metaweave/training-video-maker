# check_script.py — check a project's script.json before narrating.   python3 check_script.py <project_dir>
# Every number spoken or shown must be in "facts" with a source; banned words (project.json) must not appear;
# captions must fit two lines; scene names must be unique.
import json, os, re, sys

def check(project):
    P = json.load(open(os.path.join(project, "project.json"))); S = json.load(open(os.path.join(project, "script.json")))
    problems, facts = [], {}
    for f in S.get("facts", []):
        v = str(f.get("value", "")).strip()
        if not f.get("source"): problems.append(f"fact {v!r} has no source (manual page, document or URL)")
        facts[v] = f
    banned = [w.lower() for w in P.get("banned_words", []) if w.strip()]
    scenes = [s.get("scene") for s in S.get("shots", [])]
    for d in {x for x in scenes if scenes.count(x) > 1}: problems.append(f"scene {d!r} is used by more than one shot")
    for s in S.get("shots", []):
        if not s.get("lines"): problems.append(f"{s.get('id')}: no lines")
        blob = json.dumps(s).lower()
        for w in banned:
            if re.search(r"\b" + re.escape(w) + r"\b", blob): problems.append(f"{s.get('id')}: banned word {w!r}")
        for l in s.get("lines", []):
            t = l.get("text", "")
            if len(t) > 150: problems.append(f"{s.get('id')}: caption too long ({len(t)} chars, max 150): {t[:40]}...")
            for n in re.findall(r"\d+(?:[.,]\d+)?", t):
                if n not in facts: problems.append(f"{s.get('id')}: number {n} has no entry in facts: {t[:60]}")
    return problems

if __name__ == "__main__":
    p = check(sys.argv[1])
    print("\n".join(p) if p else "script OK"); sys.exit(1 if p else 0)
