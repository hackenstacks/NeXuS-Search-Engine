# ⚡ Building NeXuS-Search-Engine from Source

**Generate your own binary. Verify the hash. Own your tools.**

---

## Philosophy

This is source-first, user-built approach:
- You inspect the code (AGPL v3 requirement)
- You compile it (PyInstaller)
- You hash it (SHA256 verification)
- You control the binary

No hidden pre-built binaries. Total transparency.

---

## Prerequisites

```bash
# Install build tools
sudo apk add python3 py3-pip openssl     # Alpine
# OR
sudo apt install python3 python3-pip openssl  # Debian/Ubuntu
# OR
brew install python3                     # macOS
```

Verify Python:
```bash
python3 --version    # Should be 3.7+
pip3 --version       # Should be present
```

---

## Build Steps

### Step 1: Clone Repository
```bash
git clone https://github.com/hackenstacks/NeXuS-Search-Engine.git
cd NeXuS-Search-Engine
```

### Step 2: Install Dependencies
```bash
pip3 install --user pyinstaller flask flask-cors
```

### Step 3: Verify Source Code
```bash
# Read the source before building
cat cli/nxs-search-cli        # CLI implementation
cat backend/app.py            # Web API
cat frontend/index.html       # Web UI
```

Everything should align with **Sane • Simple • Secure • Stealthy • Beautiful**

### Step 4: Build Binary
```bash
# Single-file CLI executable
pyinstaller \
  --onefile \
  --name nexus-search-cli \
  --distpath ./dist \
  cli/nxs-search-cli

# Single-file Web API
pyinstaller \
  --onefile \
  --name nexus-search-web \
  --distpath ./dist \
  backend/app.py
```

### Step 5: Verify Binary
```bash
# Test CLI
./dist/nexus-search-cli
# Type: /help
# Type: q to quit

# Test Web API
./dist/nexus-search-web &
# Open: http://127.0.0.1:5000
# Press Ctrl+C to stop
```

### Step 6: Hash Your Binary
```bash
# Generate SHA256 hash
sha256sum ./dist/nexus-search-cli > nexus-search-cli.sha256
sha256sum ./dist/nexus-search-web > nexus-search-web.sha256

# Display hash (save this!)
cat nexus-search-cli.sha256
cat nexus-search-web.sha256
```

**Example output:**
```
a1b2c3d4e5f6... nexus-search-cli
x9y8z7w6v5u4... nexus-search-web
```

### Step 7: Distribute
```bash
# Create release bundle
mkdir -p nexus-search-engine-v1.0
cp dist/nexus-search-cli nexus-search-engine-v1.0/
cp dist/nexus-search-web nexus-search-engine-v1.0/
cp *.sha256 nexus-search-engine-v1.0/
cp README.md nexus-search-engine-v1.0/
cp LICENSE nexus-search-engine-v1.0/

# Compress
tar czf nexus-search-engine-v1.0.tar.gz nexus-search-engine-v1.0/
```

---

## Verification (For Users)

Users can verify your binary:

```bash
# Download your build + hashes
tar xzf nexus-search-engine-v1.0.tar.gz
cd nexus-search-engine-v1.0

# Verify hashes
sha256sum -c nexus-search-cli.sha256
sha256sum -c nexus-search-web.sha256

# Should output: OK
```

---

## GitHub Actions (Optional)

To auto-generate binaries on release, add `.github/workflows/build.yml`:

```yaml
name: Build Binaries

on:
  release:
    types: [created]

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      
      - run: pip install pyinstaller flask flask-cors
      
      - run: |
          pyinstaller --onefile --name nexus-search-cli cli/nxs-search-cli
          pyinstaller --onefile --name nexus-search-web backend/app.py
      
      - run: |
          sha256sum dist/nexus-search-cli > nexus-search-cli.sha256
          sha256sum dist/nexus-search-web > nexus-search-web.sha256
      
      - uses: softprops/action-gh-release@v1
        with:
          files: |
            dist/nexus-search-cli
            dist/nexus-search-web
            nexus-search-cli.sha256
            nexus-search-web.sha256
```

Then on each release, GitHub auto-generates binaries + hashes.

---

## Troubleshooting

### "pyinstaller not found"
```bash
pip3 install pyinstaller
```

### "ModuleNotFoundError"
```bash
# Ensure all dependencies installed
pip3 install -r requirements.txt
pip3 install pyinstaller
```

### "Binary won't run"
```bash
# Check file permissions
chmod +x dist/nexus-search-cli

# Run with verbose output
./dist/nexus-search-cli --help
```

---

## Security Notes

✅ **You build from auditable source code**
✅ **You generate your own binary**
✅ **You create the hash**
✅ **You control distribution**
✅ **Users can verify your hash**

This is **true sovereignty** — no trust required, verification is built-in.

---

## NeXuS Philosophy

> *"Your code is yours. Your binary is yours. Your hash is yours."*

**Sane • Simple • Secure • Stealthy • Beautiful**

Together everyone achieves MORE.

---

## Questions?

See README.md for usage, CONTRIBUTING.md for development, or open an issue on GitHub.

**Built by NeXuS Contributors**  
AGPL v3 License — Source disclosure required
