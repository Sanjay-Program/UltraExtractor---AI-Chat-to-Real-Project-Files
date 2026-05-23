# UltraExtractor

UltraExtractor is an offline-first AI developer utility that converts AI chat conversations into real project files and folders with one workflow: parse, review, validate, and export.

## Title
UltraExtractor - AI Chat to Real Project Files

## Description
Paste or upload conversations from ChatGPT, Claude, Gemini, DeepSeek, or Google AI Studio, and UltraExtractor reconstructs code blocks into structured files. You can review filenames, flag secrets, inspect code, and download a ready-to-use ZIP locally.

## Key Features
- AI chat parsing from multiple sources
- Smart filename detection and project reconstruction
- Inline file review, toggle, and rename
- Secret warning detection
- Syntax validation support
- Project/framework detection
- README generation
- ZIP export
- Browser extension capture flow
- Offline-first local processing

## Project Structure
```text
ultraextractor/
├── chat_files_extractor.py
├── plugins/
├── web_ui/
│   ├── server.py
│   ├── templates/
│   └── static/
├── browser_extension/
├── requirements.txt
├── sample_chat.txt
└── scrapperchat.txt
```

## Quick Start
```bash
cd /home/sanjay/project/chat_files_extractor/ChatFilesExtractor_v4/ultraextractor
python3 -m pip install -r requirements.txt
```

### Run CLI
```bash
python3 chat_files_extractor.py sample_chat.txt -o extracted_files
```

### Run Web UI
```bash
python3 web_ui/server.py
# open http://localhost:5050
```

## Full CLI Example
```bash
python3 chat_files_extractor.py sample_chat.txt -o extracted_files \
  --init-py --scan-secrets --validate --check-missing \
  --detect-project --gen-readme --version-history
```

## Supported Sources
- ChatGPT
- Claude
- Gemini
- DeepSeek
- Google AI Studio

## Privacy
UltraExtractor is designed for local-first usage. Parsing and export run in your own environment by default.

## License
Add your preferred license here (MIT/Apache-2.0/Proprietary).
