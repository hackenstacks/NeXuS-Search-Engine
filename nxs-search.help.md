# nxs-search — NeXuS Master Search Tool

**Fast, modular search across `/home/user/` — 309K+ indexed files**

Search filenames, file contents, or both. Web UI + CLI + interactive modes.

---

## Directory Structure

```
/home/user/NeXuS/nxs-search/
├── nxs-search.help.md      ← This file
├── QUICKSTART.md           ← One-minute guide
├── README.md               ← Technical docs
├── cli/
│   └── forge-search        ← Main executable
├── backend/
│   ├── app.py              ← Flask search API
│   └── app_inventory_web.py ← NeXuS CLI Arsenal inventory
├── frontend/
│   └── index.html          ← Search web UI
└── requirements.txt        ← Python dependencies
```

---

## Shell Aliases (Already Configured)

Aliases added to both zsh and fish:

```bash
nxs-search              # Search (files + content)
nxs-search-files        # Filenames only
nxs-search-content      # File contents only
nxs-search-web          # Search web interface (port 5000)
nxs-search-interactive  # FZF fuzzy finder
nxs-search-stats        # Index statistics
nxs-apps                # App manager (port 8000)
```

**Location:**
- zsh: `~/.zshrc`
- fish: `~/.config/fish/config.fish`

**Reload aliases:**
```bash
source ~/.zshrc                          # zsh
source ~/.config/fish/config.fish        # fish
```

---

## Installation Status

✅ **Already installed!** 

- Directory created at `/home/user/NeXuS/nxs-search/`
- All files copied
- Shell aliases configured (zsh + fish)
- Web backend + CLI wrapper ready
- Index available (309K files)

Just reload your shell and start using.

---

## Quick Start

```bash
# Search both filenames and content
nxs-search "pattern"

# Search filenames only
nxs-search-files "nexus-compose"

# Search file contents
nxs-search-content "GUIDE_STONES"

# Search web interface (files + content)
nxs-search-web
# → http://localhost:5000

# Interactive search (FZF)
nxs-search-interactive

# Show index stats
nxs-search-stats

# App manager (CLI Arsenal)
nxs-apps
# → http://localhost:8080
```

---

## Commands

### `nxs-search <pattern> [type]`
**General search** — files and content by default

```bash
nxs-search nexus              # Both files and content
nxs-search nexus files        # Filenames only
nxs-search "def function" content  # Content only
```

### `nxs-search-files <pattern>`
**Filename search only** — fast grep on 309K file manifest

```bash
nxs-search-files ".py"        # Find all Python files
nxs-search-files "compass"    # Find compass-related files
```

### `nxs-search-content <pattern>`
**Full-text search** — ripgrep across all file contents

```bash
nxs-search-content "GUIDE_STONES"  # Find references
nxs-search-content "def main"      # Find function defs
```

### `nxs-search-web`
**Start web interface** — opens search UI in browser

```bash
nxs-search-web
# Visit: http://localhost:5000
# Press CTRL+C to stop
```

Features:
- Beautiful dark UI with neon theme
- Real-time search results
- Side-by-side file + content results
- Click to copy file paths
- File previews (10KB)
- Index statistics

### `nxs-search-interactive`
**Interactive search** — FZF fuzzy finder with preview

```bash
nxs-search-interactive
# Type to filter
# ENTER to open file
# CTRL+C to exit
```

### `nxs-search-stats`
**Index information** — coverage and metadata

```bash
nxs-search-stats
```

Shows:
- Number of indexed files
- Manifest file size
- Last update time
- Search root directory

---

## Examples

### Find a script
```bash
nxs-search-files "nexus-compose"
```

### Search for a function definition
```bash
nxs-search-content "def search"
```

### Find all config files
```bash
nxs-search-files "\.config"
```

### Search for error messages
```bash
nxs-search-content "ImportError"
```

### Interactive browsing
```bash
nxs-search-interactive
# Type filter pattern, navigate with arrows
```

### Start web UI and leave running
```bash
nxs-search-web &
# Then visit http://localhost:5000
```

---

## Search Types

| Type | Command | Speed | Use Case |
|------|---------|-------|----------|
| **Files** | `nxs-search-files` | <100ms | Find by filename |
| **Content** | `nxs-search-content` | 1-5s | Find in file contents |
| **Both** | `nxs-search` | 1-5s | Comprehensive search |
| **Web** | `nxs-search-web` | Instant | Browser-based search |
| **Interactive** | `nxs-search-interactive` | Real-time | Fuzzy finder mode |

---

## Architecture

