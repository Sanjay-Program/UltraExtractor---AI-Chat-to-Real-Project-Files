"""
plugins/ai_namer.py
Uses Claude API to infer a filename from a code block when all other
detection methods have failed.
"""

import json
import os
import urllib.request
import urllib.error
from typing import Optional

_API_URL = "https://api.anthropic.com/v1/messages"
_MODEL   = "claude-sonnet-4-20250514"

def _call_claude(prompt: str) -> Optional[str]:
    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    headers = {
        "Content-Type": "application/json",
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01",
    }
    body = json.dumps({
        "model": _MODEL,
        "max_tokens": 64,
        "messages": [{"role": "user", "content": prompt}],
    }).encode()
    req = urllib.request.Request(_API_URL, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read())
            text = "".join(b.get("text","") for b in data.get("content",[]))
            return text.strip()
    except Exception:
        return None

def infer_filename_ai(code: str, lang: Optional[str]) -> Optional[str]:
    """
    Ask Claude what the best filename for this code block would be.
    Returns a relative filename string, or None on failure.
    """
    snippet = code[:600]
    lang_hint = f" (language: {lang})" if lang else ""
    prompt = (
        f"Look at this code block{lang_hint}.\n"
        f"Reply with ONLY the most appropriate relative filename (e.g. 'src/utils.py').\n"
        f"No explanation. Just the filename.\n\n"
        f"```\n{snippet}\n```"
    )
    result = _call_claude(prompt)
    if not result:
        return None
    # Sanitize: take first word-like token that looks like a path
    import re
    m = re.search(r"[a-zA-Z0-9_][a-zA-Z0-9_./-]*\.[a-zA-Z0-9]{1,15}", result)
    return m.group(0) if m else None
