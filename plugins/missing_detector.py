"""
plugins/missing_detector.py
Scans Python and JS/TS files for local imports and checks if the
referenced files actually exist in the output directory.
"""

import re
from pathlib import Path
from typing import Set, List, Tuple

_R = "\033[31m"; _G = "\033[32m"; _Y = "\033[33m"; _DIM = "\033[2m"; _RST = "\033[0m"

# Python: from .utils import X  |  from models import X  |  import storage
PY_LOCAL_IMPORT = re.compile(
    r"^\s*(?:from\s+(\.{0,2}[\w.]+)\s+import|import\s+([\w.]+))",
    re.MULTILINE
)
# JS/TS: import x from './utils'  |  require('./config')
JS_LOCAL_IMPORT = re.compile(
    r"""(?:import\s+.*?from\s+|require\s*\(\s*)['"](\.{1,2}/[^'"]+)['"]""",
    re.MULTILINE
)

def _resolve_py(module: str, origin: Path, root: Path) -> List[Path]:
    """Convert a Python module name to possible file paths."""
    candidates = []
    parts = module.lstrip(".").replace(".", "/")
    # check from project root
    candidates.append(root / f"{parts}.py")
    candidates.append(root / parts / "__init__.py")
    # check relative to origin file dir
    rel_root = origin.parent
    candidates.append(rel_root / f"{parts}.py")
    candidates.append(rel_root / parts / "__init__.py")
    # check parent directory (sibling package)
    parent = origin.parent.parent
    candidates.append(parent / f"{parts}.py")
    candidates.append(parent / parts / "__init__.py")
    return candidates

def _resolve_js(imp: str, origin: Path) -> List[Path]:
    """Resolve a JS relative import path to candidate files."""
    base = (origin.parent / imp).resolve()
    candidates = [base]
    for ext in (".js",".ts",".jsx",".tsx",".json"):
        candidates.append(base.parent / (base.name + ext))
    candidates.append(base / "index.js")
    candidates.append(base / "index.ts")
    return candidates

def check_missing_imports(output_dir: Path) -> int:
    missing_total = 0
    all_files: Set[Path] = set(output_dir.rglob("*"))

    for fpath in sorted(output_dir.rglob("*")):
        if not fpath.is_file(): continue
        try: text = fpath.read_text(encoding="utf-8", errors="ignore")
        except: continue

        file_missing: List[Tuple[int,str]] = []
        rel = fpath.relative_to(output_dir)

        if fpath.suffix == ".py":
            for m in PY_LOCAL_IMPORT.finditer(text):
                mod = (m.group(1) or m.group(2) or "").strip()
                if not mod or mod.startswith("."): continue
                # Skip stdlib/third-party (heuristic: no dots in simple names that are common)
                stdlib = {"os","sys","re","json","math","time","datetime","pathlib",
                          "typing","abc","io","enum","uuid","random","hashlib","base64",
                          "urllib","http","logging","threading","subprocess","shutil",
                          "functools","itertools","collections","contextlib","copy","asyncio","socket","struct","signal","multiprocessing","concurrent","dataclasses","types","inspect","traceback","warnings","contextlib","decimal","fractions","statistics","csv","configparser","argparse","unittest","importlib",
                          "pydantic","fastapi","flask","django","requests","bs4",
                          "playwright","uvicorn","sqlalchemy","celery","redis",
                          "numpy","pandas","matplotlib","torch","tensorflow"}
                root_mod = mod.split(".")[0]
                if root_mod in stdlib: continue
                candidates = _resolve_py(mod, fpath, output_dir)
                found = any(c in all_files or c.exists() for c in candidates)
                if not found:
                    lineno = text[:m.start()].count("\n") + 1
                    file_missing.append((lineno, mod))

        elif fpath.suffix in (".js",".ts",".jsx",".tsx"):
            for m in JS_LOCAL_IMPORT.finditer(text):
                imp = m.group(1)
                candidates = _resolve_js(imp, fpath)
                found = any(c in all_files or c.exists() for c in candidates)
                if not found:
                    lineno = text[:m.start()].count("\n") + 1
                    file_missing.append((lineno, imp))

        if file_missing:
            print(f"  {_Y}⚠  {rel}{_RST}")
            for lineno, ref in file_missing:
                print(f"     line {lineno}: {_R}{ref}{_RST}  (not found in output)")
            missing_total += len(file_missing)

    if missing_total == 0:
        print(f"  {_G}✔ No missing local imports detected{_RST}")
    else:
        print(f"\n  {_Y}{missing_total} missing import(s) — these files may need to be extracted from the chat{_RST}")
    return missing_total
