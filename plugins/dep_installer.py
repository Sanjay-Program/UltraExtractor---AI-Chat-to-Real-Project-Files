"""
plugins/dep_installer.py
Finds requirements.txt / package.json / Cargo.toml / go.mod
and offers to run the appropriate install command.
"""

import subprocess
import sys
from pathlib import Path

_B = "\033[1m"; _G = "\033[32m"; _Y = "\033[33m"; _R = "\033[31m"; _DIM = "\033[2m"; _RST = "\033[0m"

def _run(cmd: list, cwd: Path) -> bool:
    print(f"  {_DIM}$ {' '.join(cmd)}{_RST}")
    try:
        r = subprocess.run(cmd, cwd=str(cwd), timeout=120)
        if r.returncode == 0:
            print(f"  {_G}✔ Done{_RST}")
            return True
        else:
            print(f"  {_R}✘ Failed (exit {r.returncode}){_RST}")
            return False
    except FileNotFoundError:
        print(f"  {_Y}⚠ Command not found: {cmd[0]}{_RST}")
        return False
    except subprocess.TimeoutExpired:
        print(f"  {_R}✘ Timed out{_RST}")
        return False

def auto_install(output_dir: Path):
    found_any = False

    # Python: requirements.txt
    for req in output_dir.rglob("requirements*.txt"):
        rel = req.relative_to(output_dir)
        print(f"  {_B}Found:{_RST} {rel}")
        _run([sys.executable, "-m", "pip", "install", "-r", str(req)], cwd=req.parent)
        found_any = True

    # Python: pyproject.toml
    for pyproj in output_dir.rglob("pyproject.toml"):
        rel = pyproj.relative_to(output_dir)
        print(f"  {_B}Found:{_RST} {rel}")
        _run([sys.executable, "-m", "pip", "install", "."], cwd=pyproj.parent)
        found_any = True

    # Node: package.json
    for pkg in output_dir.rglob("package.json"):
        if "node_modules" in pkg.parts: continue
        rel = pkg.relative_to(output_dir)
        print(f"  {_B}Found:{_RST} {rel}")
        # prefer npm, fallback to yarn
        import shutil
        cmd = ["npm", "install"] if shutil.which("npm") else ["yarn"]
        _run(cmd, cwd=pkg.parent)
        found_any = True

    # Go
    for gomod in output_dir.rglob("go.mod"):
        rel = gomod.relative_to(output_dir)
        print(f"  {_B}Found:{_RST} {rel}")
        _run(["go", "mod", "download"], cwd=gomod.parent)
        found_any = True

    # Rust
    for cargo in output_dir.rglob("Cargo.toml"):
        rel = cargo.relative_to(output_dir)
        print(f"  {_B}Found:{_RST} {rel}")
        _run(["cargo", "fetch"], cwd=cargo.parent)
        found_any = True

    if not found_any:
        print(f"  {_Y}No dependency file found (requirements.txt, package.json, etc.){_RST}")
