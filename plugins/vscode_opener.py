"""
plugins/vscode_opener.py
Opens the output directory in VS Code (or fallback editors).
"""

import subprocess
import shutil
from pathlib import Path

_G = "\033[32m"; _Y = "\033[33m"; _RST = "\033[0m"

def open_vscode(output_dir: Path):
    editors = [
        ("code",       "VS Code"),
        ("code-insiders", "VS Code Insiders"),
        ("cursor",     "Cursor"),
        ("windsurf",   "Windsurf"),
        ("zed",        "Zed"),
        ("subl",       "Sublime Text"),
        ("atom",       "Atom"),
    ]
    for cmd, name in editors:
        if shutil.which(cmd):
            try:
                subprocess.Popen([cmd, str(output_dir)])
                print(f"  {_G}✔{_RST} Opened in {name}: {output_dir}")
                return
            except Exception as e:
                print(f"  {_Y}⚠ Failed to open {name}: {e}{_RST}")
    print(f"  {_Y}⚠ No supported editor found (VS Code, Cursor, Zed, Sublime){_RST}")
    print(f"  {_Y}  Manually open: {output_dir}{_RST}")
