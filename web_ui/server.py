#!/usr/bin/env python3
"""
web_ui/server.py
Modern Flask Web UI for Chat Files Extractor.

Run: python web_ui/server.py
Open: http://localhost:5050
"""

import io
import os
import sys
import zipfile
from pathlib import Path

# Add parent dir to path so we can import the extractor
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from flask import Flask, request, jsonify, send_file, render_template
except ImportError:
    print("Flask not installed. Run: pip install flask")
    sys.exit(1)

from chat_files_extractor import (
    FENCE_RE,
    EXT_MAP,
    classify_block,
    filename_from_context,
    filename_from_code,
    ctx_before,
    parse_project_tree,
    is_chatgpt_json,
    extract_chatgpt_text,
)

app = Flask(__name__, template_folder="templates", static_folder="static")


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/parse", methods=["POST"])
def api_parse():
    data = request.get_json(silent=True) or {}
    text = data.get("text", "")
    skip_commands = data.get("skip_commands", True)
    skip_tree = data.get("skip_tree", True)
    scan_secrets = data.get("scan_secrets", True)

    if not isinstance(text, str):
        return jsonify({"error": "Invalid input payload"}), 400

    if is_chatgpt_json(text):
        text = extract_chatgpt_text(text)

    raw_blocks = [(m.start(), m.group(1).strip() or None, m.group(2)) for m in FENCE_RE.finditer(text)]
    tree_paths = parse_project_tree(text)
    tree_idx = 0

    blocks = []
    for block_num, (pos, lang, code) in enumerate(raw_blocks, 1):
        code = code.rstrip("\n")
        btype = classify_block(lang, code)
        skip = False
        skip_reason = ""

        if skip_commands and btype == "command":
            skip = True
            skip_reason = "command"
        elif skip_tree and btype == "tree":
            skip = True
            skip_reason = "tree"
        elif not code.strip():
            skip = True
            skip_reason = "empty"

        filename = None
        method = "fallback"
        if not skip:
            r = filename_from_context(ctx_before(text, pos))
            if r:
                filename, method = r
            if not filename:
                r = filename_from_code(lang, code)
                if r:
                    filename, method = r
            if not filename and tree_paths and tree_idx < len(tree_paths):
                lang_key = (lang or "").lower().split()
                ext = EXT_MAP.get(lang_key[0] if lang_key else "", "")
                candidate = tree_paths[tree_idx]
                if not ext or candidate.endswith(ext):
                    filename = candidate
                    method = "tree-map"
                    tree_idx += 1
            if not filename:
                lang_key = (lang or "").lower().split()
                ext = EXT_MAP.get(lang_key[0] if lang_key else "", ".txt")
                filename = f"code_block_{block_num}{ext}"
                method = "fallback"
        else:
            lang_key = (lang or "").lower().split()
            ext = EXT_MAP.get(lang_key[0] if lang_key else "", ".txt")
            filename = f"[skipped] code_block_{block_num}{ext}"

        secrets_found = False
        if scan_secrets and not skip:
            from plugins.secret_scanner import SECRET_PATTERNS

            secrets_found = any(pat.search(code) for _, pat in SECRET_PATTERNS)

        blocks.append(
            {
                "block_num": block_num,
                "lang": lang or "",
                "filename": filename,
                "method": method,
                "skip": skip,
                "skip_reason": skip_reason,
                "secrets": secrets_found,
                "included": not skip,
                "lines": len(code.splitlines()),
                "preview": code[:400],
                "code": code,
            }
        )

    return jsonify({"blocks": blocks, "total": len(raw_blocks)})


@app.route("/api/download", methods=["POST"])
def api_download():
    data = request.get_json(silent=True) or {}
    blocks = data.get("blocks", [])
    options = data.get("options", {})

    if not isinstance(blocks, list):
        return jsonify({"error": "Invalid blocks payload"}), 400

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for block in blocks:
            filename = str(block.get("filename", "code_block.txt"))
            code = str(block.get("code", ""))
            filename = filename.replace("\\", "/").lstrip("/")
            while filename.startswith("../"):
                filename = filename[3:]
            if not filename:
                continue
            zf.writestr(filename, code)

        if options.get("init_py"):
            py_dirs = set()
            for block in blocks:
                fn = str(block.get("filename", ""))
                if fn.endswith(".py") and "/" in fn:
                    py_dirs.add("/".join(fn.split("/")[:-1]))
            for dirname in py_dirs:
                zf.writestr(dirname + "/__init__.py", "")

        if options.get("gen_readme"):
            lines = sum(int(block.get("lines", 0)) for block in blocks)
            readme = (
                "# Extracted Project\n\n"
                "> Auto-extracted from AI chat\n\n"
                f"- **Files**: {len(blocks)}\n"
                f"- **Lines**: ~{lines:,}\n\n"
                "## Files\n\n"
            )
            for block in blocks:
                readme += f"- `{block.get('filename', '')}` ({block.get('lang', '')})\n"
            zf.writestr("README.md", readme)

    buf.seek(0)
    return send_file(
        buf,
        mimetype="application/zip",
        as_attachment=True,
        download_name="extracted_project.zip",
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5050))
    print("\n  UltraExtractor Web UI")
    print(f"  Open: http://localhost:{port}\n")
    app.run(host="0.0.0.0", port=port, debug=False)
