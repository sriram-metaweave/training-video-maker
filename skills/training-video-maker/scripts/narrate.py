# narrate.py — script.json -> audio/line_*.wav, audio/track.wav, timeline.json.   <venv python> narrate.py <project_dir> [--only s03]
# The narration sets the clock: a shot lasts as long as its lines plus pauses (script.json "pauses"; a line's "hold" adds a pause
# after it, where the picture needs time). Shot edges fall on 30 fps frames. A line's "say" is what is spoken (numbers and
# symbols written out), "text" is the caption. Voice: Kokoro-82M (local, free), model files in MEX_HOME/models.
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import models_dir
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro

def main(d):
    S = json.load(open(os.path.join(d, "script.json"))); pz = {**dict(first=1.0, lead=.5, gap=.9, tail=1.1, last=2.5), **S.get("pauses", {})}
    out = os.path.join(d, "audio"); os.makedirs(out, exist_ok=True)
    k = Kokoro(os.path.join(models_dir(), "kokoro-v1.0.onnx"), os.path.join(models_dir(), "voices-v1.0.bin"))
    sr, t, shots, clips = 24000, 0.0, [], []
    for n, s in enumerate(S["shots"]):
        start, lines = t, []; t += pz["first"] if n == 0 else pz["lead"]
        for i, l in enumerate(s["lines"]):
            a, r = k.create(l.get("say", l["text"]).strip(), voice=S.get("voice", "am_fenrir"), speed=S.get("speed", 1.0), lang=S.get("lang", "en-us")); assert r == sr
            sf.write(os.path.join(out, f"line_{s['id']}_{i}.wav"), a, sr, subtype="PCM_16")
            dur = len(a) / sr; lines.append(dict(start=round(t, 4), dur=round(dur, 4), text=l["text"].strip())); clips.append((t, a))
            t += dur + l.get("hold", 0) + (pz["gap"] if i + 1 < len(s["lines"]) else pz["last"] if n + 1 == len(S["shots"]) else pz["tail"])
        t = float(np.ceil(t * 30) / 30)
        shots.append(dict(id=s["id"], title=s["title"], scene=s["scene"], start=round(start, 6), end=round(t, 6), lines=lines))
    track = np.zeros(int(t * sr) + sr // 10, dtype=np.float32)
    for at, a in clips: j = int(at * sr); track[j:j + len(a)] = a
    sf.write(os.path.join(out, "track.wav"), track, sr, subtype="PCM_16")
    json.dump(dict(duration=shots[-1]["end"], shots=shots), open(os.path.join(d, "timeline.json"), "w"), indent=1)
    for s in shots: print(f"{s['id']} {s['scene']:12s} {s['start']:7.2f}  {s['end'] - s['start']:6.2f}s")
    print(f"TOTAL {shots[-1]['end']:.2f}s")

if __name__ == "__main__": main(sys.argv[1])
