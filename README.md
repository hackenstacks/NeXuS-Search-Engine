# ⚡ NeXuS Search
### *CLI-First • Offline-First • Sovereign*

```
    ███╗   ██╗███████╗██╗  ██╗██╗   ██╗███████╗
    ████╗  ██║██╔════╝╚██╗██╔╝██║   ██║██╔════╝
    ██╔██╗ ██║█████╗   ╚███╔╝ ██║   ██║███████╗
    ██║╚██╗██║██╔══╝   ██╔██╗ ██║   ██║╚════██║
    ██║ ╚████║███████╗██╔╝ ██╗╚██████╔╝███████║
    ╚═╝  ╚═══╝╚══════╝╚═╝  ╚═╝ ╚═════╝ ╚══════╝

         S E A R C H   A C R O S S   3 0 9 K +   F I L E S
                     I N   U N D E R   1   S E C O N D
```

---

## 🎯 What Is NeXuS Search?

A **beautiful**, **fast**, **sovereign** search engine for your local filesystem. No cloud. No tracking. No bloat.

Instantly search across 309,000+ files using a pre-indexed manifest. Works **completely offline**. Built for people who believe their data is theirs.

---

## ⚡ Why NeXuS Search?

### The Problem
- Cloud search = surveillance
- System file search = slow
- Fancy tools = bloated
- You own your data, but can't find it fast

### The Solution
NeXuS Search: **Local. Fast. Beautiful.**

| Feature | Traditional | NeXuS Search |
|---------|-------------|--------------|
| Speed | Seconds | <100ms |
| Privacy | Cloud (!) | 100% Local |
| Dependencies | Huge | Minimal |
| Offline | ❌ | ✅ |
| Beautiful | Rarely | Always |

---

## 🚀 Quick Start

### Installation
```bash
git clone https://github.com/hackenstacks/nexus-search.git
cd nexus-search
pip install -r requirements.txt
./nexus-search-setup.sh
```

### Use the CLI
```bash
nxs-search-cli
# Type: markdown
# Results instantly, explore with scope control
```

### Use the Web UI
```bash
nxs-search-web
# Browse: http://127.0.0.1:5000
# Beautiful neon theme, real-time search, file preview
```

### Find Specific Files
```bash
nxs-search-cli
# Search: .desktop        → Find all desktop entries
# Search: ./config        → Search current directory only
# Search: python          → Find Python files in $HOME
```

---

## 🎨 Features

### CLI Interface
- **Scope Control**: `query` (home), `./query` (cwd), `../query` (parent), `/path query` (absolute)
- **Smart Results**: Shows scope label, 30 results per search
- **Commands**: `/help`, `/clear`, `/quit`
- **Instant**: <1 second per search, no waiting

### Web Interface
- **Neon Dark Theme**: Beautiful, modern, eye-friendly
- **Two-Column Layout**: Results on left, live preview on right
- **Real-Time Search**: Type to search, debounced for performance
- **Search Types**: Files, Content, or Both
- **Keyboard Shortcuts**: `/` focus, `↑↓` navigate, click preview
- **Stats**: Shows 309K+ files, search speed, offline capability

### Index System
- **309,283 Files**: Pre-indexed manifest for instant searches
- **ripgrep Backend**: 10x faster than grep
- **Automatic Updates**: `nexus-search-setup.sh` verifies & updates
- **Fallback Support**: Works with grep if ripgrep unavailable

---

## 📊 Technical Specs

### Performance
- **Manifest Search**: <10ms (ripgrep cached)
- **Content Search**: 100-500ms (pattern dependent)
- **Web Response**: <100ms overhead
- **CLI Response**: Instant (direct subprocess)

### Requirements
- Python 3.7+
- ripgrep (rg) — for fast searching
- Flask + Flask-CORS — for web API
- ~100MB disk (for index)

### Architecture
```
Index (309K files)
    ↓
ripgrep (search engine)
    ↓
Flask API (:5000)
    ↓
CLI / Web UI
```

---

## 🔐 Security & Privacy

✅ **100% Local** — No external requests, no cloud connectivity
✅ **No Tracking** — We don't collect anything
✅ **No Passwords** — Pure file search
✅ **Your Data** — You control what's indexed
✅ **Open Source** — Audit everything

---

## 📁 Project Structure

