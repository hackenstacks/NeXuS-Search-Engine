# Quick Start — nxs-search

## Installation ✅ (Already Done)

Aliases added to both:
- `~/.zshrc` (zsh)
- `~/.config/fish/config.fish` (fish)

Reload your shell:
```bash
# zsh
source ~/.zshrc

# fish
source ~/.config/fish/config.fish
```

---

## One-Minute Usage

### Search files by name
```bash
nxs-search-files "nexus-compose"
```

### Search file contents
```bash
nxs-search-content "GUIDE_STONES"
```

### Search both
```bash
nxs-search "pattern"
```

### Web interface (browser)
```bash
nxs-search-web
# → http://localhost:5000
```

### Interactive fuzzy search
```bash
nxs-search-interactive
```

### Show index stats
```bash
nxs-search-stats
```

---

## Full Documentation

See `nxs-search.help.md` for comprehensive guide.

```bash
less nxs-search.help.md
# or
glow nxs-search.help.md
```

---

## Files

```
/home/user/NeXuS/nxs-search/
├── cli/              # Executable wrapper
├── backend/          # Python Flask API
├── frontend/         # Web UI (HTML/JS)
├── nxs-search.help.md    # Full documentation
├── QUICKSTART.md     # This file
└── README.md         # Technical details
```

---

## Commands

| Alias | Purpose |
|-------|---------|
| `nxs-search` | Search (files + content) |
| `nxs-search-files` | Filenames only |
| `nxs-search-content` | File contents only |
| `nxs-search-web` | Web UI (browser) |
| `nxs-search-interactive` | FZF fuzzy finder |
| `nxs-search-stats` | Index information |

---

## Examples

```bash
# Find a script
nxs-search-files "\.sh"

# Search for a function
nxs-search-content "def search"

# Find configuration
nxs-search "\.config"

# Browse with fuzzy finder
nxs-search-interactive
```

---

**Scope:** 309K+ files in `/home/user/`  
**Speed:** <100ms (files), 1-5s (content)  
**Interfaces:** CLI + Web UI + Interactive

See `nxs-search.help.md` for more.