```
/home/user/NeXuS/nxs-search/
├── nxs-search            # Main CLI wrapper
├── nxs-search.help.md    # This file
├── backend/              # Flask API
│   └── app.py
├── frontend/             # Web UI
│   └── index.html
└── requirements.txt      # Python deps
```

**Index Location:** `/home/user/.forge-index-manifest.txt` (309K files)

---

## Installation

Already installed! Aliases added to `~/.zshrc`:

```bash
nxs-search              # Search tool
nxs-search-files        # Filename search
nxs-search-content      # Content search
nxs-search-web          # Web UI
nxs-search-interactive  # FZF mode
nxs-search-stats        # Statistics
```

To reload aliases:
```bash
source ~/.zshrc
```

---

## Backend Apps

### `app.py` — nxs-search API
Flask REST API for file/content search.

**Endpoints:**
- `GET /search?q=pattern&type=both|files|content`
- `GET /files?page=1&per_page=50`
- `GET /file/<path>`
- `GET /stats`

### `app_inventory_web.py` — CLI Arsenal Inventory
NeXuS CLI Arsenal web interface — scans and manages applications.

Features:
- Auto-scan for installed CLI tools
- Application launcher
- Working buttons for each app
- Notes and annotations
- Custom app registry

**Run it:**
```bash
cd /home/user/NeXuS/nxs-search/backend
python3 app_inventory_web.py
# → http://localhost:8000
```

---

## API (Web Interface)

When running `nxs-search-web`, the search backend provides:

```
GET /search?q=pattern&type=both|files|content
GET /files?page=1&per_page=50
GET /file/<path>
GET /stats
```

---

## Performance

- **Filename search**: <100ms (grep on manifest)
- **Content search**: 1-5 seconds (ripgrep)
- **Web UI**: Instant response, ~50-100ms per search
- **Index size**: 309K files, 29MB manifest

---

## Scope

Searches **entire `/home/user/` directory** including:
- NeXuS project files
- Session transcripts
- Configuration files
- Code repositories
- Documents
- All subdirectories

Excludes:
- `.git/` directories
- `node_modules/`
- `.venv/` environments

---

## Tips & Tricks

### Use regex patterns
```bash
nxs-search-content "def (search|find)"  # Find functions
nxs-search-files "\.py$"                # Python files only
```

### Pipe to other tools
```bash
nxs-search-files pattern | head -20     # First 20 results
nxs-search-content pattern | wc -l      # Count matches
```

### Save results
```bash
nxs-search-files pattern > /tmp/results.txt
```

### Search with context
```bash
nxs-search-content "pattern" -B 3 -A 3  # Show context
```

---

## Troubleshooting

**"Command not found: nxs-search"**
- Reload aliases: `source ~/.zshrc`
- Or use full path: `/home/user/NeXuS/nxs-search/nxs-search search pattern`

**Web UI won't start**
- Check Python: `python3 --version`
- Install deps: `pip install -r requirements.txt`
- Check port 5000 isn't in use: `lsof -i :5000`

**Search returns no results**
- Pattern may not exist
- Try shorter pattern
- Use `nxs-search-stats` to verify index
- Index may need refresh (see below)

**Refresh index**
```bash
# Re-index /home/user/
find /home/user -type f -name ".*" -prune -o -type f -print 2>/dev/null | sort > /home/user/.forge-index-manifest.txt
```

---

## Requirements

- `bash` or `zsh` shell
- `rg` (ripgrep) for content search
- `grep` for filename search
- `fzf` (optional, for interactive mode)
- Python 3.7+ (for web UI)
- Flask, flask-cors (installed via pip)

---

## Files & Locations

| File | Purpose |
|------|---------|
| `/home/user/NeXuS/nxs-search/nxs-search` | Main CLI wrapper |
| `/home/user/.forge-index-manifest.txt` | File index (309K) |
| `/home/user/.zshrc` | Shell aliases |
| `/usr/local/bin/nxs-search` | System symlink (optional) |

---

## Version & Support

**nxs-search v1.0** — NeXuS Forge Search App

Built for `/home/user/` with 309K+ file indexing

---

## Access This Help

```bash
# View with less
less /home/user/NeXuS/nxs-search/nxs-search.help.md

# View with glow (markdown viewer)
glow /home/user/NeXuS/nxs-search/nxs-search.help.md

# Create alias for quick access
alias nxs-help='glow /home/user/NeXuS/nxs-search/nxs-search.help.md'
nxs-help
```

Also see:
- `QUICKSTART.md` — One-minute overview
- `README.md` — Technical details

---

**NeXuS Principles:** Sane • Simple • Secure • Stealthy • Beautiful
