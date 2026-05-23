#!/bin/bash
echo ""
echo "  Chat Files Extractor — Web UI"
echo "  ================================"
echo ""
pip install flask -q
echo "  Starting server at http://localhost:5050"
echo "  Press Ctrl+C to stop"
echo ""
cd "$(dirname "$0")"
python web_ui/server.py
