# assemble.py — recorded frames + narration + captions -> out/<slug>.mp4, .srt, chapters.txt   (python3 assemble.py <project_dir>)
# Short dissolves where a shot changes, a numbered chapter chip at each new title, captions at the bottom (kept clear by the
# figure), loudness normalised to -16 LUFS. Needs ffmpeg, Pillow.
import functools, json, os, subprocess, sys, textwrap
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageDraw, ImageFont

D = os.path.abspath(sys.argv[1]) if __name__ == "__main__" else None
FPS, FADE = 30, 9
INK, CREAM, GOLD = (35, 30, 22), (255, 244, 214), (244, 184, 41)
FONTS = ["/System/Library/Fonts/Helvetica.ttc", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "C:/Windows/Fonts/arial.ttf"]
MONOS = ["/System/Library/Fonts/Menlo.ttc", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", "C:/Windows/Fonts/consolab.ttf"]
first = lambda c: next((p for p in c if os.path.exists(p)), None)
@functools.lru_cache(None)
def font(kind, size): p = first(FONTS if kind == "sans" else MONOS); return ImageFont.truetype(p, size, index=1 if (p or "").endswith("Menlo.ttc") else 0) if p else ImageFont.load_default()
ease = lambda u: (lambda x: x * x * (3 - 2 * x))(max(0.0, min(1.0, u)))
alpha = lambda t, a, b, d=.25: ease(min((t - a) / d, (b - t) / d)) if a <= t < b else 0.0

def setup(d):
    global T, SHOTS, CAPS, CHAPS, N, W, H, DIR
    DIR = d; T = json.load(open(os.path.join(d, "timeline.json"))); SHOTS = T["shots"]; W, H = json.load(open(os.path.join(d, "project.json"))).get("size", [1920, 1080])
    L = [l for s in SHOTS for l in s["lines"]]
    CAPS = [dict(start=l["start"], text=l["text"], end=min(l["start"] + l["dur"] + .9, (L[i + 1]["start"] if i + 1 < len(L) else T["duration"]) - .1)) for i, l in enumerate(L)]
    CHAPS = []
    for s in SHOTS:
        if CHAPS and CHAPS[-1]["title"] == s["title"]: CHAPS[-1]["end"] = s["end"]
        else: CHAPS.append(dict(title=s["title"], start=s["start"], end=s["end"]))
    N = [(round(s["start"] * FPS), round(s["end"] * FPS)) for s in SHOTS]

@functools.lru_cache(128)
def caption_img(text):
    f = font("sans", 46 if W > H else 50); width = 78 if W > H else 34; lines = textwrap.wrap(text, width if len(text) <= width else max(width // 2, len(text) // 2 + 6)); lh = 58
    d = ImageDraw.Draw(Image.new("RGBA", (8, 8))); w = int(max(d.textlength(x, font=f) for x in lines)) + 72; h = lh * len(lines) + 30
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle((0, 0, w - 1, h - 1), 22, fill=INK + (225,))
    for i, x in enumerate(lines): d.text((w / 2, 15 + lh * i + lh / 2), x, font=f, fill=(255, 252, 244), anchor="mm")
    return im
@functools.lru_cache(32)
def chip_img(n, title):
    f = font("mono", 30); w = int(ImageDraw.Draw(Image.new("RGBA", (8, 8))).textlength(title, font=f)) + 130; im = Image.new("RGBA", (w, 64), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((1, 1, w - 2, 62), 31, fill=CREAM + (255,), outline=INK, width=3); d.ellipse((8, 8, 56, 56), fill=GOLD, outline=INK, width=3)
    d.text((32, 32), str(n), font=f, fill=INK, anchor="mm"); d.text((76, 32), title, font=f, fill=INK, anchor="lm"); return im
def paste(img, over, xy, a):
    if a < 1: over = over.copy(); over.putalpha(over.getchannel("A").point(lambda v: int(v * a)))
    img.paste(over, (int(xy[0]), int(xy[1])), over)
def load(j, i): return Image.open(os.path.join(DIR, "rec", f"{SHOTS[j]['id']}_{SHOTS[j]['scene']}", f"{i:05d}.jpg")).convert("RGB")
def compose(k):
    t = k / FPS; j = next(i for i, (a, b) in enumerate(N) if a <= k < b); i = k - N[j][0]; img = load(j, i)
    if j and i < FADE: img = Image.blend(load(j - 1, N[j - 1][1] - N[j - 1][0] - 1), img, ease((i + 1) / (FADE + 1)))
    for m, b in enumerate(CHAPS):
        a = alpha(t, b["start"] + .2, min(b["end"], b["start"] + 4.5), .35)
        if a > 0: paste(img, chip_img(m + 1, b["title"]), (56 - 40 * (1 - a), 48), a)
    for c in CAPS:
        a = alpha(t, c["start"], c["end"], .18)
        if a > 0: im = caption_img(c["text"]); paste(img, im, ((W - im.width) / 2, H - 46 - im.height), a)
    edge = min(1, (t + .02) / .5, (T["duration"] - t) / .8)
    return (img if edge >= 1 else Image.blend(Image.new("RGB", (W, H), (236, 233, 225)), img, ease(edge))).tobytes()
def _init(d): setup(d)

def main(d):
    setup(d); name = os.path.basename(d); out = os.path.join(d, "out", name + ".mp4"); os.makedirs(os.path.dirname(out), exist_ok=True)
    for j in range(len(SHOTS)): load(j, N[j][1] - N[j][0] - 1)                 # every shot recorded to its last frame
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", os.path.join(d, "audio", "track.wav"),
        "-map", "0:v", "-map", "1:a", "-t", str(T["duration"]), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-c:v", "libx264", "-preset", "medium",
        "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    with ProcessPoolExecutor(min(8, os.cpu_count() or 4), initializer=_init, initargs=(d,)) as ex:
        for buf in ex.map(compose, range(N[-1][1]), chunksize=8): ff.stdin.write(buf)
    ff.stdin.close(); assert ff.wait() == 0
    ts = lambda s: f"{int(s)//3600:02d}:{int(s)//60%60:02d}:{int(s)%60:02d},{int(s%1*1000):03d}"
    open(os.path.join(d, "out", name + ".srt"), "w").write("\n".join(f"{i+1}\n{ts(c['start'])} --> {ts(c['end'])}\n{c['text']}\n" for i, c in enumerate(CAPS)))
    up = lambda s: int(-(-s // 1)); open(os.path.join(d, "out", "chapters.txt"), "w").write("\n".join(f"{up(c['start'])//60}:{up(c['start'])%60:02d} {c['title']}" for c in CHAPS) + "\n")
    r = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration", "-of", "json", out], capture_output=True, text=True, check=True).stdout)
    v = next(x for x in r["streams"] if x["codec_type"] == "video")
    assert (v["width"], v["height"]) == (W, H) and any(x["codec_type"] == "audio" for x in r["streams"]) and abs(float(r["format"]["duration"]) - T["duration"]) < .15, r
    print("VIDEO", out, r["format"]["duration"], "s")

if __name__ == "__main__": main(D)
