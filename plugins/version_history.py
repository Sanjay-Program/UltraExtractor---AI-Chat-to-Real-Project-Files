"""
plugins/version_history.py
Before re-extracting into an existing output directory, creates a
timestamped backup and shows a diff of what changed.
"""

import shutil
import datetime
import difflib
from pathlib import Path

_C = "\033[36m"; _G = "\033[32m"; _R = "\033[31m"; _Y = "\033[33m"; _DIM = "\033[2m"; _RST = "\033[0m"

def backup_and_diff(output_dir: Path):
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = output_dir.parent / f"{output_dir.name}_backup_{ts}"
    shutil.copytree(str(output_dir), str(backup), ignore=shutil.ignore_patterns(".git"))
    print(f"  {_G}✔{_RST} Backup created → {backup.name}")

    # Show a quick diff summary
    old_files = {
        str(f.relative_to(backup)): f.read_text(encoding="utf-8", errors="ignore")
        for f in backup.rglob("*") if f.is_file() and ".git" not in f.parts
    }
    # Diff will be shown after the new extraction completes
    # We save old_files to a temp marker file
    marker = output_dir.parent / f".extractor_diff_{ts}.tmp"
    import json
    marker.write_text(json.dumps({k: v[:2000] for k, v in old_files.items()}))
    return marker


def show_diff_since(output_dir: Path):
    """Find and display any pending diff marker."""
    import json, glob
    markers = sorted((output_dir.parent).glob(".extractor_diff_*.tmp"))
    if not markers: return
    marker = markers[-1]
    try:
        old = json.loads(marker.read_text())
        marker.unlink()
    except Exception:
        return

    added = []; modified = []; deleted = list(old.keys())
    for f in output_dir.rglob("*"):
        if not f.is_file() or ".git" in f.parts: continue
        rel = str(f.relative_to(output_dir))
        new_text = f.read_text(encoding="utf-8", errors="ignore")[:2000]
        if rel in old:
            deleted.remove(rel)
            if new_text != old[rel]:
                modified.append(rel)
        else:
            added.append(rel)

    print(f"\n  {_C}Version diff:{_RST}")
    for f in sorted(added):    print(f"    {_G}+{_RST} {f}  (new)")
    for f in sorted(modified): print(f"    {_Y}~{_RST} {f}  (modified)")
    for f in sorted(deleted):  print(f"    {_R}-{_RST} {f}  (removed)")
    if not added and not modified and not deleted:
        print(f"    {_DIM}No changes{_RST}")
