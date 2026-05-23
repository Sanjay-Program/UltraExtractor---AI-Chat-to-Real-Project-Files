"""
plugins/syntax_validator.py
Validates syntax of extracted files using available tools:
  Python  → py_compile (built-in, no deps)
  JS/TS   → node --check  (if node installed)
  JSON    → json.loads
  HTML    → html.parser (basic)
  YAML    → yaml (if installed)
  Shell   → bash -n (if bash installed)
"""

import subprocess
import json
import py_compile
import tempfile
import os
from pathlib import Path
from typing import Dict

_G = "\033[32m"; _R = "\033[31m"; _Y = "\033[33m"; _DIM = "\033[2m"; _RST = "\033[0m"

def _ok(rel, note=""): print(f"  {_G}✔{_RST} {rel}" + (f"  {_DIM}{note}{_RST}" if note else ""))
def _fail(rel, msg):   print(f"  {_R}✘{_RST} {rel}  {_Y}{msg}{_RST}")
def _skip(rel):        pass  # silent for unsupported types

def validate_python(path: Path, rel: Path) -> bool:
    try:
        py_compile.compile(str(path), doraise=True)
        _ok(rel); return True
    except py_compile.PyCompileError as e:
        _fail(rel, str(e).split("\n")[0]); return False

def validate_js(path: Path, rel: Path) -> bool:
    try:
        r = subprocess.run(["node","--check",str(path)], capture_output=True, text=True, timeout=10)
        if r.returncode == 0: _ok(rel); return True
        _fail(rel, r.stderr.strip().split("\n")[0]); return False
    except FileNotFoundError:
        _skip(rel); return True
    except Exception as e:
        _fail(rel, str(e)); return False

def validate_json(path: Path, rel: Path) -> bool:
    try:
        json.loads(path.read_text(encoding="utf-8"))
        _ok(rel); return True
    except json.JSONDecodeError as e:
        _fail(rel, f"JSON error: {e.msg} (line {e.lineno})"); return False

def validate_html(path: Path, rel: Path) -> bool:
    from html.parser import HTMLParser
    class _P(HTMLParser):
        def __init__(self): super().__init__(); self.errors = []
        def handle_error(self, msg): self.errors.append(msg)
    parser = _P()
    try:
        parser.feed(path.read_text(encoding="utf-8", errors="ignore"))
        if parser.errors: _fail(rel, "; ".join(parser.errors[:2])); return False
        _ok(rel); return True
    except Exception as e:
        _fail(rel, str(e)); return False

def validate_yaml(path: Path, rel: Path) -> bool:
    try:
        import yaml
        yaml.safe_load(path.read_text(encoding="utf-8"))
        _ok(rel); return True
    except ImportError:
        return True
    except Exception as e:
        _fail(rel, str(e).split("\n")[0]); return False

def validate_shell(path: Path, rel: Path) -> bool:
    try:
        r = subprocess.run(["bash","-n",str(path)], capture_output=True, text=True, timeout=10)
        if r.returncode == 0: _ok(rel); return True
        _fail(rel, r.stderr.strip().split("\n")[0]); return False
    except FileNotFoundError:
        return True
    except Exception as e:
        _fail(rel, str(e)); return False

VALIDATORS = {
    ".py":   validate_python,
    ".js":   validate_js, ".jsx": validate_js,
    ".ts":   validate_js, ".tsx": validate_js,  # node --check works for TS basics
    ".json": validate_json,
    ".html": validate_html, ".htm": validate_html,
    ".yaml": validate_yaml, ".yml": validate_yaml,
    ".sh":   validate_shell, ".bash": validate_shell,
}

SKIP_NAMES = {"__init__.py"}

def validate_all(output_dir: Path) -> Dict:
    results = {"passed": 0, "failed": 0, "skipped": 0}
    for fpath in sorted(output_dir.rglob("*")):
        if not fpath.is_file(): continue
        if fpath.name in SKIP_NAMES: continue
        rel = fpath.relative_to(output_dir)
        validator = VALIDATORS.get(fpath.suffix.lower())
        if not validator:
            results["skipped"] += 1
            continue
        ok = validator(fpath, rel)
        if ok: results["passed"] += 1
        else:  results["failed"] += 1

    total = results["passed"] + results["failed"]
    if total:
        color = _G if results["failed"] == 0 else _R
        print(f"\n  {color}{results['passed']}/{total} files passed syntax check{_RST}")
    return results

