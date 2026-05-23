"""
plugins/secret_scanner.py
Scans extracted files for common secrets: API keys, passwords, tokens,
private keys, connection strings, etc.
"""

import re
from pathlib import Path
from typing import List, Tuple

# (label, regex pattern)
SECRET_PATTERNS: List[Tuple[str, re.Pattern]] = [
    ("AWS Access Key",       re.compile(r"AKIA[0-9A-Z]{16}")),
    ("AWS Secret Key",       re.compile(r"(?i)aws.{0,20}['\"][0-9a-zA-Z/+]{40}['\"]")),
    ("GitHub Token",         re.compile(r"gh[pousr]_[A-Za-z0-9_]{36,}")),
    ("OpenAI API Key",       re.compile(r"sk-[A-Za-z0-9]{20,}")),
    ("Anthropic API Key",    re.compile(r"sk-ant-[A-Za-z0-9\-_]{20,}")),
    ("Google API Key",       re.compile(r"AIza[0-9A-Za-z\-_]{35}")),
    ("Stripe Secret Key",    re.compile(r"sk_live_[0-9a-zA-Z]{24,}")),
    ("Stripe Test Key",      re.compile(r"sk_test_[0-9a-zA-Z]{24,}")),
    ("Generic Secret",       re.compile(r"(?i)(?:secret|api_key|api_secret|access_token|auth_token)\s*[=:]\s*['\"][A-Za-z0-9+/=_\-]{16,}['\"]")),
    ("Private Key Header",   re.compile(r"-----BEGIN (?:RSA |EC )?PRIVATE KEY-----")),
    ("Password in code",     re.compile(r"(?i)(?:password|passwd|pwd)\s*[=:]\s*['\"][^'\"]{6,}['\"]")),
    ("DB Connection String", re.compile(r"(?:mysql|postgres|mongodb|redis)://[^\"'\s]{10,}")),
    ("JWT Token",            re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
]

SKIP_EXTENSIONS = {".png",".jpg",".jpeg",".gif",".ico",".bin",".zip",".lock"}

_R = "\033[31m"; _Y = "\033[33m"; _G = "\033[32m"; _DIM = "\033[2m"; _RST = "\033[0m"

def scan_secrets(output_dir: Path) -> int:
    """
    Scan all files in output_dir for secrets.
    Prints findings with file:line references.
    Returns total number of secrets found.
    """
    total = 0
    for fpath in sorted(output_dir.rglob("*")):
        if not fpath.is_file(): continue
        if fpath.suffix.lower() in SKIP_EXTENSIONS: continue
        try:
            lines = fpath.read_text(encoding="utf-8", errors="ignore").splitlines()
        except Exception:
            continue
        file_hits = []
        for lineno, line in enumerate(lines, 1):
            for label, pat in SECRET_PATTERNS:
                m = pat.search(line)
                if m:
                    snip = line.strip()[:80]
                    file_hits.append((lineno, label, snip))
        if file_hits:
            rel = fpath.relative_to(output_dir)
            print(f"  {_R}⚠  {rel}{_RST}")
            for lineno, label, snip in file_hits:
                print(f"     {_Y}Line {lineno:>4}{_RST}  [{label}]")
                print(f"     {_DIM}{snip}{_RST}")
            total += len(file_hits)

    if total == 0:
        print(f"  {_G}✔ No secrets detected{_RST}")
    else:
        print(f"\n  {_R}⚠  {total} potential secret(s) found — review before committing!{_RST}")
    return total
