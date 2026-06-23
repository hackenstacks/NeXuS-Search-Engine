#!/usr/bin/env python3
"""
NeXuS Forge Search App - Backend API
Provides REST API for file indexing and full-text search
"""

from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import subprocess
import json
import os
from pathlib import Path
from datetime import datetime

app = Flask(__name__)
CORS(app)

# Configuration
SEARCH_ROOT = os.path.expanduser("/home/user")
MANIFEST_FILE = os.path.expanduser("/home/user/.forge-index-manifest.txt")
MAX_RESULTS = 100

@app.route('/', methods=['GET'])
def home():
    """API info endpoint"""
    return jsonify({
        "name": "NeXuS Forge Search API",
        "version": "1.0",
        "endpoints": {
            "GET /": "This info",
            "GET /search": "Search files (query param: q, type: files|content|both)",
            "GET /files": "List indexed files",
            "GET /file/<path>": "Get file content",
            "GET /stats": "Index statistics"
        }
    })

@app.route('/search', methods=['GET'])
def search():
    """Search endpoint - files and/or content"""
    query = request.args.get('q', '').strip()
    search_type = request.args.get('type', 'both')  # files, content, or both

    if not query or len(query) < 2:
        return jsonify({"error": "Query too short (min 2 chars)"}), 400

    results = {
        "query": query,
        "type": search_type,
        "timestamp": datetime.now().isoformat(),
        "files": [],
        "content": [],
        "total": 0
    }

    # Search filenames
    if search_type in ['files', 'both']:
        try:
            result = subprocess.run(
                ['rg', '-i', '--max-count=100', query, MANIFEST_FILE],
                capture_output=True,
                text=True,
                timeout=5
            )
            results['files'] = result.stdout.strip().split('\n')[:MAX_RESULTS]
            results['files'] = [f for f in results['files'] if f]
        except Exception as e:
            results['files_error'] = str(e)

    # Search content
    if search_type in ['content', 'both']:
        try:
            result = subprocess.run(
                ['rg', '-i', '-A', '2', '-B', '2', query, SEARCH_ROOT,
                 '--exclude-dir=.git',
                 '--exclude-dir=node_modules',
                 '--max-count=50'],
                capture_output=True,
                text=True,
                timeout=10
            )
            results['content'] = result.stdout.strip().split('\n')[:MAX_RESULTS]
            results['content'] = [c for c in results['content'] if c]
        except Exception as e:
            results['content_error'] = str(e)

    results['total'] = len(results['files']) + len(results['content'])
    return jsonify(results)

@app.route('/files', methods=['GET'])
def list_files():
    """List all indexed files (paginated)"""
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 50))

    try:
        with open(MANIFEST_FILE, 'r') as f:
            files = [line.strip() for line in f if line.strip() and not line.startswith('===')]

        start = (page - 1) * per_page
        end = start + per_page

        return jsonify({
            "page": page,
            "per_page": per_page,
            "total": len(files),
            "files": files[start:end]
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/file/<path:filepath>', methods=['GET'])
def get_file(filepath):
    """Get file content (with preview limit)"""
    # Security: prevent path traversal
    full_path = os.path.normpath(os.path.join(SEARCH_ROOT, filepath))

    if not full_path.startswith(SEARCH_ROOT):
        return jsonify({"error": "Access denied"}), 403

    if not os.path.isfile(full_path):
        return jsonify({"error": "File not found"}), 404

    try:
        with open(full_path, 'r', errors='ignore') as f:
            content = f.read()

        # Limit preview to 10KB
        preview = content[:10000] if len(content) > 10000 else content

        return jsonify({
            "path": filepath,
            "size": len(content),
            "preview": preview,
            "truncated": len(content) > 10000
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/stats', methods=['GET'])
def stats():
    """Index statistics"""
    try:
        with open(MANIFEST_FILE, 'r') as f:
            lines = f.readlines()

        file_count = len([l for l in lines if l.strip() and not l.startswith('===')])
        file_size = os.path.getsize(MANIFEST_FILE)

        return jsonify({
            "indexed_files": file_count,
            "manifest_size": file_size,
            "manifest_path": MANIFEST_FILE,
            "search_root": SEARCH_ROOT,
            "last_updated": datetime.fromtimestamp(os.path.getmtime(MANIFEST_FILE)).isoformat()
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Not found"}), 404

@app.errorhandler(500)
def server_error(error):
    return jsonify({"error": "Server error"}), 500

if __name__ == '__main__':
    print("🚀 NeXuS Forge Search API starting...")
    print("📍 Serving: http://localhost:5000")
    print("🔍 Search root: ", SEARCH_ROOT)
    app.run(host='0.0.0.0', port=5000, debug=True)
