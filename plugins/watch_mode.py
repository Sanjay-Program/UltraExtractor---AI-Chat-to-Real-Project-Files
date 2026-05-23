"""
plugins/watch_mode.py
Watches one or more input files for changes and re-runs extraction
automatically. Uses polling (no extra deps).
"""

import time
import os
from pathlib import Path
from typing import List, Callable

_C = "\033[36m"; _G = "\033[32m"; _Y = "\033[33m"; _DIM = "\033[2m"; _RST = "\033[0m"

def _mtimes(paths: List[str]) -> dict:
    result = {}
    for p in paths:
        try: result[p] = os.path.getmtime(p)
        except: result[p] = 0
    return result

def watch(
    inputs: List[str],
    output_dir: Path,
    run_fn: Callable,
    poll_interval: float = 1.5,
):
    """
    Poll input files for modifications. Call run_fn(inputs, output_dir)
    whenever a change is detected.
    """
    if not inputs:
        print(f"  {_Y}⚠ --watch requires at least one input file{_RST}")
        return

    print(f"  {_C}👁  Watch mode active{_RST}  (Ctrl+C to stop)")
    print(f"  {_DIM}Watching: {', '.join(inputs)}{_RST}\n")

    last_mtimes = _mtimes(inputs)

    # Run once immediately
    try:
        run_fn(inputs, output_dir)
    except Exception as e:
        print(f"  {_Y}⚠ Initial run error: {e}{_RST}")

    try:
        while True:
            time.sleep(poll_interval)
            current = _mtimes(inputs)
            changed = [p for p in inputs if current.get(p,0) != last_mtimes.get(p,0)]
            if changed:
                print(f"\n  {_G}↻  Change detected:{_RST} {', '.join(changed)}")
                print(f"  {_DIM}Re-extracting...{_RST}\n")
                try:
                    run_fn(inputs, output_dir)
                except Exception as e:
                    print(f"  {_Y}⚠ Extraction error: {e}{_RST}")
                last_mtimes = current
    except KeyboardInterrupt:
        print(f"\n  {_Y}Watch mode stopped.{_RST}")
