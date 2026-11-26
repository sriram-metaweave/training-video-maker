# common.py — shared paths for the training-video-maker scripts.
# MEX_HOME holds what must survive plugin updates: the voice venv and models, saved manual folders.
# The skill passes MEX_HOME=${CLAUDE_PLUGIN_DATA}; without it, ~/.training-video-maker is used.
import json, os, platform, re, shutil

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN_ROOT = os.path.dirname(os.path.dirname(SKILL_DIR))
ASSETS = os.path.join(SKILL_DIR, "assets")

def home():
    h = os.environ.get("MEX_HOME") or os.path.join(os.path.expanduser("~"), ".training-video-maker")
    os.makedirs(h, exist_ok=True); return h

def config_path(): return os.path.join(home(), "config.json")
def load_config():
    try: return json.load(open(config_path()))
    except (OSError, ValueError): return {}
def save_config(c): json.dump(c, open(config_path(), "w"), indent=1)

def venv_python():
    d = os.path.join(home(), "venv")
    return os.path.join(d, "Scripts", "python.exe") if platform.system() == "Windows" else os.path.join(d, "bin", "python")

def models_dir(): return os.path.join(home(), "models")

def chrome():
    """Path to an installed Chrome or Chromium (CHROME_PATH wins)."""
    if os.environ.get("CHROME_PATH"): return os.environ["CHROME_PATH"]
    for p in ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Chromium.app/Contents/MacOS/Chromium",
              r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"]:
        if os.path.exists(p): return p
    for n in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome"):
        if shutil.which(n): return shutil.which(n)
    return None

def slug(s): return re.sub(r"_+", "_", re.sub(r"[^a-z0-9]+", "_", s.lower())).strip("_")
