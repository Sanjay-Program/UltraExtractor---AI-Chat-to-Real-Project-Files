#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════════╗
║       ULTRA CHAT FILES EXTRACTOR  v4.0                             ║
║  Extract · Detect · Validate · Secure · Deploy                     ║
╚══════════════════════════════════════════════════════════════════════╝

Features:
  • 10-method filename detection (headings, comments, tags, tree, AI)
  • Multi-file input (stitch multiple chat exports)
  • Secret scanner (API keys, passwords, tokens)
  • Syntax validator (Python, JS, JSON, HTML)
  • Project type detector (Django, React, FastAPI, Express …)
  • Missing import detector
  • Duplicate code detector
  • Dependency auto-installer (pip / npm)
  • Git init + auto-commit
  • VS Code auto-open
  • README generator
  • Watch mode (live re-extract on file change)
  • Version history (backup + diff when re-extracting)
  • ChatGPT JSON, DeepSeek, Claude, Gemini support
"""

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import List, Tuple, Optional, Dict, Set

# ── ANSI colors ───────────────────────────────────────────────────────────
_COLOR = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
def _c(code, t): return f"\033[{code}m{t}\033[0m" if _COLOR else t
def green(t):  return _c("32", t)
def yellow(t): return _c("33", t)
def cyan(t):   return _c("36", t)
def red(t):    return _c("31", t)
def bold(t):   return _c("1",  t)
def dim(t):    return _c("2",  t)
def magenta(t):return _c("35", t)

# ── Regex patterns ────────────────────────────────────────────────────────
FENCE_RE          = re.compile(r"```([^\n]*)\n(.*?)```", re.DOTALL)
COMMENT_FILE_RE   = re.compile(r"^\s*(?:<!--|/\*|#|//|--|;|\*)\s*(?:filename|file)\s*:\s*(.+?)\s*(?:-->|\*/)?$", re.IGNORECASE | re.MULTILINE)
LANG_TAG_FILE_RE  = re.compile(r"^(\S+)\s+([^\s]+\.\w{1,15})\s*$")
PRE_HEADING_BT_RE = re.compile(r"#{1,6}\s+(?:\d+[\.\)]\s*)?[`'\"]([^`'\"]+\.[a-zA-Z0-9]{1,15})[`'\"]")
PRE_HEADING_PL_RE = re.compile(r"#{1,6}\s+(?:\d+[\.\)]\s*)?([a-zA-Z0-9_][a-zA-Z0-9_./-]*/[a-zA-Z0-9_.-]+\.[a-zA-Z0-9]{1,15})")
PRE_BOLD_RE       = re.compile(r"\*{1,2}`?([a-zA-Z0-9_./-]+\.[a-zA-Z0-9]{1,15})`?\*{1,2}")
PRE_SENTENCE_RE   = re.compile(r"(?:here\s+is(?:\s+the)?|save\s+as|file\s*:|create\s+(?:a\s+)?(?:file\s+)?|update\s+|edit\s+)\s*[`'\"]?([a-zA-Z0-9_./-]+\.[a-zA-Z0-9]{1,15})[`'\"]?", re.IGNORECASE)
PRE_BARE_RE       = re.compile(r"(?:^|\s)[`'\"]?([a-zA-Z0-9_][a-zA-Z0-9_./-]*/[a-zA-Z0-9_.-]+\.[a-zA-Z0-9]{1,15})[`'\"]?(?:\s|$)")
TREE_BOX_RE       = re.compile(r"[│├└─]")
TREE_FILE_RE      = re.compile(r"[│├└─\s]+([a-zA-Z0-9_.-]+\.[a-zA-Z0-9]{1,15})\s*(?:#.*)?$")
SHELL_RE          = re.compile(r"^\s*(?:cd|pip|pip3|python|python3|npm|yarn|node|cargo|go|mvn|make|apt|brew|conda|poetry|uvicorn|gunicorn|playwright|docker|kubectl|git|curl|wget|export|source)\b")

EXT_MAP = {
    "python":".py","py":".py","javascript":".js","js":".js","typescript":".ts","ts":".ts",
    "html":".html","htm":".html","css":".css","scss":".scss","java":".java","c":".c",
    "cpp":".cpp","cxx":".cpp","go":".go","rust":".rs","ruby":".rb","sh":".sh",
    "bash":".sh","shell":".sh","zsh":".sh","json":".json","yaml":".yaml","yml":".yml",
    "toml":".toml","sql":".sql","xml":".xml","php":".php","swift":".swift","kotlin":".kt",
    "dart":".dart","r":".r","markdown":".md","md":".md","text":".txt","txt":".txt",
    "dockerfile":"Dockerfile","makefile":"Makefile","vue":".vue","svelte":".svelte",
    "jsx":".jsx","tsx":".tsx","graphql":".graphql","proto":".proto","terraform":".tf",
    "ini":".ini","cfg":".cfg","conf":".conf","env":".env",
}

# ═════════════════════════════════════════════════════════════════════════
# INPUT HANDLING
# ═════════════════════════════════════════════════════════════════════════

def is_chatgpt_json(s: str) -> bool:
    return s.strip().startswith("[") and '"title"' in s and '"mapping"' in s

def extract_chatgpt_text(raw: str) -> str:
    data = json.loads(raw)
    parts = []
    for conv in data:
        for node in conv.get("mapping", {}).values():
            msg = node.get("message")
            if msg:
                for p in msg.get("content", {}).get("parts", []):
                    if isinstance(p, str): parts.append(p)
    return "\n".join(parts)

def read_input(path: Optional[str]) -> str:
    if path:
        raw = Path(path).read_text(encoding="utf-8", errors="replace")
        return extract_chatgpt_text(raw) if is_chatgpt_json(raw) else raw
    return sys.stdin.read()

# ═════════════════════════════════════════════════════════════════════════
# FILENAME DETECTION
# ═════════════════════════════════════════════════════════════════════════

def parse_project_tree(text: str) -> List[str]:
    paths = []
    for m in FENCE_RE.finditer(text):
        code = m.group(2)
        lines = code.splitlines()
        if sum(1 for l in lines if TREE_BOX_RE.search(l)) < len(lines) * 0.3:
            continue
        dir_stack: List[Tuple[str,int]] = []
        for line in lines:
            fm = TREE_FILE_RE.match(line)
            leading = len(line) - len(line.lstrip("│├└─ "))
            depth = leading // 4
            if fm:
                fname = fm.group(1)
                prefix = "/".join(d for d,_ in dir_stack[:depth])
                paths.append((prefix+"/"+fname).lstrip("/"))
            else:
                stripped = re.sub(r"[│├└─\s]","",line).split()
                if stripped:
                    dname = re.sub(r"[/\\]$","",stripped[0])
                    dir_stack = dir_stack[:depth]
                    dir_stack.append((dname, depth))
    return paths

def ctx_before(text: str, pos: int, n: int = 10) -> str:
    return "\n".join(text[:pos].splitlines()[-n:])

def filename_from_context(ctx: str) -> Optional[Tuple[str,str]]:
    for pat, label in [
        (PRE_HEADING_BT_RE, "heading+backtick"),
        (PRE_HEADING_PL_RE, "heading+plain"),
        (PRE_BOLD_RE,       "bold"),
        (PRE_SENTENCE_RE,   "sentence"),
    ]:
        m = pat.search(ctx)
        if m: return m.group(1).strip(), label
    m = PRE_BARE_RE.search(ctx)
    if m and "/" in m.group(1): return m.group(1).strip(), "bare-path"
    return None

def filename_from_code(lang: Optional[str], code: str) -> Optional[Tuple[str,str]]:
    m = COMMENT_FILE_RE.search(code)
    if m:
        f = m.group(1).strip().strip("\"'")
        if f: return f, "comment"
    if lang:
        m2 = LANG_TAG_FILE_RE.match(lang)
        if m2: return m2.group(2), "lang-tag"
    first = code.split("\n")[0].strip()
    if re.match(r"^[\w./-]+\.[a-zA-Z0-9]{1,10}$", first) and "/" in first and len(first) < 80:
        return first, "first-line"
    return None

def classify_block(lang: Optional[str], code: str) -> str:
    parts = (lang or "").lower().split()
    lang_lower = parts[0] if parts else ""
    lines = code.strip().splitlines()
    if not lines: return "unknown"
    if sum(1 for l in lines if TREE_BOX_RE.search(l)) > len(lines) * 0.3 and len(lines) > 2:
        return "tree"
    if lang_lower in ("bash","sh","shell","zsh","fish","console","cmd","powershell","ps1"):
        if code.strip().startswith("#!"): return "file"
        if len(lines) <= 8 and SHELL_RE.match(code.strip()): return "command"
    if len(lines) < 3 and lang_lower in ("json","yaml","html","text",""):
        return "snippet"
    return "file"

def safe_path(name: str, base: Path) -> Path:
    name = name.replace("\\","/").lstrip("/")
    while name.startswith("../"): name = name[3:]
    parts = [p for p in name.split("/") if p and p not in (".","..")]
    return base.joinpath(*parts) if parts else base/"untitled"

def unique_path(p: Path) -> Path:
    if not p.exists(): return p
    for i in range(1, 9999):
        c = p.parent / f"{p.stem}_{i}{p.suffix}"
        if not c.exists(): return c
    return p

# ═════════════════════════════════════════════════════════════════════════
# MAIN EXTRACTION
# ═════════════════════════════════════════════════════════════════════════

def extract_files(
    text: str,
    output_dir: Path,
    dry_run=False,
    interactive=False,
    skip_commands=True,
    skip_tree=True,
    add_init_py=False,
    on_conflict="rename",
    ai_name=False,
    verbose=False,
) -> List[Dict]:

    tree_paths = parse_project_tree(text)
    raw_blocks = [(m.start(), m.group(1).strip() or None, m.group(2))
                  for m in FENCE_RE.finditer(text)]
    if not raw_blocks: return []

    results = []
    created_dirs: Set[str] = set()
    tree_idx = 0

    for block_num, (pos, lang, code) in enumerate(raw_blocks, 1):
        code = code.rstrip("\n")
        if not code.strip():
            results.append({"block":block_num,"status":"skipped","reason":"empty"})
            continue

        btype = classify_block(lang, code)
        if skip_commands and btype == "command":
            results.append({"block":block_num,"status":"skipped","reason":"shell-command"})
            if verbose: print(dim(f"  Block {block_num:>3}: skipped (command)"))
            continue
        if skip_tree and btype == "tree":
            results.append({"block":block_num,"status":"skipped","reason":"tree-diagram"})
            if verbose: print(dim(f"  Block {block_num:>3}: skipped (tree)"))
            continue

        filename = None; method = "fallback"

        r = filename_from_context(ctx_before(text, pos))
        if r: filename, method = r

        if not filename:
            r = filename_from_code(lang, code)
            if r: filename, method = r

        if not filename and tree_paths and tree_idx < len(tree_paths):
            ext = EXT_MAP.get((lang or "").lower().split()[0] if (lang or "").lower().split() else "", "")
            candidate = tree_paths[tree_idx]
            if not ext or candidate.endswith(ext):
                filename = candidate; method = "tree-map"; tree_idx += 1

        if not filename and ai_name:
            from plugins.ai_namer import infer_filename_ai
            guessed = infer_filename_ai(code, lang)
            if guessed: filename = guessed; method = "ai-inferred"

        if not filename:
            lang_key = (lang or "").lower().split()[0] if (lang or "").lower().split() else ""
            if lang_key == "dockerfile": filename = "Dockerfile"
            elif lang_key == "makefile": filename = "Makefile"
            else:
                ext = EXT_MAP.get(lang_key, ".txt")
                filename = f"code_block_{block_num}{ext}"
            method = "fallback"

        if interactive and method != "comment":
            print(f"\n  Block {block_num}: {cyan(filename)}  [{dim(method)}]")
            print(f"  {dim(code.splitlines()[0][:70])}")
            u = input("  [Enter]=accept / type new name / 's'=skip: ").strip()
            if u.lower() == "s":
                results.append({"block":block_num,"status":"skipped","reason":"user-skip"})
                continue
            elif u: filename = u; method = "user"

        file_path = safe_path(filename, output_dir)
        if file_path.exists():
            if on_conflict == "skip":
                print(yellow(f"  Block {block_num:>3}: skip (exists) → {file_path.relative_to(output_dir)}"))
                results.append({"block":block_num,"status":"skipped","reason":"exists","path":str(file_path)})
                continue
            elif on_conflict == "rename":
                file_path = unique_path(file_path)

        rel = file_path.relative_to(output_dir)
        tag = dim(f"[{method}]")

        if dry_run:
            print(f"  Block {block_num:>3}: {yellow('[DRY]')} {rel}  {tag}")
            results.append({"block":block_num,"status":"dry-run","path":str(file_path),"filename":filename,"method":method,"lang":lang,"code":code})
        else:
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(code, encoding="utf-8")
            created_dirs.add(str(file_path.parent))
            print(f"  Block {block_num:>3}: {green('✔')} {rel}  {tag}")
            results.append({"block":block_num,"status":"created","path":str(file_path),"filename":filename,"method":method,"lang":lang,"code":code,"lines":len(code.splitlines())})

    if add_init_py and not dry_run:
        for d in created_dirs:
            dp = Path(d)
            if any(f.suffix == ".py" for f in dp.iterdir()):
                init = dp / "__init__.py"
                if not init.exists():
                    init.write_text("", encoding="utf-8")
                    print(green(f"  [init]  {init.relative_to(output_dir)}"))

    return results

# ═════════════════════════════════════════════════════════════════════════
# SUMMARY + TREE PRINTER
# ═════════════════════════════════════════════════════════════════════════

def print_summary(results, output_dir, elapsed):
    created = [r for r in results if r["status"]=="created"]
    skipped = [r for r in results if r["status"]=="skipped"]
    dry     = [r for r in results if r["status"]=="dry-run"]
    lines   = sum(r.get("lines",0) for r in created)
    print()
    print(bold("═"*62))
    if dry:
        print(bold(f"  DRY RUN — {len(dry)} file(s) would be created"))
    else:
        print(bold(f"  ✔ {len(created)} files created  │  {len(skipped)} skipped  │  {lines} lines"))
        print(bold(f"  📁 {output_dir}"))
    methods: Dict[str,int] = {}
    for r in created+dry:
        m = r.get("method","?")
        methods[m] = methods.get(m,0)+1
    if methods:
        print(dim(f"\n  Detection methods:"))
        for m,c in sorted(methods.items(), key=lambda x:-x[1]):
            print(dim(f"    {c:>3}×  {m}"))
    skip_r: Dict[str,int] = {}
    for r in skipped:
        k = r.get("reason","?"); skip_r[k] = skip_r.get(k,0)+1
    if skip_r:
        print(dim(f"\n  Skipped:"))
        for k,c in skip_r.items(): print(dim(f"    {c:>3}×  {k}"))
    print(dim(f"\n  Completed in {elapsed:.2f}s"))
    print(bold("═"*62))

def print_tree(output_dir: Path):
    print(f"\n  {bold('📂')} {output_dir.name}/")
    for f in sorted(output_dir.rglob("*")):
        rel = f.relative_to(output_dir)
        depth = len(rel.parts)-1
        indent = "      " + "    "*depth
        if f.is_file():
            size = f.stat().st_size
            sz = f"{size}B" if size<1024 else f"{size//1024}KB"
            print(f"{indent}{green('📄')} {f.name}  {dim(sz)}")
        else:
            print(f"{indent}{cyan('📁')} {f.name}/")
    print()

# ═════════════════════════════════════════════════════════════════════════
# CLI
# ═════════════════════════════════════════════════════════════════════════

def main():
    p = argparse.ArgumentParser(
        description="Ultra Chat Files Extractor v4.0",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python chat_files_extractor.py chat.txt -o project
  python chat_files_extractor.py chat.txt -o project --init-py --git --vscode
  python chat_files_extractor.py chat1.txt chat2.txt -o project   # stitch
  python chat_files_extractor.py chat.txt -o project --ai-name --scan-secrets
  python chat_files_extractor.py chat.txt -o project --validate --auto-install
  python chat_files_extractor.py chat.txt -o project --gen-readme
  python chat_files_extractor.py chat.txt -o project --watch
  python chat_files_extractor.py conversations.json -o project    # ChatGPT
""")
    p.add_argument("input", nargs="*", help="Chat file(s). Omit for stdin.")
    p.add_argument("-o","--output-dir", default="extracted_files")
    p.add_argument("--dry-run",        action="store_true")
    p.add_argument("-i","--interactive",action="store_true")
    p.add_argument("--init-py",        action="store_true", help="Auto-create __init__.py")
    p.add_argument("--keep-commands",  action="store_true")
    p.add_argument("--keep-tree",      action="store_true")
    p.add_argument("--on-conflict",    choices=["rename","skip","overwrite"], default="rename")
    p.add_argument("--ai-name",        action="store_true", help="Use Claude API to infer filenames")
    p.add_argument("--scan-secrets",   action="store_true", help="Scan for API keys/passwords")
    p.add_argument("--validate",       action="store_true", help="Validate syntax after extraction")
    p.add_argument("--check-missing",  action="store_true", help="Detect missing imported files")
    p.add_argument("--auto-install",   action="store_true", help="Run pip/npm install automatically")
    p.add_argument("--git",            action="store_true", help="Git init + initial commit")
    p.add_argument("--vscode",         action="store_true", help="Open in VS Code after extraction")
    p.add_argument("--gen-readme",     action="store_true", help="Generate README.md summary")
    p.add_argument("--version-history",action="store_true", help="Backup existing output + show diff")
    p.add_argument("--detect-project", action="store_true", help="Detect project type and report")
    p.add_argument("--watch",          action="store_true", help="Watch input file for changes")
    p.add_argument("--no-color",       action="store_true")
    p.add_argument("-v","--verbose",   action="store_true")
    args = p.parse_args()

    if args.no_color:
        global _COLOR; _COLOR = False

    print(bold("\n  ╔══════════════════════════════════════╗"))
    print(bold("  ║  Chat Files Extractor  v4.0          ║"))
    print(bold("  ╚══════════════════════════════════════╝\n"))

    def run_once(inputs, output_dir_path):
        t0 = time.time()
        # Read + stitch multiple inputs
        texts = []
        for inp in inputs:
            texts.append(read_input(inp))
            if args.verbose: print(dim(f"  Read: {inp}"))
        text = "\n\n".join(texts) if texts else read_input(None)

        total = len(FENCE_RE.findall(text))
        if not total: print(yellow("  No code blocks found.")); return

        print(dim(f"  Input file(s): {', '.join(inputs) if inputs else 'stdin'}"))
        print(dim(f"  Code blocks found: {total}"))
        print(dim(f"  Output: {output_dir_path}\n"))

        # Version history backup
        had_version_marker = False
        if args.version_history and output_dir_path.exists():
            from plugins.version_history import backup_and_diff
            backup_and_diff(output_dir_path)
            had_version_marker = True

        output_dir_path.mkdir(parents=True, exist_ok=True)

        results = extract_files(
            text=text,
            output_dir=output_dir_path,
            dry_run=args.dry_run,
            interactive=args.interactive,
            skip_commands=not args.keep_commands,
            skip_tree=not args.keep_tree,
            add_init_py=args.init_py,
            on_conflict=args.on_conflict,
            ai_name=args.ai_name,
            verbose=args.verbose,
        )

        elapsed = time.time() - t0
        print_summary(results, output_dir_path, elapsed)
        if not args.dry_run and any(r["status"]=="created" for r in results):
            print_tree(output_dir_path)

        if had_version_marker and not args.dry_run:
            from plugins.version_history import show_diff_since
            show_diff_since(output_dir_path)

        created = [r for r in results if r["status"]=="created"]
        if not args.dry_run and created:
            # Secret scan
            if args.scan_secrets:
                from plugins.secret_scanner import scan_secrets
                print(bold("\n  🔍 Secret Scanner"))
                scan_secrets(output_dir_path)

            # Syntax validation
            if args.validate:
                from plugins.syntax_validator import validate_all
                print(bold("\n  🧪 Syntax Validator"))
                validate_all(output_dir_path)

            # Missing file detection
            if args.check_missing:
                from plugins.missing_detector import check_missing_imports
                print(bold("\n  🔗 Missing File Detector"))
                check_missing_imports(output_dir_path)

            # Project type detection
            if args.detect_project:
                from plugins.project_detector import detect_and_report
                print(bold("\n  🎯 Project Detector"))
                detect_and_report(output_dir_path)

            # Dep installer
            if args.auto_install:
                from plugins.dep_installer import auto_install
                print(bold("\n  📦 Dependency Installer"))
                auto_install(output_dir_path)

            # README generator
            if args.gen_readme:
                from plugins.readme_generator import generate_readme
                print(bold("\n  📝 README Generator"))
                generate_readme(output_dir_path, results)

            # Git init
            if args.git:
                from plugins.git_integration import git_init_commit
                print(bold("\n  🔧 Git Integration"))
                git_init_commit(output_dir_path)

            # VS Code
            if args.vscode:
                from plugins.vscode_opener import open_vscode
                open_vscode(output_dir_path)

    output_dir = Path(args.output_dir).resolve()
    inputs = args.input or []

    if args.watch:
        from plugins.watch_mode import watch
        watch(inputs, output_dir, lambda i, o: run_once(i, o))
    else:
        run_once(inputs, output_dir)

if __name__ == "__main__":
    main()
