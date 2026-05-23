"""
plugins/git_integration.py
Initialises a git repo in the output directory, creates a .gitignore,
and makes an initial commit.
"""

import subprocess
import shutil
from pathlib import Path

_G = "\033[32m"; _Y = "\033[33m"; _R = "\033[31m"; _DIM = "\033[2m"; _RST = "\033[0m"

GITIGNORE = """\
# Python
__pycache__/
*.pyc
*.pyo
.venv/
venv/
env/
*.egg-info/
dist/
build/
.pytest_cache/

# Node
node_modules/
.next/
dist/
.env.local
.env.*.local

# General
.DS_Store
.env
*.log
*.tmp
.idea/
.vscode/
*.sqlite3
scraped_data/
"""

def _run(cmd, cwd):
    try:
        r = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, timeout=30)
        return r.returncode == 0, r.stdout.strip(), r.stderr.strip()
    except FileNotFoundError:
        return False, "", "git not found"
    except Exception as e:
        return False, "", str(e)

def git_init_commit(output_dir: Path):
    if not shutil.which("git"):
        print(f"  {_Y}⚠ git not installed — skipping{_RST}")
        return

    # Write .gitignore
    gi = output_dir / ".gitignore"
    if not gi.exists():
        gi.write_text(GITIGNORE, encoding="utf-8")
        print(f"  {_G}✔{_RST} Created .gitignore")

    git_dir = output_dir / ".git"
    if git_dir.exists():
        print(f"  {_Y}ℹ  git repo already exists — adding new files{_RST}")
    else:
        ok, _, err = _run(["git","init"], output_dir)
        if ok: print(f"  {_G}✔{_RST} git init")
        else:  print(f"  {_R}✘ git init failed: {err}{_RST}"); return

    # Stage all
    ok, _, err = _run(["git","add","-A"], output_dir)
    if not ok: print(f"  {_R}✘ git add failed: {err}{_RST}"); return
    print(f"  {_G}✔{_RST} git add -A")

    # Commit
    ok, out, err = _run(
        ["git","commit","--allow-empty","-m","Initial commit — extracted from AI chat"],
        output_dir
    )
    if ok:
        lines = out.splitlines()
        summary = lines[0] if lines else "committed"
        print(f"  {_G}✔{_RST} git commit  ({summary})")
    else:
        # might fail if nothing to commit
        if "nothing to commit" in err.lower() or "nothing to commit" in out.lower():
            print(f"  {_Y}ℹ  nothing new to commit{_RST}")
        else:
            print(f"  {_R}✘ git commit failed: {err}{_RST}")
