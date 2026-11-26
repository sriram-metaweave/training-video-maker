# setup_check.py — what this machine has and what it still needs.   python3 setup_check.py [--install] [--json]
# --install (only after the user agrees; it downloads about 360 MB):
#   * a Python venv in MEX_HOME/venv with kokoro-onnx, soundfile, numpy, pillow, pymupdf
#   * the Kokoro voice model files (kokoro-v1.0.onnx 325 MB, voices-v1.0.bin 28 MB) from the kokoro-onnx GitHub release
#   * puppeteer-core in MEX_HOME/recorder (unless the plugin's own node_modules already has it)
# ffmpeg, Node.js 18+ and Google Chrome are not installed by this script; it prints how to get them.
import json, os, platform, shutil, subprocess, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import PLUGIN_ROOT, chrome, home, models_dir, venv_python

MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
MODELS = {"kokoro-v1.0.onnx": 300_000_000, "voices-v1.0.bin": 25_000_000}
PY_PKGS = ["kokoro-onnx", "soundfile", "numpy", "pillow", "pymupdf"]
PUPPETEER = "puppeteer-core@25.18.1"
OS = platform.system()
HOW = {"ffmpeg": {"Darwin": "brew install ffmpeg", "Linux": "sudo apt install ffmpeg", "Windows": "winget install ffmpeg"},
       "node": {"Darwin": "brew install node", "Linux": "install Node 18+ from https://nodejs.org", "Windows": "winget install OpenJS.NodeJS.LTS"},
       "chrome": {"Darwin": "install Google Chrome (or set CHROME_PATH)", "Linux": "install google-chrome or chromium (or set CHROME_PATH)", "Windows": "install Google Chrome"}}

def _run(cmd):
    try: return subprocess.run(cmd, capture_output=True, text=True, timeout=60).stdout.strip()
    except Exception: return ""

def puppeteer_ok():
    for base in (PLUGIN_ROOT, os.path.join(home(), "recorder")):
        if os.path.exists(os.path.join(base, "node_modules", "puppeteer-core", "package.json")): return base
    return None

def status():
    node = _run(["node", "--version"]); nv = int(node.lstrip("v").split(".")[0]) if node.startswith("v") else 0
    vp = venv_python(); ok = lambda mods: os.path.exists(vp) and _run([vp, "-c", f"import {mods}; print('ok')"]) == "ok"
    mdl = all(os.path.exists(os.path.join(models_dir(), f)) and os.path.getsize(os.path.join(models_dir(), f)) > n for f, n in MODELS.items())
    return {"python": sys.version_info >= (3, 9), "ffmpeg": bool(shutil.which("ffmpeg") and shutil.which("ffprobe")), "node": nv >= 18, "chrome": bool(chrome()),
            "voice_env": ok("kokoro_onnx, soundfile, numpy"), "voice_model": mdl, "pdf_and_images": ok("fitz, PIL"), "puppeteer": bool(puppeteer_ok())}

def install():
    h = home()
    if not os.path.exists(venv_python()): subprocess.run([sys.executable, "-m", "venv", os.path.join(h, "venv")], check=True)
    subprocess.run([venv_python(), "-m", "pip", "install", "-q", "--upgrade", "pip"] + [], check=True)
    subprocess.run([venv_python(), "-m", "pip", "install", "-q"] + PY_PKGS, check=True)
    os.makedirs(models_dir(), exist_ok=True)
    for f, n in MODELS.items():
        p = os.path.join(models_dir(), f)
        if os.path.exists(p) and os.path.getsize(p) > n: continue
        print("downloading", f, "..."); urllib.request.urlretrieve(MODEL_URL + f, p + ".part"); os.replace(p + ".part", p)
    if not puppeteer_ok() and shutil.which("npm"):
        r = os.path.join(h, "recorder"); os.makedirs(r, exist_ok=True)
        if not os.path.exists(os.path.join(r, "package.json")): json.dump({"name": "mex-recorder", "private": True, "type": "module"}, open(os.path.join(r, "package.json"), "w"))
        subprocess.run(["npm", "install", "--silent", "--no-fund", "--no-audit", PUPPETEER], cwd=r, check=True)

def main(argv):
    if "--install" in argv: install()
    s = status()
    if "--json" in argv: print(json.dumps(dict(status=s, mex_home=home(), venv_python=venv_python()), indent=1)); return
    print("MEX_HOME:", home())
    for k, ok in s.items():
        fix = ""
        if not ok:
            fix = HOW.get(k, {}).get(OS, "") or ("run: python3 setup_check.py --install  (about 360 MB, ask the user first)" if k in ("voice_env", "voice_model", "puppeteer", "pdf_and_images") else "")
        print(f"  {'OK ' if ok else 'MISSING'}  {k:14s} {fix}")
    print("voice python:", venv_python())
    print("READY" if all(v for k, v in s.items()) else "NOT READY")

if __name__ == "__main__": main(sys.argv[1:])
