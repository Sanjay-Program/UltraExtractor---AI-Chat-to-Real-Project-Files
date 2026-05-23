"""
plugins/project_detector.py
Detects the project type from extracted files and reports a summary
with setup instructions.
"""

from pathlib import Path
from typing import Optional, Dict, List

_B = "\033[1m"; _C = "\033[36m"; _G = "\033[32m"; _DIM = "\033[2m"; _RST = "\033[0m"

# (label, required files/dirs, optional markers)
FRAMEWORKS = [
    ("Django",        ["manage.py"],              ["settings.py","urls.py","wsgi.py"]),
    ("FastAPI",       ["main.py"],                ["fastapi","uvicorn","from fastapi"]),
    ("Flask",         ["app.py"],                 ["from flask","Flask(__name__)"]),
    ("Express.js",    ["app.js","index.js"],       ["express","require('express')"]),
    ("Next.js",       ["next.config.js","pages/"], ["next","react"]),
    ("React",         ["src/App.jsx","src/App.tsx","src/App.js"], ["react","ReactDOM"]),
    ("Vue.js",        ["src/App.vue","vue.config.js"], ["vue"]),
    ("Svelte",        ["src/App.svelte"],          ["svelte"]),
    ("Angular",       ["angular.json"],            ["@angular","ng serve"]),
    ("Spring Boot",   ["pom.xml"],                 ["@SpringBootApplication","spring"]),
    ("Laravel",       ["artisan"],                 ["laravel","Illuminate"]),
    ("Rails",         ["config/routes.rb"],        ["Rails.application","ActiveRecord"]),
    ("Rust (Cargo)",  ["Cargo.toml"],              []),
    ("Go Module",     ["go.mod"],                  []),
    ("Docker",        ["Dockerfile","docker-compose.yml"], []),
]

LANG_DETECTORS = [
    ("Python",     [".py"]),
    ("JavaScript", [".js",".mjs"]),
    ("TypeScript", [".ts",".tsx"]),
    ("HTML/CSS",   [".html",".css"]),
    ("Go",         [".go"]),
    ("Rust",       [".rs"]),
    ("Java",       [".java"]),
    ("Ruby",       [".rb"]),
    ("PHP",        [".php"]),
    ("Shell",      [".sh"]),
]

def _all_text(output_dir: Path) -> str:
    texts = []
    for f in output_dir.rglob("*"):
        if f.is_file() and f.suffix in (".py",".js",".ts",".html",".go",".rs",".java",".rb"):
            try: texts.append(f.read_text(encoding="utf-8", errors="ignore")[:500])
            except: pass
    return "\n".join(texts)

def _check_files(output_dir: Path, required: List[str]) -> bool:
    for r in required:
        candidates = list(output_dir.rglob(r.replace("/","*/*")))
        if not candidates:
            # also check if r is a substring of any file path
            found = any(r in str(f.relative_to(output_dir)) for f in output_dir.rglob("*"))
            if not found: return False
    return True

def detect_framework(output_dir: Path) -> Optional[str]:
    text = _all_text(output_dir)
    for name, required, markers in FRAMEWORKS:
        files_ok = _check_files(output_dir, required) if required else True
        markers_ok = any(m.lower() in text.lower() for m in markers) if markers else True
        if files_ok and markers_ok:
            return name
    return None

def detect_languages(output_dir: Path) -> List[str]:
    ext_counts: Dict[str,int] = {}
    for f in output_dir.rglob("*"):
        if f.is_file():
            ext_counts[f.suffix.lower()] = ext_counts.get(f.suffix.lower(), 0) + 1
    langs = []
    for lang, exts in LANG_DETECTORS:
        if any(ext_counts.get(e, 0) > 0 for e in exts):
            langs.append(lang)
    return langs

def detect_and_report(output_dir: Path):
    framework = detect_framework(output_dir)
    langs     = detect_languages(output_dir)

    print(f"  {_C}Languages :{_RST} {', '.join(langs) if langs else 'Unknown'}")
    print(f"  {_C}Framework :{_RST} {_B}{framework or 'Not detected'}{_RST}")

    # Count files
    files = list(output_dir.rglob("*"))
    py_files = [f for f in files if f.suffix == ".py"]
    js_files = [f for f in files if f.suffix in (".js",".ts",".jsx",".tsx")]
    total_lines = 0
    for f in files:
        if f.is_file():
            try: total_lines += len(f.read_text(encoding="utf-8",errors="ignore").splitlines())
            except: pass

    print(f"  {_C}Files     :{_RST} {len([f for f in files if f.is_file()])} total  ({len(py_files)} .py, {len(js_files)} .js/ts)")
    print(f"  {_C}Lines     :{_RST} ~{total_lines:,}")

    # Setup hints
    if framework:
        hints = {
            "Django":    ["pip install -r requirements.txt", "python manage.py migrate", "python manage.py runserver"],
            "FastAPI":   ["pip install -r requirements.txt", "uvicorn main:app --reload"],
            "Flask":     ["pip install -r requirements.txt", "python app.py"],
            "Express.js":["npm install", "node app.js"],
            "Next.js":   ["npm install", "npm run dev"],
            "React":     ["npm install", "npm start"],
            "Vue.js":    ["npm install", "npm run dev"],
        }
        cmds = hints.get(framework, [])
        if cmds:
            print(f"\n  {_B}Quick start ({framework}):{_RST}")
            for cmd in cmds: print(f"    $ {_DIM}{cmd}{_RST}")