```
nexus-search/
├── cli/
│   └── nxs-search-cli          # CLI interface (Python)
├── backend/
│   └── app.py                  # Flask REST API
├── frontend/
│   └── index.html              # Web UI (Vanilla JS)
├── docs/
│   └── action_report.md        # Development log
├── nexus-search-setup.sh       # Setup & verify script
├── README.md                   # This file
└── requirements.txt            # Python dependencies
```

---

## 🛠️ Commands & Aliases

### After Setup
```bash
nxs-search-cli      # Start CLI interface
nxs-search-web      # Start web server
nxs-cli             # Alias for CLI
```

### Direct Usage
```bash
python3 /path/to/nxs-search-cli        # Manual CLI run
python3 /path/to/backend/app.py        # Manual server run
```

---

## 📖 Usage Examples

### Find All Markdown Files
```bash
nxs-search-cli
Search: markdown
# Returns all .md files in $HOME
```

### Find Files in Current Directory
```bash
nxs-search-cli
Search: ./config
# Returns files matching "config" in current directory only
```

### Search Parent Directory
```bash
nxs-search-cli
Search: ../test
# Returns files matching "test" in parent directory
```

### Use Absolute Path
```bash
nxs-search-cli
Search: /home/user/Projects/ nexus
# Returns files matching "nexus" in /home/user/Projects/
```

### Web Browser Search
1. Start server: `nxs-search-web`
2. Open: http://127.0.0.1:5000
3. Type search query
4. Click results to preview
5. Use ↑↓ to navigate

---

## 🔄 Updating the Index

The manifest is automatically indexed on first run. To refresh:

```bash
./nexus-search-setup.sh
# Verifies and updates manifest if needed
```

Or manually:
```bash
find $HOME -type f 2>/dev/null | sort > ~/.forge-index-manifest.txt
```

---

## 🐛 Troubleshooting

### "No results found"
- Verify manifest exists: `ls -l ~/.forge-index-manifest.txt`
- Verify ripgrep installed: `rg --version`
- Run setup script: `./nexus-search-setup.sh`

### "Backend not running"
- Start it: `nxs-search-web`
- Check port 5000 is free: `lsof -i :5000`
- Verify Flask installed: `pip install flask flask-cors`

### "CLI hangs"
- Press Ctrl+C to exit
- Check bash/sh compatibility (designed for both)

### Performance Issues
- Reduce search scope (use `./` prefix)
- Update manifest: `./nexus-search-setup.sh`
- Verify ripgrep: `rg --version`

---

## 🎓 NeXuS Philosophy

NeXuS Search embodies five principles:

### **Sane**
Keep it simple. Search works intuitively. No mystery flags, no hidden settings.

### **Simple**
Pure Python + Flask + ripgrep. No bloat. Code you can read.

### **Secure**
Everything local. Your data never leaves your machine. Your privacy is sacred.

### **Stealthy**
Fast, quiet, efficient. No network chatter, no resource drain.

### **Beautiful**
Neon aesthetic, responsive design, pleasure to use. Technology should be beautiful.

---

## 📝 Development

### Run Setup & Verify
```bash
./nexus-search-setup.sh
```

### Test CLI
```bash
python3 cli/nxs-search-cli
# Type: /help for commands
```

### Test Backend
```bash
python3 backend/app.py
# Then: curl http://127.0.0.1:5000/search?q=markdown&type=files
```

### View Web UI
```bash
python3 backend/app.py &
# Browse: http://127.0.0.1:5000
```

---

## 📄 License

MIT License — Use freely, modify, distribute. See LICENSE file.

---

## 🤝 Contributing

Found a bug? Want a feature? Fork it. Build it. Share it.

The NeXuS community welcomes contributors who believe in:
- Privacy over convenience
- Simplicity over features
- Local over cloud
- Beauty in every line

---

## 🌐 Links

- **GitHub**: https://github.com/hackenstacks/nexus-search
- **NeXuS Project**: https://github.com/hackenstacks/
- **Documentation**: See `/docs/` directory

---

## 💬 Philosophy

> *"Your data is yours. Your search should be yours. Your tools should be yours."*
>
> NeXuS Search puts you back in control.

---

**Built with ❤️ and neon lights.**

`Sane • Simple • Secure • Stealthy • Beautiful`
